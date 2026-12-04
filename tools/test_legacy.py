#!/usr/bin/env python3
"""Regression tests run in temporary folders, without real services or credentials."""
import base64
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def function(name, source):
    start = source.index(name + '() {')
    end = source.index('\n}', start) + 2
    return source[start:end]


class TranslationTest(unittest.TestCase):
    def test_cache_is_data_and_does_not_execute_old_cache(self):
        for source_name in ['install/menu', 'usercodes']:
            with self.subTest(source=source_name), tempfile.TemporaryDirectory() as folder:
                folder = Path(folder)
                (folder / 'idioma').write_text('en\n')
                (folder / 'texto-mx').write_text('touch "' + str(folder / 'executed') + '"\n')
                (folder / 'bin').mkdir()
                translator = folder / 'bin/trans'
                translator.write_text('#!/bin/bash\nprintf "%s\\n" "${!#}"\n')
                translator.chmod(0o755)
                text = 'literal $(touch "' + str(folder / 'injected') + '") [*] \' "'
                code = function('fun_trans', (ROOT / source_name).read_text())
                script = 'SCPdir="$1"\nPATH="$SCPdir/bin:$PATH"\n' + code + '\nfun_trans "$2"\nmv -- "$SCPdir/bin/trans" "$SCPdir/bin/trans.disabled"\nfun_trans "$2"\n'
                result = subprocess.run(['bash', '-c', script, 'test', str(folder), text], capture_output=True, text=True, check=True)
                self.assertEqual(result.stdout, text + '\n' + text + '\n')
                self.assertFalse((folder / 'executed').exists())
                self.assertFalse((folder / 'injected').exists())
                rows = (folder / 'translations.tsv').read_text().splitlines()
                self.assertEqual(len(rows), 1)
                self.assertEqual(base64.b64decode(rows[0].split('\t')[1]).decode(), text)

    def test_spanish_does_not_need_translator(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, 'idioma').write_text('es\n')
            code = function('fun_trans', (ROOT / 'install/menu').read_text())
            script = 'SCPdir="$1"\ntrans() { exit 99; }\n' + code + '\nfun_trans "texto original"'
            result = subprocess.run(['bash', '-c', script, 'test', folder], capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout.strip(), 'texto original')


class MenuSafetyTest(unittest.TestCase):
    def test_no_ram_or_swap_side_effect_when_opening_protocol_menu(self):
        text = (ROOT / 'install/menu').read_text()
        self.assertNotIn('vm.drop_caches', text)
        self.assertNotIn('swapoff -a', text)
        self.assertNotIn('chmod 777', text)
        self.assertNotIn('source /etc/VPS-MX/texto-mx', text)

    def test_installer_staging_does_not_reuse_home_install(self):
        for name in ['netfree.sh', 'install/menu']:
            source = (ROOT / name).read_text()
            self.assertNotIn('SCPinstal="$HOME/install"', source)
            self.assertIn('mktemp -d /root/netfree-', source)


class V2RayUpdateTest(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('netfree_update', ROOT / 'install/update_v2ray.py')
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w') as archive:
            archive.writestr('v2ray', b'new core fixture')
        self.raw = stream.getvalue()

    def run_update(self, active=False, failed=False, bad_hash=False):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'etc/v2ray').mkdir(parents=True)
            (root / 'etc/v2ray/config.json').write_text('{}')
            dest = root / 'usr/bin/v2ray'
            dest.mkdir(parents=True)
            (dest / 'v2ray').write_bytes(b'old wrapper')
            (dest / 'v2ray-core').write_bytes(b'old core')
            name = 'v2ray-linux-64.zip'
            release = {'tag_name': 'fixture', 'assets': [{'name': name, 'browser_download_url': 'binary'}, {'name': name + '.dgst', 'browser_download_url': 'digest'}]}
            digest = '0' * 64 if bad_hash else hashlib.sha256(self.raw).hexdigest()
            def fetch(url):
                if url == 'binary': return self.raw
                if url == 'digest': return ('SHA256= ' + digest).encode()
                return json.dumps(release).encode()
            status_calls = 0
            def run(args, **kwargs):
                nonlocal status_calls
                code = 0
                if args[:2] == ['systemctl', 'is-active']:
                    status_calls += 1
                    code = 0 if active and (status_calls == 1 or not failed) else 3
                return subprocess.CompletedProcess(args, code)
            with patch.object(self.module, 'fetch', side_effect=fetch), patch.object(self.module.platform, 'machine', return_value='x86_64'), patch.object(self.module.subprocess, 'run', side_effect=run) as commands, patch.object(self.module.time, 'sleep'):
                if failed or bad_hash:
                    with self.assertRaises(RuntimeError): self.module.update(root)
                    self.assertEqual((dest / 'v2ray-core').read_bytes(), b'old core')
                    self.assertEqual((dest / 'v2ray').read_bytes(), b'old wrapper')
                else:
                    self.module.update(root)
                    self.assertEqual((dest / 'v2ray-core').read_bytes(), b'new core fixture')
                actions = [call.args[0] for call in commands.call_args_list if call.args[0][0] == 'systemctl']
                self.assertFalse(any('enable' in args for args in actions))
                if not active: self.assertFalse(any('restart' in args for args in actions))

    def test_stopped_service_stays_stopped(self): self.run_update()
    def test_failed_update_restores_immediate_previous_core(self): self.run_update(active=True, failed=True)
    def test_bad_hash_makes_no_changes(self): self.run_update(bad_hash=True)


if __name__ == '__main__':
    unittest.main()
