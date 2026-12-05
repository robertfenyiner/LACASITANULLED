"""Exercise dependency/state boundaries with fake files and mocked commands only."""
from pathlib import Path
import importlib.util
import os
import re
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


def function(name,filename):
    text=(ROOT/filename).read_text(errors='replace')
    match=re.search(r'(?m)^'+re.escape(name)+r'\s*\(\)\s*\{',text)
    if match is None:raise AssertionError((name,filename))
    return text[match.start():text.index('\n}',match.start())+2]


def shell(script,*args,env=None,cwd=None):
    return subprocess.run(['bash','-c',script,'fixture',*args],env=env,cwd=cwd,
                          capture_output=True,text=True,timeout=5)


class StateTests(unittest.TestCase):
    def test_time_state_is_data_and_handles_duplicates_and_final_line(self):
        for name in ['install/menu','usercodes']:
            with self.subTest(source=name), tempfile.TemporaryDirectory() as folder:
                path=Path(folder)/'state with spaces'
                content="TIMEUS[alpha]='300'\nTIMEUS[_qa-test.2$]='600'\nTIMEUS[alpha]='900'"
                path.write_text(content)
                script=function('nf_load_time_state',name)+'\ndeclare -A TIMEUS; nf_load_time_state "$1"; printf "%s|%s" "${TIMEUS[alpha]}" "${TIMEUS[_qa-test.2$]}"'
                result=shell(script,str(path))
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual(result.stdout,'900|600')
                self.assertEqual(path.read_text(),content)

    def test_malformed_and_executable_state_is_never_evaluated(self):
        for name in ['install/menu','usercodes']:
            with tempfile.TemporaryDirectory() as folder:
                path=Path(folder)/'state'
                path.write_text("touch \"$MARKER\"\nTIMEUS[x]='1'; touch \"$MARKER\"\nTIMEUS[$(touch \"$MARKER\")]='2'\nTIMEUS[beta]='$(touch \"$MARKER\")'\nOTHER='3'\nTIMEUS[valid]='1200'\n")
                env=dict(os.environ,MARKER=str(Path(folder)/'executed'))
                script=function('nf_load_time_state',name)+'\ndeclare -A TIMEUS; nf_load_time_state "$1"; printf "%s|%s" "${#TIMEUS[@]}" "${TIMEUS[valid]}"'
                result=shell(script,str(path),env=env)
                self.assertEqual(result.stdout,'1|1200')
                self.assertFalse(Path(env['MARKER']).exists())

    def test_missing_state_is_private_and_symlinks_are_rejected(self):
        code=function('nf_load_time_state','install/menu')
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'new-state'
            self.assertEqual(shell(code+'\ndeclare -A TIMEUS; nf_load_time_state "$1"',str(path)).returncode,0)
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            path.write_text("TIMEUS[alpha]='1'\n")
            link=Path(folder)/'link';link.symlink_to(path)
            result=shell(code+'\ndeclare -A TIMEUS; nf_load_time_state "$1"',str(link))
            self.assertEqual(result.returncode,1)
            self.assertEqual(path.read_text(),"TIMEUS[alpha]='1'\n")


