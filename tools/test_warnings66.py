"""Exercise corrected boundaries using temp files and fake commands, never live services."""
import os,re,tempfile,unittest
from pathlib import Path
from test_remaining_warnings import function,run

ROOT=Path(__file__).resolve().parents[1]

class ProtocolDirectoryTests(unittest.TestCase):
    def block(self,name):
        lines=(ROOT/name).read_text(errors='replace').splitlines()
        start=next(i for i,line in enumerate(lines) if line.startswith('SCPinst='))
        return '\n'.join(lines[start:start+2])

    def test_missing_protocol_directory_created_without_reusing_tools_path(self):
        for name in ['install/ADMbot.sh','install/C-SSR.sh','install/ports.sh','install/squidpass.sh']:
            with self.subTest(source=name),tempfile.TemporaryDirectory(prefix='netfree space ') as folder:
                tools=Path(folder)/'herramientas';tools.mkdir();marker=tools/'existing';marker.write_text('unchanged')
                script='SCPdir=$1; SCPfrm=$1/herramientas\n'+self.block(name)
                result=run(script,folder)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertTrue((Path(folder)/'protocolos').is_dir())
                self.assertEqual(marker.read_text(),'unchanged')

    def test_directory_creation_failure_stops_module(self):
        for name in ['install/ADMbot.sh','install/C-SSR.sh','install/ports.sh','install/squidpass.sh']:
            with self.subTest(source=name),tempfile.TemporaryDirectory() as folder:
                result=run('SCPdir=$1; mkdir() { return 73; };\n'+self.block(name)+'\nprintf continued',folder)
                self.assertEqual(result.returncode,1)
                self.assertEqual(result.stdout,'')

    def test_existing_protocol_directory_is_not_recreated(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder)/'protocolos').mkdir()
            result=run('SCPdir=$1; mkdir() { exit 74; };\n'+self.block('install/ports.sh'),folder)
            self.assertEqual(result.returncode,0,result.stderr)

class ForwardMessageTests(unittest.TestCase):
    def source(self):return function('ShellBot.forwardMessage','vendor/shellbot/ShellBot.sh')

    def test_forwarding_uses_argument_without_leaking_it_to_next_call(self):
        with tempfile.TemporaryDirectory() as folder:
            env=dict(os.environ,CAPTURE=str(Path(folder)/'args'))
            stubs='''from_chat_id=outer-stale
_API_TELEGRAM_=https://fixture.invalid
CheckArgType() { return 0; }
MessageError() { exit 64; }
MethodReturn() { return 0; }
curl() { printf '%s\\0' "$@" >"$CAPTURE"; printf '{}'; }
'''
            result=run(stubs+self.source()+'\nShellBot.forwardMessage --chat_id target --from_chat_id source --message_id 42; printf "%s" "$from_chat_id"',env=env)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(result.stdout,'outer-stale')
            arguments=Path(env['CAPTURE']).read_bytes().split(b'\0')
            self.assertTrue(any(b'from_chat_id=' in arg and b'source' in arg for arg in arguments))
            self.assertFalse(any(b'outer-stale' in arg for arg in arguments))

    def test_missing_source_cannot_inherit_a_stale_global_chat(self):
        script='from_chat_id=outer-stale; MessageError() { exit 64; }; CheckArgType() { :; }; curl() { exit 99; };\n'+self.source()
        result=run(script+'\nShellBot.forwardMessage --chat_id target --message_id 42')
        self.assertEqual(result.returncode,64,result.stderr)

class NotifierTests(unittest.TestCase):
    def test_configuration_is_saved_without_a_network_probe_or_false_send_claim(self):
        with tempfile.TemporaryDirectory() as folder:
            state=Path(folder);(state/'controlador').mkdir()
            code=function('NOTIFY','install/menu')
            code=code.replace('/etc/VPS-MX/controlador/',str(state/'controlador')+'/')
            code=code.replace('/etc/noty',str(state/'noty'))
            stubs='msg() { :; }; clear() { :; }; wget() { exit 91; }; curl() { exit 92; }; less() { exit 93; };\n'
            result=run(stubs+code+"\nNOTIFY <<< $'Fixture VPS\\n123456\\n'")
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual((state/'controlador/nombre.log').read_text(),'Fixture VPS\n')
            self.assertEqual((state/'controlador/IDT.log').read_text(),'123456\n')
            self.assertTrue((state/'noty').exists())
            self.assertIn('el envio de prueba no esta implementado',result.stdout)
            self.assertNotIn('SE ENVIO MENSAJE DE PRUEBA',result.stdout)

class MirroredArchiveTests(unittest.TestCase):
    def test_unsupported_requests_stop_before_staging_or_network(self):
        code=function('downloadV2Ray','go.sh')
        for machine,key in [('arm64-v8a','V2Ray'),('32','V2Ray'),('64','Xray'),('','V2Ray')]:
            with self.subTest(machine=machine,key=key):
                env=dict(os.environ,MACHINE=machine,KEY=key)
                result=run('rm() { exit 91; }; mkdir() { exit 92; }; curl() { exit 93; };\n'+code+'\ndownloadV2Ray',env=env)
                self.assertEqual(result.returncode,2,result.stderr)

    def test_valid_architecture_preserves_download_failure_status(self):
        code=function('downloadV2Ray','go.sh')
        env=dict(os.environ,MACHINE='64',KEY='V2Ray',KEY_LOWER='v2ray',ZIPFILE='/fixture/archive')
        stubs='rm() { :; }; mkdir() { :; }; colorEcho() { :; }; curl() { return 22; };\n'
        result=run(stubs+code+'\ndownloadV2Ray',env=env)
        self.assertEqual(result.returncode,3,result.stderr)

if __name__=='__main__':unittest.main()
