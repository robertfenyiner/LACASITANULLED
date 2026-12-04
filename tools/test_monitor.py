#!/usr/bin/env python3
"""Regression: monitoring must respect intentionally disabled services."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class MonitorTest(unittest.TestCase):
    def run_state(self, active, enabled):
        source = (Path(__file__).resolve().parents[1] / 'SCRIPT-8.4/Utilidad/monitor.sh').read_text()
        function = source[source.index('EstadoServicio() {'):source.index('\n# Comienzo')]
        with tempfile.TemporaryDirectory() as folder:
            script = '''
DIR="$1"
ARCHIVO=monitor.html
systemctl() {
    case "$*" in
        "--quiet is-active v2ray") return "$2ACTIVE" ;;
        "--quiet is-enabled v2ray") return "$2ENABLED" ;;
        "restart v2ray") echo restarted >>"$DIR/restarts"; return 0 ;;
        *) return 1 ;;
    esac
}
'''.replace('"$2ACTIVE"', str(0 if active else 1)).replace('"$2ENABLED"', str(0 if enabled else 1))
            subprocess.run(['bash', '-c', script + function + '\nEstadoServicio v2ray', 'test', folder], check=True)
            return (Path(folder) / 'restarts').exists(), (Path(folder) / 'monitor.html').read_text()

    def test_disabled_stays_off(self):
        restarted, html = self.run_state(False, False)
        self.assertFalse(restarted)
        self.assertIn('DESHABILITADO', html)

    def test_enabled_failure_is_restarted(self):
        restarted, html = self.run_state(False, True)
        self.assertTrue(restarted)
        self.assertIn('REINICIADO', html)

    def test_active_is_left_running(self):
        restarted, html = self.run_state(True, True)
        self.assertFalse(restarted)
        self.assertIn('ACTIVO', html)


if __name__ == '__main__':
    unittest.main()
