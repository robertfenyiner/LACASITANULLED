#!/usr/bin/env python3
"""Isolated Netfree VMess/WebSocket lab behind a dedicated Cloudflare Tunnel.

Private profiles stay outside the checkout and are never printed by this tool.
The host's SSH, firewall, existing containers and existing tunnels are not edited.
"""
import argparse
import base64
import copy
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import uuid

ROOT=Path(__file__).resolve().parents[1]
DEFAULT_STATE=Path.home()/'.local/share/netfree-home'
DEFAULT_IMAGE='v2fly/v2fly-core:v5.41.0'
WS_PATH='/netfree-ws'
PROJECT='netfree-home'
PRIVATE_NETWORKS=['0.0.0.0/8','10.0.0.0/8','100.64.0.0/10','127.0.0.0/8',
                  '169.254.0.0/16','172.16.0.0/12','192.168.0.0/16','224.0.0.0/4',
                  '::/128','::1/128','fc00::/7','fe80::/10','ff00::/8']


def execute(args,timeout=90,check=True):
    result=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=timeout)
    if check and result.returncode:
        # Do not emit command output that could contain a private profile or credential.
        raise RuntimeError(f'{Path(str(args[0])).name}: command failed ({result.returncode})')
    return result


def docker(*args,**kwargs):
    return execute(['sudo','-n','docker',*args],**kwargs)


