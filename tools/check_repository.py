#!/usr/bin/env python3
"""Static integrity checks. Does not run installers, contact APIs or read VPS data."""
from pathlib import Path
import ast
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
files = subprocess.check_output(['git', '-C', str(root), 'ls-files'], text=True).splitlines()
files = [p for p in files if (root / p).is_file()]
errors = []
checked = 0
for name in files:
    path = root / name
    data = path.read_bytes()
    if b'\x00' in data[:8192]:
        continue
    if data.startswith(b'#!/bin/bash') or data.startswith(b'#!/usr/bin/env bash'):
        result = subprocess.run(['bash', '-n', str(path)], capture_output=True, text=True)
        if result.returncode:
            errors.append(f'{name}: Bash syntax error (diagnostic withheld to avoid exposing source literals)')
        checked += 1
    if name in ['install/hysteria2.py', 'install/update_v2ray.py', 'tools/check_repository.py']:
        ast.parse(data, filename=name)
    if re.search(b'la' + b'casita|' + b'null' + b'ed', data, re.I):
        errors.append(f'{name}: stale project name')
    # Validate fixed self-hosted raw URLs; interpolated paths are checked separately.
    for match in re.finditer(rb'https://raw\.githubusercontent\.com/robertfenyiner/Netfree/main/([^\s\x22\x27<>`;)]+)', data):
        rel = match.group(1).decode('utf8')
        if any(c in rel for c in '$*{?'):
            continue
        if not (root / rel).is_file() and not (root / rel).is_dir():
            errors.append(f'{name}: missing download target {rel}')
for name in (root / 'lista-arq').read_text().split():
    if not (root / 'install' / name).is_file():
        errors.append(f'lista-arq: missing install/{name}')
print(f'Checked {len(files)} files; {checked} Bash sources; installer manifest and fixed Netfree URLs.')
for error in sorted(set(errors)):
    print(error)
sys.exit(bool(errors))