class ProtocolBoundaryTests(unittest.TestCase):
    def test_port_checks_compare_service_and_port_fields(self):
        code=function('verify_port','install/ports.sh')
        fixture='port() { printf "%s\\n" "sshd 22" "squid-1 3128" "other 2222"; }\n'
        for service,port,expected in [('sshd','22',0),('ssh','22',0),('squid','3128',0),('squid','22',1),('squid','222',0),('squid','2222',1),('squid','00022',1)]:
            with self.subTest(service=service,port=port):
                result=shell(fixture+code+'\nverify_port "$1" "$2"',service,port)
                self.assertEqual(result.returncode,expected,result.stderr)

    def test_port_checks_reject_invalid_input_without_running_producer(self):
        code=function('verify_port','install/ports.sh')
        for value in ['0','65536','9999999999999999999','*','22; false','-1','']:
            result=shell('port() { printf called >&2; exit 99; };\n'+code+'\nverify_port squid "$1"',value)
            self.assertEqual(result.returncode,1)
            self.assertNotIn('called',result.stderr)

    def test_shellbot_exec_preserves_argument_boundaries_and_literal_globs(self):
        text=(ROOT/'vendor/shellbot/ShellBot.sh').read_text()
        line=next(l for l in text.splitlines() if 'stdout=${_BOT_RULES_[$i:exec]' in l)
        setup='declare -A _BOT_RULES_; i=0; uid=1; _BOT_RULES_[0:exec]=\'printf "%s|" "$@"\'; FlagConv() { printf "%s" "$2"; }; args=("$@")\n'
        with tempfile.TemporaryDirectory() as folder:
            Path(folder,'unwanted-expansion').touch()
            result=shell(setup+line+'\nprintf "%s" "$stdout"','two words','*','$(touch executed)',cwd=folder)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(result.stdout,'two words|*|$(touch executed)|')
            self.assertFalse(Path(folder,'executed').exists())

    def test_v2ray_runner_is_a_child_and_removes_download_staging(self):
        code=function('nf_run_v2ray_installer','install/menu')
        with tempfile.TemporaryDirectory() as folder:
            fixture=Path(folder)/'fixture.sh'
            fixture.write_text('#!/bin/bash\nPARENT=changed; printf "%s|" "$@"\nexit 7\n')
            env=dict(os.environ,TMPDIR=folder,FIXTURE=str(fixture))
            fake='curl() { cp -- "$FIXTURE" "${!#}"; }; PARENT=unchanged\n'
            result=shell(fake+code+'\nnf_run_v2ray_installer --remove "two words"; status=$?; printf "%s|%s" "$status" "$PARENT"',env=env)
            self.assertEqual(result.stdout,'--remove|two words|7|unchanged')
            self.assertEqual(sorted(p.name for p in Path(folder).iterdir()),['fixture.sh'])

    def test_v2ray_runner_rejects_failed_empty_or_invalid_downloads(self):
        code=function('nf_run_v2ray_installer','install/menu')
        for mode in ['failed','empty','syntax']:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as folder:
                fixture=Path(folder)/'fixture.sh'
                fixture.write_text('printf "unclosed' if mode=='syntax' else '')
                env=dict(os.environ,TMPDIR=folder,FIXTURE=str(fixture))
                fake='curl() { return 22; }' if mode=='failed' else 'curl() { cp -- "$FIXTURE" "${!#}"; }'
                result=shell(fake+'\n'+code+'\nnf_run_v2ray_installer',env=env)
                self.assertNotEqual(result.returncode,0)
                self.assertEqual(sorted(p.name for p in Path(folder).iterdir()),['fixture.sh'])


