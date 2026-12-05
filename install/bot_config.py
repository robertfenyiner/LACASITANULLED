#!/usr/bin/env python3
"""Store bot credentials privately; keep them out of unit files and process argv."""
import json
import os
from pathlib import Path
import sys
import tempfile

CONFIG = Path('/etc/netfree/bot/credentials.json')
UNIT = Path('/etc/systemd/system/Botca.service')
SCRIPT = '/etc/VPS-MX/herramientas/ADMbot.sh'
HELPER = '/etc/VPS-MX/herramientas/bot_config.py'
FIELDS = ('NETFREE_BOT_TOKEN', 'NETFREE_BOT_USER', 'NETFREE_BOT_PASSWORD')
SERVICE = f'''[Unit]
Description=Netfree Telegram manager
After=network.target
StartLimitIntervalSec=0

[Service]
Type=simple
User=root
WorkingDirectory=/root
ExecStart=/usr/bin/python3 {HELPER} --launch
Restart=always
RestartSec=3s

[Install]
WantedBy=multi-user.target
'''


def atomic_write(path, data, mode):
    fd, stage = tempfile.mkstemp(prefix='.netfree-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf8') as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(stage, path)
    finally:
        if os.path.exists(stage):
            os.unlink(stage)


def validate(values):
    if any(not isinstance(values.get(key), str) or not values[key]
           or any(c in values[key] for c in '\r\n\0') for key in FIELDS):
        raise ValueError('Missing or invalid bot configuration')
    return {key: values[key] for key in FIELDS}


def configure(values, root=Path('/')):
    values = validate(values)
    config = root / CONFIG.relative_to('/')
    unit = root / UNIT.relative_to('/')
    config.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    config.parent.chmod(0o700)
    unit.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(config, json.dumps(values, ensure_ascii=False), 0o600)
    atomic_write(unit, SERVICE, 0o644)


def launch(config=CONFIG):
    stat = config.stat()
    if stat.st_uid != 0 or stat.st_mode & 0o077 or config.is_symlink():
        raise ValueError('Bot configuration must be private and owned by root')
    values = validate(json.loads(config.read_text(encoding='utf8')))
    environment = os.environ.copy()
    environment.update(values)
    os.execve('/bin/bash', ['/bin/bash', SCRIPT, 'id'], environment)


def main():
    try:
        if os.geteuid() != 0:
            raise ValueError('Root is required')
        if sys.argv[1:] == ['--launch']:
            launch()
        elif not sys.argv[1:]:
            configure(os.environ)
        else:
            raise ValueError('Unsupported operation')
    except (OSError, ValueError):
        # Never include configuration values or exception payloads in logs.
        print('Netfree: no se pudo preparar el bot; revise la configuracion privada.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
