"""Use fixture UUIDs only; no real profile, Cloudflare account or daemon is accessed."""
import base64
import importlib.util
import json
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
def module(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/file)
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result);return result
lab=module('home_lab','deploy/home_lab.py')
health=module('home_health','deploy/home_health.py')
FIXTURE='11111111-1111-4111-8111-111111111111'


class HomeLabTest(unittest.TestCase):
    def test_profile_and_transport_agree_and_require_valid_tls(self):
        server,client,link=lab.configurations('netfree.example.com',FIXTURE)
        profile=json.loads(base64.b64decode(link.removeprefix('vmess://')))
        peer=client['outbounds'][0]
        self.assertEqual(server['inbounds'][0]['settings']['clients'][0]['id'],profile['id'])
        self.assertEqual(peer['settings']['vnext'][0]['users'][0]['id'],profile['id'])
        self.assertEqual(profile['path'],server['inbounds'][0]['streamSettings']['wsSettings']['path'])
        self.assertEqual(profile['path'],peer['streamSettings']['wsSettings']['path'])
        self.assertEqual(peer['streamSettings']['tlsSettings'],{'serverName':'netfree.example.com','allowInsecure':False})
        self.assertEqual(len(client['outbounds']),1)  # No silent direct fallback.
        self.assertEqual(profile['tls'],'tls')

    def test_readiness_requires_a_real_socks_response(self):
        from unittest.mock import MagicMock
        first=MagicMock();first.__enter__.return_value=first
        first.recv.return_value=b''
        second=MagicMock();second.__enter__.return_value=second
        second.recv.return_value=bytes([5,0])
        with patch.object(lab.socket,'create_connection',side_effect=[first,second]),patch.object(lab.time,'sleep'):
            lab.wait_port(18090)
        first.sendall.assert_called_once_with(bytes([5,1,0]))
        second.sendall.assert_called_once_with(bytes([5,1,0]))

    def test_public_proxy_cannot_route_to_home_or_tailnet_destinations(self):
        server,_,_=lab.configurations('netfree.example.com',FIXTURE)
        self.assertEqual(server['routing']['domainStrategy'],'IPIfNonMatch')
        rule=server['routing']['rules'][0]
        self.assertEqual(rule['outboundTag'],'blocked')
        for network in ['192.168.0.0/16','172.16.0.0/12','10.0.0.0/8','100.64.0.0/10','fc00::/7']:
            self.assertIn(network,rule['ip'])

    def test_compose_uses_loopback_and_has_no_host_privilege(self):
        document=lab.compose_document('/private/runtime','image@sha256:fixture',1000,1000)
        service=document['services']['v2ray']
        self.assertEqual(service['ports'],['127.0.0.1:18080:8080/tcp'])
        self.assertEqual(service['user'],'1000:1000')
        self.assertTrue(service['read_only'])
        self.assertEqual(service['cap_drop'],['ALL'])
        self.assertNotIn('privileged',service)
        self.assertNotIn('network_mode',service)
        self.assertTrue(all(value.endswith(':ro') and 'docker.sock' not in value for value in service['volumes']))

    def test_initialization_is_private_and_refuses_implicit_rotation(self):
        with tempfile.TemporaryDirectory() as folder:
            state=Path(folder)/'runtime'
            with patch.object(lab.uuid,'uuid4',side_effect=[FIXTURE,'22222222-2222-4222-8222-222222222222']),patch.object(lab,'execute',return_value=subprocess.CompletedProcess([],0,'fixture-head','')):
                lab.initialize(state,'netfree.example.com','fixture-image',1000,1000)
            self.assertEqual(state.stat().st_mode & 0o777,0o700)
            for p in (state/'config').iterdir():self.assertEqual(p.stat().st_mode & 0o777,0o600)
            self.assertNotIn(FIXTURE,(state/'manifest.json').read_text())
            self.assertNotIn(FIXTURE,(state/'compose.json').read_text())
            before=(state/'config/server.json').read_bytes()
            with self.assertRaises(FileExistsError):lab.initialize(state,'netfree.example.com','fixture-image',1000,1000)
            self.assertEqual((state/'config/server.json').read_bytes(),before)

    def test_rejects_hostnames_that_can_inject_configuration(self):
        for domain in ['localhost','-bad.example.com','netfree.example.com\nfoo','host/path.example.com','a;false.example.com']:
            with self.assertRaises(ValueError):lab.hostname(domain)

    def test_cloudflare_ingress_is_scoped_and_has_a_catchall(self):
        config=lab.cloudflare_configuration('netfree.example.com',FIXTURE,'/private/tunnel.json')
        self.assertEqual(config['ingress'][0]['service'],'http://127.0.0.1:18080')
        self.assertEqual(config['ingress'][0]['hostname'],'netfree.example.com')
        self.assertEqual(config['ingress'][-1],{'service':'http_status:404'})
        self.assertNotIn('token',config)

    def test_health_endpoint_cannot_publish_profile_files(self):
        health.Handler.backend_port=1
        server=health.ThreadingHTTPServer(('127.0.0.1',0),health.Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            base=f'http://127.0.0.1:{server.server_port}'
            with self.assertRaises(urllib.error.HTTPError) as down:urllib.request.urlopen(base+'/healthz',timeout=2)
            self.assertEqual(down.exception.code,503)
            for path in ['/config/server.json','/netfree.vmess','/../manifest.json']:
                with self.assertRaises(urllib.error.HTTPError) as missing:urllib.request.urlopen(base+path,timeout=2)
                self.assertEqual(missing.exception.code,404)
        finally:
            server.shutdown();server.server_close();thread.join(timeout=2)


if __name__=='__main__':unittest.main()
