#!/usr/bin/env python3
"""Update an installed V2Ray core without changing whether its service is enabled."""
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
import zipfile


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'Netfree'})
    with urllib.request.urlopen(request, timeout=90) as response:
        return response.read()


def atomic_copy(source, target):
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        stage = Path(stream.name)
    try:
        shutil.copy2(source, stage)
        os.replace(stage, target)
    finally:
        stage.unlink(missing_ok=True)


def update(root=Path('/')):
    config = root / 'etc/v2ray/config.json'
    dest = root / 'usr/bin/v2ray'
    if not config.is_file() or not (dest / 'v2ray').is_file():
        raise RuntimeError('Primero instala y configura V2Ray; este comando actualiza una instalacion existente.')
    names = {'x86_64': 'v2ray-linux-64.zip', 'aarch64': 'v2ray-linux-arm64-v8a.zip'}
    if platform.machine() not in names:
        raise RuntimeError('Arquitectura no admitida por este actualizador.')
    name = names[platform.machine()]
    release = json.loads(fetch('https://api.github.com/repos/v2fly/v2ray-core/releases/latest'))
    assets = {asset['name']: asset['browser_download_url'] for asset in release['assets']}
    raw = fetch(assets[name])
    digest = fetch(assets[name + '.dgst']).decode()
    expected = re.search(r'SHA(?:2-|-)?256\s*=\s*([a-fA-F0-9]{64})', digest)
    if not expected or hashlib.sha256(raw).hexdigest().lower() != expected.group(1).lower():
        raise RuntimeError('Checksum incorrecto; no se modifico V2Ray.')
    was_active = subprocess.run(['systemctl', 'is-active', '--quiet', 'v2ray'], capture_output=True).returncode == 0
    with tempfile.TemporaryDirectory(prefix='netfree-v2ray-') as temp:
        temp = Path(temp)
        stage = temp / 'core'
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            stage.write_bytes(archive.read('v2ray'))
        stage.chmod(0o755)
        result = subprocess.run([str(stage), 'test', '-c', str(config)], capture_output=True)
        if result.returncode:
            raise RuntimeError('El motor nuevo no acepta la configuracion; no se modifico V2Ray.')
        wrapper = temp / 'wrapper'
        core = dest / 'v2ray-core'
        wrapper.write_text('''#!/bin/bash
case "${1:-}" in
  -version|--version|version) exec /usr/bin/v2ray/v2ray-core version ;;
  -test) shift; exec /usr/bin/v2ray/v2ray-core test "$@" ;;
  run|test|help|uuid) exec /usr/bin/v2ray/v2ray-core "$@" ;;
  *) exec /usr/bin/v2ray/v2ray-core run "$@" ;;
esac
''')
        wrapper.chmod(0o755)
        previous = {}
        for target in [dest / 'v2ray', core]:
            if target.exists():
                saved = temp / (target.name + '.previous')
                shutil.copy2(target, saved)
                previous[target] = saved
        try:
            atomic_copy(stage, core)
            atomic_copy(wrapper, dest / 'v2ray')
            if was_active:
                subprocess.run(['systemctl', 'restart', 'v2ray'], check=True, capture_output=True)
                time.sleep(2)
                if subprocess.run(['systemctl', 'is-active', '--quiet', 'v2ray'], capture_output=True).returncode:
                    raise RuntimeError('El motor nuevo no inicio.')
        except Exception:
            for target in [dest / 'v2ray', core]:
                if target in previous:
                    atomic_copy(previous[target], target)
                else:
                    target.unlink(missing_ok=True)
            if was_active:
                subprocess.run(['systemctl', 'restart', 'v2ray'], capture_output=True)
            raise RuntimeError('Actualizacion cancelada; se restauro el motor anterior.') from None
    print('V2Ray actualizado:', release['tag_name'], '(servicio conservado ' + ('activo)' if was_active else 'detenido)'))


def main():
    if os.geteuid() != 0:
        raise SystemExit('Ejecuta este actualizador como root.')
    try:
        update()
    except Exception as error:
        # Do not expose downloaded configuration or credential contents in diagnostics.
        raise SystemExit(str(error)) from None


if __name__ == '__main__':
    main()
