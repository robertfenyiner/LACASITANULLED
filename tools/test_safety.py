#!/usr/bin/env python3
"""Exercise SSH configuration transactions without reading or reloading real SSH."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SSHPortTest(unittest.TestCase):
    def run_edit(self, ports, reject=False, reload_fails=False):
        text = (ROOT / 'install/ports.sh').read_text()
        start = text.index('edit_openssh() {')
        function = text[start:text.index('\n}', start) + 2]
        original = '# preserved\nPort 22\nGatewayPorts no\nClientAliveInterval 30\n'
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            config = folder / 'sshd_config'
            config.write_text(original)
            sshd = folder / 'sshd'
            sshd.write_text('#!/bin/bash\nexit "${MOCK_REJECT:-0}"\n')
            sshd.chmod(0o755)
            log = folder / 'calls'
            script = '''
msg() { :; }
fun_trans() { printf '%s\\n' "$*"; }
verify_port() { return 0; }
systemctl() {
    [[ "$*" == 'reload ssh' ]] || return 99
    printf '%s\\n' "$*" >>"$MOCK_LOG"
    return "$MOCK_RELOAD"
}
'''.replace('%s\\n', '%s\n')
            env = os.environ | {'NETFREE_SSHD_CONFIG': str(config), 'NETFREE_SSHD_BIN': str(sshd), 'MOCK_REJECT': str(int(reject)), 'MOCK_RELOAD': str(int(reload_fails)), 'MOCK_LOG': str(log)}
            result = subprocess.run(['bash', '-c', script + function + '\nedit_openssh'], input=ports + '\n', capture_output=True, text=True, env=env)
            calls = log.read_text().splitlines() if log.exists() else []
            return result.returncode, config.read_text(), calls, original

    def test_invalid_port_does_not_modify_or_reload(self):
        code, text, calls, original = self.run_edit('22;bad')
        self.assertNotEqual(code, 0)
        self.assertEqual(text, original)
        self.assertEqual(calls, [])

    def test_failed_validation_preserves_running_config(self):
        code, text, calls, original = self.run_edit('2222', reject=True)
        self.assertNotEqual(code, 0)
        self.assertEqual(text, original)
        self.assertEqual(calls, [])

    def test_reload_failure_restores_original(self):
        code, text, calls, original = self.run_edit('2222', reload_fails=True)
        self.assertNotEqual(code, 0)
        self.assertEqual(text, original)
        self.assertEqual(calls, ['reload ssh', 'reload ssh'])

    def test_valid_edit_preserves_other_ssh_directives(self):
        code, text, calls, original = self.run_edit('0022 2222')
        self.assertEqual(code, 0)
        self.assertIn('Port 22\nPort 2222\n', text)
        self.assertIn('GatewayPorts no\nClientAliveInterval 30\n', text)
        self.assertEqual(calls, ['reload ssh'])

    def test_destructive_lockout_and_line_number_edits_are_removed(self):
        text = (ROOT / 'install/menu').read_text()
        self.assertNotIn('aviso_bock', text)
        start = text.index('monservi_fun() {')
        end = text.index('\ndropbear_pids()', start)
        self.assertNotIn('sed -i', text[start:end])
        for name in ['install-v2ray.sh', 'multi-v2ray-x/v2ray.sh']:
            text = (ROOT / name).read_text()
            start = text.index('updateProject() {')
            end = text.index('\n}', start)
            self.assertNotIn('iptables-restore', text[start:end])
            self.assertNotIn('restart rc-local', text[start:end])


if __name__ == '__main__':
    unittest.main()
