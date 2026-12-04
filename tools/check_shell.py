#!/usr/bin/env python3
"""Report ShellCheck diagnostics without displaying possibly sensitive source lines."""
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
if not shutil.which('shellcheck'):
    raise SystemExit('Falta ShellCheck; instala el paquete para ejecutar esta comprobacion.')
names = subprocess.check_output(['git', '-C', str(root), 'ls-files'], text=True).splitlines()
totals = Counter()
codes = Counter()
checked = 0
for name in names:
    path = root / name
    if not path.is_file():
        continue
    data = path.read_bytes()
    if not data.startswith((b'#!/bin/bash', b'#!/usr/bin/env bash')):
        continue
    checked += 1
    process = subprocess.run(['shellcheck', '-s', 'bash', '-f', 'json', '-'], input=data, capture_output=True)
    if process.returncode not in [0, 1]:
        raise SystemExit(f'Fallo del analizador en {name}')
    diagnostics = json.loads(process.stdout)
    totals.update(item['level'] for item in diagnostics)
    codes.update(f"SC{item['code']}" for item in diagnostics)
    for item in diagnostics:
        if item['level'] == 'error':
            print(f"{name}:{item['line']}: SC{item['code']}")
print(json.dumps({'files': checked, 'diagnostics': dict(totals), 'codes': dict(codes)}, sort_keys=True))
sys.exit(bool(totals['error']))