class InstallerDependencyTests(unittest.TestCase):
    def test_main_stops_after_dependency_time_or_profile_failure(self):
        stubs='help() { :; }; colorEcho() { :; }; checkSys() { :; }; closeSELinux() { :; }; updateProject() { :; }; installFinish() { printf FINISHED; };\n'
        for filename in ['install-v2ray.sh','multi-v2ray-x/v2ray.sh']:
            for failing in ['installDependent','timeSync','profileInit']:
                callbacks='\n'.join(name+'() { return '+('4' if name==failing else '0')+'; }' for name in ['installDependent','timeSync','profileInit'])
                script=stubs+callbacks+'\n'+function('main',filename)+'\nmain'
                result=shell(script,env=dict(os.environ,HELP='0',REMOVE='0',INSTALL_WAY='1'))
                self.assertEqual(result.returncode,1,result.stderr)
                self.assertNotIn('FINISHED',result.stdout)
            script=stubs+'removeV2Ray() { return 7; }; installDependent() { printf UNEXPECTED; };\n'+function('main',filename)+'\nmain'
            result=shell(script,env=dict(os.environ,HELP='0',REMOVE='1',INSTALL_WAY='1'))
            self.assertEqual(result.returncode,7)
            self.assertNotIn('UNEXPECTED',result.stdout)

    def test_menu_does_not_report_success_after_installer_failure(self):
        text=(ROOT/'install/menu').read_text()
        calls=[l for l in text.splitlines() if l.strip().startswith('nf_run_v2ray_installer ') or l.strip()=='nf_run_v2ray_installer']
        self.assertEqual(len(calls),2)
        for call in calls:
            script='nf_run_v2ray_installer() { return 9; }; msg() { printf ERROR; };\nf() {\n'+call+'\nprintf UNEXPECTED\n}\nf'
            result=shell(script)
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertEqual(result.stdout,'ERROR')

    def test_dependency_installation_uses_only_selected_package_manager(self):
        for filename in ['install-v2ray.sh','multi-v2ray-x/v2ray.sh']:
            code=function('installDependent',filename)
            stubs='apt-get() { printf "APT:%s\\n" "$*"; }; dnf() { printf "DNF:%s\\n" "$*"; }; yum() { printf "YUM:%s\\n" "$*"; }; python3() { :; }; curl() { exit 99; }; wget() { exit 99; }\n'
            for manager in ['apt-get','dnf','yum']:
                result=shell(stubs+code+'\nPACKAGE_MANAGER=$1; installDependent',manager)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertIn('python3-pip',result.stdout)
                self.assertNotIn('netlify',result.stdout)
                self.assertEqual(len(result.stdout.splitlines()),2 if manager=='apt-get' else 1)
            result=shell('apt-get() { return 13; };\n'+code+'\nPACKAGE_MANAGER=apt-get; installDependent')
            self.assertEqual(result.returncode,1)

    def test_profile_is_edited_as_data_not_sourced(self):
        for filename in ['install-v2ray.sh','multi-v2ray-x/v2ray.sh']:
            with tempfile.TemporaryDirectory() as folder:
                path=Path(folder)/'fixture-profile'
                path.write_text('touch "$HOME/executed"\nexport old_v2ray=unused\n')
                env=dict(os.environ,HOME=folder,ENV_FILE='fixture-profile',INSTALL_WAY='1')
                result=shell(function('profileInit',filename)+'\nprofileInit; profileInit; printf "%s" "$PYTHONIOENCODING"',env=env)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertTrue(result.stdout.endswith('utf-8'))
                self.assertFalse(Path(folder,'executed').exists())
                self.assertNotIn('old_v2ray',path.read_text())
                self.assertEqual(path.read_text().count('export PYTHONIOENCODING=utf-8'),1)

    def test_time_sync_does_not_report_success_after_failure_or_missing_client(self):
        setup=r'''command() {
            if [[ $1 == -v && ( $2 == ntpdate || $2 == chronyc ) ]]; then
                [[ $2 == "$AVAILABLE" ]]; return $?
            fi
            builtin command "$@"
        }
        ntpdate() { printf 'NTP MOCK\n'; return "$STATUS"; }
        chronyc() { printf 'CHRONY MOCK\n'; return "$STATUS"; }
        date() { printf 'DATE MOCK\n'; }
        '''
        for filename in ['install-v2ray.sh','multi-v2ray-x/v2ray.sh']:
            for client,status in [('ntpdate','0'),('chronyc','0'),('ntpdate','1'),('none','0')]:
                env=dict(os.environ,INSTALL_WAY='0',AVAILABLE=client,STATUS=status)
                result=shell(setup+function('timeSync',filename)+'\ntimeSync',env=env)
                success=client!='none' and status=='0'
                self.assertEqual(result.returncode,0 if success else 1,result.stderr)
                self.assertEqual('Time Sync Success' in result.stdout,success)

    def test_terminal_pause_keeps_subshell_and_does_not_echo_byte(self):
        for filename in ['ZETA/sha/Instalador-libev.sh','shadowsocks_install/haproxy.sh','shadowsocks_install/shadowsocks-all.sh',
                         'shadowsocks_install/shadowsocks-go.sh','shadowsocks_install/shadowsocks-libev-debian.sh',
                         'shadowsocks_install/shadowsocks-libev.sh','shadowsocks_install/shadowsocks.sh','shadowsocks_install/shadowsocksR.sh']:
            line=next(l for l in (ROOT/filename).read_text().splitlines() if '(get_char >/dev/null)' in l)
            result=shell('PARENT=original; get_char() { PARENT=changed; printf x; };\n'+line+'\nprintf "%s" "$PARENT"')
            self.assertEqual(result.stdout,'original')

    def test_inventory_missing_dependencies_performs_no_installation(self):
        spec=importlib.util.spec_from_file_location('inventory',ROOT/'tools/check_dependencies.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        def forbidden(*a,**kw):raise AssertionError('No command should run when binaries are absent')
        report=module.inventory(which=lambda command:None,runner=forbidden)
        self.assertTrue(all(not present for group in report['groups'].values() for present in group.values()))
        self.assertEqual(report['python_versions'],{})


if __name__=='__main__':unittest.main()