def private_write(path,value):
    path=Path(path)
    fd,stage=tempfile.mkstemp(prefix='.netfree-',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf8') as stream:
            os.fchmod(stream.fileno(),0o600)
            stream.write(value)
            stream.flush();os.fsync(stream.fileno())
        os.replace(stage,path)
    finally:
        if os.path.exists(stage):os.unlink(stage)


def hostname(value):
    value=value.lower().rstrip('.')
    if len(value)>253 or '.' not in value or not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',label) for label in value.split('.')):
        raise ValueError('Invalid DNS hostname')
    return value


def configurations(domain,identity):
    domain=hostname(domain);identity=str(uuid.UUID(identity))
    server={
        'log':{'loglevel':'warning','access':'none'},
        'inbounds':[{'tag':'netfree-ws','listen':'0.0.0.0','port':8080,'protocol':'vmess',
                     'settings':{'clients':[{'id':identity,'alterId':0}]},
                     'streamSettings':{'network':'ws','security':'none','wsSettings':{'path':WS_PATH}}}],
        'outbounds':[{'tag':'internet','protocol':'freedom','settings':{}},{'tag':'blocked','protocol':'blackhole','settings':{}}],
        'routing':{'domainStrategy':'IPIfNonMatch','rules':[{'type':'field','ip':PRIVATE_NETWORKS,'outboundTag':'blocked'}]},
    }
    client={
        'log':{'loglevel':'warning','access':'none'},
        'inbounds':[{'listen':'0.0.0.0','port':1080,'protocol':'socks','settings':{'auth':'noauth','udp':True}}],
        'outbounds':[{'protocol':'vmess','settings':{'vnext':[{'address':domain,'port':443,'users':[{'id':identity,'alterId':0,'security':'auto'}]}]},
                      'streamSettings':{'network':'ws','security':'tls','tlsSettings':{'serverName':domain,'allowInsecure':False},
                                        'wsSettings':{'path':WS_PATH,'headers':{'Host':domain}}}}],
    }
    profile={'v':'2','ps':'Netfree Casa','add':domain,'port':'443','id':identity,'aid':'0','scy':'auto',
             'net':'ws','type':'none','host':domain,'path':WS_PATH,'tls':'tls','sni':domain}
    link='vmess://'+base64.b64encode(json.dumps(profile,separators=(',',':')).encode()).decode()+'\n'
    return server,client,link


def compose_document(state,image,uid,gid):
    return {'name':PROJECT,'services':{'v2ray':{
        'image':image,'command':['run','-c','/etc/v2ray/netfree.json'],
        'user':f'{uid}:{gid}','restart':'unless-stopped','read_only':True,
        'cap_drop':['ALL'],'security_opt':['no-new-privileges:true'],
        'ports':['127.0.0.1:18080:8080/tcp'],
        'volumes':[f'{Path(state)/"config/server.json"}:/etc/v2ray/netfree.json:ro'],
        'mem_limit':'256m','cpus':1.0,'pids_limit':64,
        'labels':{'io.netfree.role':'home-lab'},
    }}}


def initialize(state,domain,image,uid,gid):
    state=Path(state).expanduser().absolute()
    if state==ROOT or ROOT in state.parents or state.is_symlink():
        raise ValueError('Private runtime state must be outside the checkout and not a symlink')
    state.mkdir(parents=True,exist_ok=True,mode=0o700);state.chmod(0o700)
    if (state/'config').exists():raise FileExistsError('Private profile already exists; refusing to rotate it implicitly')
    identity=str(uuid.uuid4());server,client,link=configurations(domain,identity)
    denied=copy.deepcopy(client)
    denied['outbounds'][0]['settings']['vnext'][0]['users'][0]['id']=str(uuid.uuid4())
    with tempfile.TemporaryDirectory(prefix='.config-',dir=state) as folder:
        stage=Path(folder)
        for name,value in [('server.json',server),('client.json',client),('denied-client.json',denied)]:
            private_write(stage/name,json.dumps(value,indent=2)+'\n')
        private_write(stage/'netfree.vmess',link)
        os.rename(stage,state/'config')
    revision=execute(['git','-C',ROOT,'rev-parse','HEAD']).stdout.strip()
    metadata={'hostname':hostname(domain),'image':image,'uid':uid,'gid':gid,'revision':revision,'ws_path':WS_PATH}
    private_write(state/'manifest.json',json.dumps(metadata,indent=2)+'\n')
    private_write(state/'compose.json',json.dumps(compose_document(state,image,uid,gid),indent=2)+'\n')
    print('Private profile prepared:',state/'config/netfree.vmess')


def metadata(state):
    # This file contains public deployment identifiers only, never an authentication UUID.
    return json.loads((Path(state)/'manifest.json').read_text())


def compose(state,*args):
    return docker('compose','-p',PROJECT,'-f',Path(state)/'compose.json',*args,timeout=180)


def start_runtime(state):
    state=Path(state);meta=metadata(state)
    docker('pull',meta['image'],timeout=240)
    digest=docker('image','inspect',meta['image'],'--format','{{index .RepoDigests 0}}').stdout.strip()
    if '@sha256:' not in digest:raise RuntimeError('The pulled image has no registry digest')
    meta['image']=digest
    private_write(state/'manifest.json',json.dumps(meta,indent=2)+'\n')
    private_write(state/'compose.json',json.dumps(compose_document(state,digest,meta['uid'],meta['gid']),indent=2)+'\n')
    # Syntax checks run with no network and no capabilities; config values are not displayed.
    docker('run','--rm','--network','none','--read-only','--cap-drop','ALL',
           '--security-opt','no-new-privileges:true','--user',f'{meta["uid"]}:{meta["gid"]}',
           '--mount',f'type=bind,src={state/"config/server.json"},dst=/etc/v2ray/netfree.json,readonly',
           digest,'test','-c','/etc/v2ray/netfree.json')
    compose(state,'up','-d')
    print('Isolated transport started on 127.0.0.1:18080; image digest pinned.')


def cloudflare_configuration(domain,tunnel_id,credential_path):
    uuid.UUID(tunnel_id)
    return {'tunnel':tunnel_id,'credentials-file':str(credential_path),
            'ingress':[{'hostname':hostname(domain),'path':'^'+WS_PATH+'$','service':'http://127.0.0.1:18080'},
                       {'hostname':hostname(domain),'service':'http://127.0.0.1:18081'},
                       {'service':'http_status:404'}]}


def install_unit(name,description,command,working_directory):
    existing=execute(['systemctl','show',name,'-p','Description','--value'],check=False).stdout.strip()
    if existing and existing not in [description,name+'.service']:
        raise RuntimeError('A different service already uses the requested unit name')
    user=execute(['id','-un']).stdout.strip()
    # Commands contain only paths/public identifiers; secrets are consumed from private files.
    unit=f'''[Unit]
Description={description}
Wants=network-online.target
After=network-online.target docker.service

[Service]
Type=simple
User={user}
WorkingDirectory={working_directory}
ExecStart={command}
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=read-only
PrivateTmp=true

[Install]
WantedBy=multi-user.target
'''
    with tempfile.NamedTemporaryFile(mode='w',prefix='netfree-unit-',suffix='.service') as temporary:
        temporary.write(unit);temporary.flush()
        execute(['systemd-analyze','verify','--man=no',temporary.name])
        execute(['sudo','-n','install','-m','0644',temporary.name,f'/etc/systemd/system/{name}.service'])
    execute(['sudo','-n','systemctl','daemon-reload'])
    execute(['sudo','-n','systemctl','enable','--now',name])


def publish_tunnel(state,tunnel_name):
    state=Path(state);meta=metadata(state)
    if not re.fullmatch(r'netfree-[a-z0-9-]+',tunnel_name):raise ValueError('Use a dedicated netfree- tunnel name')
    binary=shutil.which('cloudflared')
    if not binary:raise RuntimeError('cloudflared is not installed')
    tunnels=json.loads(execute([binary,'tunnel','list','--output','json']).stdout)
    selected=[t for t in tunnels if t.get('name')==tunnel_name]
    if selected and meta.get('tunnel_id')!=selected[0].get('id'):
        raise RuntimeError('An existing tunnel already uses this name; it was not changed')
    if not selected:
        execute([binary,'tunnel','create',tunnel_name])
        tunnels=json.loads(execute([binary,'tunnel','list','--output','json']).stdout)
        selected=[t for t in tunnels if t.get('name')==tunnel_name]
    if len(selected)!=1:raise RuntimeError('Could not identify the dedicated tunnel')
    tunnel_id=selected[0]['id'];credential=Path.home()/'.cloudflared'/f'{tunnel_id}.json'
    meta['tunnel_name']=tunnel_name;meta['tunnel_id']=tunnel_id
    private_write(state/'manifest.json',json.dumps(meta,indent=2)+'\n')
    if not credential.is_file():raise RuntimeError('The dedicated tunnel credential is not available to cloudflared')
    # Never open, print, copy or put the tunnel credential in the checkout.
    config=cloudflare_configuration(meta['hostname'],tunnel_id,credential)
    private_write(state/'cloudflared.yml',json.dumps(config,indent=2)+'\n')
    execute([binary,'tunnel','--config',state/'cloudflared.yml','ingress','validate'])
    install_unit('netfree-home-health','Netfree Home Health',
                 f'/usr/bin/python3 {ROOT}/deploy/home_health.py --port 18081 --backend-port 18080',ROOT)
    install_unit('netfree-home-cloudflare','Netfree Home Cloudflare',
                 f'{binary} --no-autoupdate tunnel --config {state}/cloudflared.yml run {tunnel_id}',ROOT)
    # No overwrite flag: never replace an existing unrelated DNS record.
    if not meta.get('dns_created'):
        execute([binary,'tunnel','route','dns',tunnel_id,meta['hostname']])
        meta['dns_created']=True
    meta['tunnel_name']=tunnel_name;meta['tunnel_id']=tunnel_id
    private_write(state/'manifest.json',json.dumps(meta,indent=2)+'\n')
    print('Dedicated Cloudflare endpoint published:',meta['hostname'])


def wait_port(port,seconds=15):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        try:
            with socket.create_connection(('127.0.0.1',port),timeout=1) as connection:
                # Docker can publish its TCP port before the SOCKS listener starts.
                connection.sendall(b'\x05\x01\x00')
                if connection.recv(2)==b'\x05\x00':return
        except OSError:time.sleep(0.3)
    raise RuntimeError('The isolated test client did not become ready')


def smoke_test(state,denied=False):
    state=Path(state);meta=metadata(state)
    profile='denied-client.json' if denied else 'client.json'
    name='netfree-home-client-negative' if denied else 'netfree-home-client-check'
    if docker('container','inspect',name,check=False).returncode==0:raise RuntimeError('A previous test container still exists')
    created=docker('run','-d','--name',name,'--read-only','--cap-drop','ALL',
                   '--dns','1.1.1.1','--dns','1.0.0.1',
                   '--security-opt','no-new-privileges:true','--user',f'{meta["uid"]}:{meta["gid"]}',
                   '-p','127.0.0.1:18090:1080/tcp','--mount',
                   f'type=bind,src={state/"config"/profile},dst=/etc/v2ray/client.json,readonly',
                   meta['image'],'run','-c','/etc/v2ray/client.json').stdout.strip()
    try:
        wait_port(18090)
        request=execute(['curl','--proxy','socks5h://127.0.0.1:18090','--fail','--silent',
                         '--max-time','8' if denied else '20','https://api.ipify.org'],timeout=25,check=False)
        if denied:
            if request.returncode==0:raise RuntimeError('Invalid credentials were accepted')
            print('Negative authentication test: rejected as expected.')
        else:
            if request.returncode:raise RuntimeError('The end-to-end authenticated proxy test failed')
            proxy=ipaddress.ip_address(request.stdout.strip())
            direct=ipaddress.ip_address(execute(['curl','--fail','--silent','--max-time','10','https://api.ipify.org']).stdout.strip())
            if proxy!=direct:raise RuntimeError('The expected home egress was not observed')
            print('End-to-end TLS/WebSocket/VMess navigation verified; egress matches home.')
    finally:
        if re.fullmatch(r'[a-f0-9]{64}',created):docker('rm','-f',created,check=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['init','up','cloudflare','test','test-denied','status'])
    parser.add_argument('--hostname')
    parser.add_argument('--state',type=Path,default=DEFAULT_STATE)
    parser.add_argument('--image',default=DEFAULT_IMAGE)
    parser.add_argument('--tunnel-name',default='netfree-home-lab')
    args=parser.parse_args()
    try:
        if args.action=='init':
            if not args.hostname:raise ValueError('--hostname is required')
            initialize(args.state,args.hostname,args.image,os.getuid(),os.getgid())
        elif args.action=='up':start_runtime(args.state)
        elif args.action=='cloudflare':publish_tunnel(args.state,args.tunnel_name)
        elif args.action in ['test','test-denied']:smoke_test(args.state,args.action=='test-denied')
        else:
            meta=metadata(args.state)
            print(json.dumps({k:meta[k] for k in ['hostname','image','revision']}))
            print(compose(args.state,'ps','--format','json').stdout)
            print('Private import profile:',args.state/'config/netfree.vmess')
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as error:
        print('Netfree home:',str(error),file=sys.stderr)
        return 1
    return 0


if __name__=='__main__':sys.exit(main())
