#!/usr/bin/env python3
"""Read-only dependency inventory; never install packages, source state or start services."""
import json
import shutil
import subprocess

GROUPS={
    'active_transport':['bash','sshd','stunnel4','badvpn-udpgw','openssl'],
    'administration':['python3','curl','wget','jq','awk','sed','grep','bc','ps','lsof','ss','ip','ifconfig','screen','crontab','zip','unzip','timeout','base64','getent','perl'],
    'optional_protocols':['squid','dropbear','openvpn','wg','v2ray','xray','netfree-hysteria2','socat','qrencode'],
    'optional_translation':['trans'],
}


def inventory(which=shutil.which, runner=subprocess.run):
    groups={name:{cmd:which(cmd) is not None for cmd in commands} for name,commands in GROUPS.items()}
    versions={}
    # Version probes only; never invoke protocol installers or daemon entrypoints.
    for name in ['python3','python2','python']:
        if which(name):
            result=runner([name,'--version'],capture_output=True,text=True,timeout=5)
            versions[name]=(result.stdout or result.stderr).strip().splitlines()[0] if (result.stdout or result.stderr).strip() else 'unknown'
    return {'groups':groups,'python_versions':versions,
            'legacy_python_proxy':'install/python.py uses Python 2 syntax; it is optional and is not a dependency of SSH/TLS + BadVPN'}


if __name__=='__main__':
    print(json.dumps(inventory(),sort_keys=True))
