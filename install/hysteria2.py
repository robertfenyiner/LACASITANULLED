#!/usr/bin/env python3
"""Netfree Hysteria 2 manager. Credentials stay in root-only files."""
import hashlib
import json
import os
from pathlib import Path
import platform
import secrets
import subprocess
import tempfile
import urllib.request

ROOT = Path('/etc/netfree/hysteria2')
BIN = Path('/usr/local/bin/netfree-hysteria2')
UNIT = 'netfree-hysteria2.service'

def run(*args):
    subprocess.run(args, check=True)

def install():
    arch = {'x86_64': 'amd64', 'aarch64': 'arm64'}[platform.machine()]
    req = urllib.request.Request('https://api.github.com/repos/apernet/hysteria/releases/latest', headers={'User-Agent': 'Netfree'})
    release = json.load(urllib.request.urlopen(req, timeout=30))
    assets = {a['name']: a['browser_download_url'] for a in release['assets']}
    name = 'hysteria-linux-' + arch
    hashes = urllib.request.urlopen(assets['hashes.txt'], timeout=30).read().decode()
    expected = next(line.split()[0] for line in hashes.splitlines() if Path(line.split()[-1].lstrip('*')).name == name)
    data = urllib.request.urlopen(assets[name], timeout=90).read()
    if hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError('Checksum incorrecto')
    with tempfile.NamedTemporaryFile(dir='/usr/local/bin', delete=False) as f:
        stage = Path(f.name)
        f.write(data)
    stage.chmod(0o755)
    run(str(stage), 'version')
    if BIN.exists():
        Path(str(BIN) + '.previous').write_bytes(BIN.read_bytes())
    os.replace(stage, BIN)
    ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not (ROOT / 'server.json').exists():
        run('openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '365', '-subj', '/CN=netfree', '-addext', 'subjectAltName=IP:158.220.100.148', '-keyout', str(ROOT/'server.key'), '-out', str(ROOT/'server.crt'))
        config = {'listen': ':8443', 'tls': {'cert': str(ROOT/'server.crt'), 'key': str(ROOT/'server.key')}, 'auth': {'type': 'password', 'password': secrets.token_urlsafe(32)}}
        (ROOT/'server.json').write_text(json.dumps(config, indent=2))
        digest = hashlib.sha256(subprocess.check_output(['openssl','x509','-in',str(ROOT/'server.crt'),'-outform','DER'])).hexdigest()
        client = {'server': '158.220.100.148:8443', 'auth': config['auth']['password'], 'tls': {'insecure': True, 'pinSHA256': digest}}
        (ROOT/'client.json').write_text(json.dumps(client, indent=2))
    for p in ROOT.iterdir():
        p.chmod(0o600)
    Path('/etc/systemd/system/'+UNIT).write_text('''[Unit]
Description=Netfree Hysteria 2
After=network-online.target
Wants=network-online.target
[Service]
ExecStart=/usr/local/bin/netfree-hysteria2 server --config /etc/netfree/hysteria2/server.json
Restart=on-failure
RestartSec=3
NoNewPrivileges=true
LimitNOFILE=65536
[Install]
WantedBy=multi-user.target
''')
    run('systemctl','daemon-reload')
    run('systemctl','enable',UNIT)
    run('systemctl','restart',UNIT)
    if subprocess.run(['ufw','status'],capture_output=True,text=True).stdout.startswith('Status: active'):
        run('ufw','allow','8443/udp')
    print('Hysteria 2 instalada. UDP 8443. Perfil privado en /etc/netfree/hysteria2/client.json')

if __name__ == '__main__':
    import sys
    if '--install' in sys.argv:
        install()
    else:
        print('\nNetfree | Hysteria 2\n1 Instalar / actualizar\n2 Estado\n3 Mostrar perfil de cliente\n4 Detener\n5 Iniciar\n0 Volver')
        choice=input('Opcion > ').strip()
        if choice=='1': install()
        elif choice=='2': subprocess.run(['systemctl','status',UNIT,'--no-pager'])
        elif choice=='3': print((ROOT/'client.json').read_text() if (ROOT/'client.json').exists() else 'Primero instala Hysteria 2.')
        elif choice=='4': run('systemctl','stop',UNIT)
        elif choice=='5': run('systemctl','start',UNIT)
