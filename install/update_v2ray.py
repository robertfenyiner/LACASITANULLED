#!/usr/bin/env python3
import hashlib, io, json, os, re, shutil, subprocess, tempfile, urllib.request, zipfile
from pathlib import Path

def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'Netfree'}),timeout=90).read()

def main():
    release=json.loads(fetch('https://api.github.com/repos/v2fly/v2ray-core/releases/latest'))
    assets={a['name']:a['browser_download_url'] for a in release['assets']}
    name='v2ray-linux-64.zip'
    raw=fetch(assets[name])
    digest=fetch(assets[name+'.dgst']).decode()
    expected=re.search(r'SHA2?-256=\s*([a-fA-F0-9]{64})',digest).group(1)
    if hashlib.sha256(raw).hexdigest()!=expected: raise RuntimeError('Checksum incorrecto')
    dest=Path('/usr/bin/v2ray')
    with tempfile.TemporaryDirectory() as temp:
        stage=Path(temp)/'v2ray'
        stage.write_bytes(zipfile.ZipFile(io.BytesIO(raw)).read('v2ray'))
        stage.chmod(0o755)
        subprocess.run([str(stage),'test','-c','/etc/v2ray/config.json'],check=True)
        backup=Path('/root/v2ray-before-v5')
        if not backup.exists(): shutil.copytree(dest,backup)
        shutil.copy2(stage,dest/'v2ray-core.new')
        os.replace(dest/'v2ray-core.new',dest/'v2ray-core')
    wrapper='''#!/bin/bash
case "${1:-}" in
  -version|--version|version) exec /usr/bin/v2ray/v2ray-core version ;;
  -test) shift; exec /usr/bin/v2ray/v2ray-core test "$@" ;;
  run|test|help|uuid) exec /usr/bin/v2ray/v2ray-core "$@" ;;
  *) exec /usr/bin/v2ray/v2ray-core run "$@" ;;
esac
'''
    (dest/'v2ray.new').write_text(wrapper)
    (dest/'v2ray.new').chmod(0o755)
    os.replace(dest/'v2ray.new',dest/'v2ray')
    subprocess.run(['systemctl','restart','v2ray'],check=True)
    import time
    time.sleep(2)
    if subprocess.run(['systemctl','is-active','--quiet','v2ray']).returncode:
        shutil.copy2(backup/'v2ray',dest/'v2ray')
        subprocess.run(['systemctl','restart','v2ray'],check=True)
        raise RuntimeError('Se restauro V2Ray anterior')
    print('V2Ray actualizado:',release['tag_name'])

if __name__=='__main__': main()
