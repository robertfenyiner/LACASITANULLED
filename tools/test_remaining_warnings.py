"""Bot/monitor fragments run against fixtures only; the actual bot is never started."""
from pathlib import Path
import os,re,subprocess,tempfile,unittest

ROOT=Path(__file__).resolve().parents[1]

def function(name,filename='install/ADMbot.sh'):
    text=(ROOT/filename).read_text(errors='replace')
    match=re.search(r'(?m)^([ \t]*)'+re.escape(name)+r'\s*\(\)\s*\{',text)
    if match is None:raise AssertionError('Missing function: '+name)
    close=re.search(r'(?m)^'+re.escape(match[1])+r'\}',text[match.end():])
    if close is None:raise AssertionError('Missing function end: '+name)
    return text[match.start():match.end()+close.end()]

def run(script,*args,env=None,cwd=None):
    return subprocess.run(['bash','-c',script,'fixture',*args],env=env,cwd=cwd,capture_output=True,text=True,timeout=5)


class BotBoundariesTest(unittest.TestCase):
    def test_client_password_update_stops_on_hash_failure_without_changing_an_account(self):
        for file in ['install/menu','usercodes']:
            code=function('newclient',file)
            # End immediately after the password update, before any VPN file work.
            lines=code.splitlines(keepends=True)
            last=next(i for i,l in enumerate(lines) if 'usermod -p "$nf_client_hash"' in l)
            code=''.join(lines[:last+1])+'\n}'
            stubs='openssl() { IFS= read -r input; [[ $input == "fixture pass *" ]] || return 99; [[ $FAIL == 0 ]] || return 1; printf fixture-hash; }; usermod() { printf "%s|" "$@"; };\n'
            good=run(stubs+code+'\nnewclient "$@"','qa-user','fixture pass *',env=dict(os.environ,FAIL='0'))
            self.assertEqual(good.returncode,0,good.stderr)
            self.assertEqual(good.stdout,'-p|fixture-hash|--|qa-user|')
            bad=run(stubs+code+'\nnewclient "$@"','qa-user','fixture pass *',env=dict(os.environ,FAIL='1'))
            self.assertEqual(bad.returncode,1)
            self.assertEqual(bad.stdout,'')

    def test_credentials_are_literal_and_empty_values_never_authenticate(self):
        code=function('nf_bot_credentials_match')
        for stored_user,stored_pass,user,password,expected in [
            ('qa*','pw[1]','qa*','pw[1]',0),
            ('qa*','pw[1]','qa-other','pw1',1),
            ('qa user','pw $*','qa user','pw $*',0),
            ('','','','',1),
        ]:
            env=dict(os.environ,USERLIB=stored_user,PASSLIB=stored_pass)
            self.assertEqual(run(code+'\nnf_bot_credentials_match "$1" "$2"',user,password,env=env).returncode,expected)

    def test_online_state_does_not_execute_commands(self):
        code=function('nf_load_time_state')
        with tempfile.TemporaryDirectory() as folder:
            state=Path(folder)/'state'
            state.write_text('touch "$MARKER"\nTIMEUS[qa-user]=\'600\'\nTIMEUS[$(touch "$MARKER")]=\'99\'\n')
            env=dict(os.environ,MARKER=str(Path(folder)/'executed'))
            result=run(code+'\ndeclare -A TIMEUS; nf_load_time_state "$1"; printf "%s|%s" "${#TIMEUS[@]}" "${TIMEUS[qa-user]}"',str(state),env=env)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(result.stdout,'1|600')
            self.assertFalse(Path(env['MARKER']).exists())

    def test_duplicate_account_check_stops_before_useradd_and_hides_plaintext_comment(self):
        stubs='getent() { return "$EXISTS"; }; date() { printf 2099-01-01; }; openssl() { printf fixture-hash; }; useradd() { printf "%s\\0" "$@"; };\n'
        targets=[('install/ADMbot.sh','add_user')]
        for file,fn in targets:
            with self.subTest(source=file,function=fn):
                source=function(fn,file)
                # Only the creation prefix is run; all following database/account work is excluded.
                lines=source.splitlines(keepends=True)
                last=next(i for i,l in enumerate(lines) if l.lstrip().startswith('useradd '))
                code=''.join(lines[:last+1])+'\n}'
                self.assertNotIn('cat /etc/passwd',code)
                env=dict(os.environ,EXISTS='0')
                duplicate=run(stubs+code+'\n'+fn+' "$@"','qa-user','fixture-secret','30','2',env=env)
                self.assertEqual(duplicate.returncode,1)
                self.assertEqual(duplicate.stdout,'')
                env['EXISTS']='2'
                created=run(stubs+code+'\n'+fn+' "$@"','qa-user','fixture-secret','30','2',env=env)
                self.assertEqual(created.returncode,0,created.stderr)
                args=created.stdout.rstrip('\0').split('\0')
                self.assertIn('fixture-hash',args)
                self.assertIn('qa-user',args)
                self.assertNotIn('fixture-secret',created.stdout)

    def test_panel_account_guards_reject_duplicates_before_creation(self):
        for file in ['install/menu','usercodes']:
            for fn in ['add_user','add_hwid','add_token']:
                body=function(fn,file)
                line=next(l for l in body.splitlines() if 'getent passwd "$1"' in l)
                script='getent() { return "$EXISTS"; }; f() {\n'+line+'\nprintf PROCEED\n}\nf qa-fixture'
                for exists,code,expected in [('0',1,''),('2',0,'PROCEED')]:
                    result=run(script,env=dict(os.environ,EXISTS=exists))
                    self.assertEqual(result.returncode,code,result.stderr)
                    self.assertEqual(result.stdout,expected)

    def test_command_and_translation_arrays_preserve_literal_words(self):
        for name,skip in [('cript_fun',1),('tradutor_fun',2)]:
            text=(ROOT/'install/ADMbot.sh').read_text()
            if name not in text:
                # Locate the translation function by its safe helper call instead of label spelling.
                at=text.index('RET=$(nf_bot_translate')
                starts=list(re.finditer(r'(?m)^(\w+)\(\) \{',text[:at]))
                name=starts[-1][1]
            body=function(name)
            decl=next(l for l in body.splitlines() if 'local -a array=' in l)
            header=next(l for l in body.splitlines() if 'for ((i =' in l)
            script='f() {\n'+decl+'\n'+header+'\nprintf "%s|" "${array[$i]}"\ndone\n}\nf "$@"'
            with tempfile.TemporaryDirectory() as folder:
                Path(folder,'expanded-file').touch()
                args=['command','language','two words','*'] if skip==2 else ['command','two words','*']
                result=run(script,*args,cwd=folder)
            self.assertEqual(result.stdout,'two words|*|',result.stderr)
        text=(ROOT/'install/ADMbot.sh').read_text()
        line=next(l for l in text.splitlines() if 'read -r -a comando' in l)
        script='declare -A message_text; id=1; message_text[1]="/test * literal"\n'+line+'\nprintf "%s|" "${comando[@]}"'
        with tempfile.TemporaryDirectory() as folder:
            Path(folder,'expanded-file').touch()
            self.assertEqual(run(script,cwd=folder).stdout,'/test|*|literal|')

    def test_translation_falls_back_without_sourcing_a_translator(self):
        code=function('nf_bot_translate')
        missing='command() { if [[ $1 == -v && $2 == trans ]]; then return 1; fi; builtin command "$@"; };\n'
        result=run(missing+code+'\nnf_bot_translate en "$1"','literal * $(false)')
        self.assertEqual(result.stdout,'literal * $(false)\n')
        with tempfile.TemporaryDirectory() as folder:
            trans=Path(folder)/'trans';trans.write_text('#!/bin/bash\nprintf "%s|" "$@"\n');trans.chmod(0o755)
            env=dict(os.environ,PATH=folder+':'+os.environ['PATH'])
            translated=run(code+'\nnf_bot_translate en "$1"','two words *',env=env)
            self.assertEqual(translated.stdout,'-b|:en|two words *|')

    def test_openvpn_bot_action_rejects_missing_credentials_before_any_action(self):
        code=function('openadd_fun')
        for args in [[],['fixture-user']]:
            result=run(code+'\nopenadd_fun "$@"',*args)
            self.assertEqual(result.returncode,1)
            self.assertEqual(result.stdout,'')

    def test_display_uses_joined_command_array_not_implicit_first_element(self):
        code=function('teste_fun')
        lines=[l for l in code.splitlines() if not l.lstrip().startswith('#') and 'bot_retorno' in l and 'comando[*]' in l]
        self.assertEqual(len(lines),1)
        result=run('fun_trans() { printf label; }; comando=(one "two words" three);\n'+lines[0]+'\nprintf "%s" "$bot_retorno"')
        self.assertIn('one two words three',result.stdout)


class ReportingTest(unittest.TestCase):
    def test_unlock_controller_preserves_valid_accounts_in_an_isolated_fixture(self):
        source=(ROOT/'desbloqueo.sh').read_text()
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);vps=root/'VPS';(vps/'controlador').mkdir(parents=True)
            users=['qa-expired','qa-valid','qa-never']
            passwd=root/'passwd'
            passwd.write_text(''.join(f'{u}:x:900:900::/home/{u}:/bin/false\n' for u in users))
            for name in ['VPS-MXuser','User-HWID','User-TOKEN']:
                (vps/name).write_text('\n'.join(users)+'\n')
            source=source.replace('/etc/VPS-MX',str(vps)).replace('/etc/passwd',str(passwd))
            self.assertNotIn('/etc/VPS-MX',source)
            self.assertNotIn('/etc/passwd',source)
            stubs=r'''usermod() { printf 'UNLOCK %s\n' "$*" >>"$ACTIONS"; }
userdel() { printf 'DELETE %s\n' "$*" >>"$ACTIONS"; }
chage() {
    case $2 in
        qa-expired) printf 'Account expires : 2020-01-01\n' ;;
        qa-valid) printf 'Account expires : 2099-01-01\n' ;;
        qa-never) printf 'Account expires : never\n' ;;
    esac
}
'''
            env=dict(os.environ,ACTIONS=str(root/'actions'))
            result=run(stubs+source,env=env)
            self.assertEqual(result.returncode,0,result.stderr)
            actions=Path(env['ACTIONS']).read_text().splitlines()
            deleted=[l for l in actions if l.startswith('DELETE')]
            self.assertEqual(len(deleted),3)
            self.assertTrue(all(l.endswith('qa-expired') for l in deleted))
            for name in ['VPS-MXuser','User-HWID','User-TOKEN']:
                self.assertEqual(set((vps/name).read_text().splitlines()),{'qa-valid','qa-never'})

    def test_dns_entries_validate_both_addresses_without_touching_resolver(self):
        code=function('nf_dns_entries','install/menu')
        good=run(code+'\nnf_dns_entries "$@"','1.1.1.1','2606:4700:4700::1111')
        self.assertEqual(good.stdout,'nameserver 1.1.1.1\nnameserver 2606:4700:4700::1111\n')
        single=run(code+'\nnf_dns_entries "$@"','9.9.9.9','')
        self.assertEqual(single.stdout,'nameserver 9.9.9.9\n')
        for invalid in ['not-an-ip','1.1.1.1\nnameserver 127.0.0.1','999.1.2.3']:
            bad=run(code+'\nnf_dns_entries "$@"','1.1.1.1',invalid)
            self.assertEqual(bad.returncode,1)
            self.assertEqual(bad.stdout,'')

    def test_expiry_cleanup_cannot_activate_a_stopped_v2ray(self):
        text=(ROOT/'limv2ray').read_text()
        tail=text[text.index('# A periodic cleanup'):]
        stubs='systemctl() { return "$ACTIVE"; }; expirados() { printf CLEANED; }; v2ray() { printf RESTARTED >&2; };\n'
        for active,expected in [('1',''),('0','CLEANED')]:
            result=run(stubs+tail,env=dict(os.environ,ACTIVE=active))
            self.assertEqual(result.stdout,expected)
            self.assertEqual(result.returncode,0)

    def test_disabled_notification_entrypoint_has_no_state_or_network_reads(self):
        source=(ROOT/'SCRIPT-8.4/Utilidad/rebootnb').read_text()
        for command in ['curl ','wget ','less ','cat ']:self.assertNotIn(command,source)
        result=subprocess.run(['bash',str(ROOT/'SCRIPT-8.4/Utilidad/rebootnb')],capture_output=True,text=True,timeout=3)
        self.assertEqual(result.returncode,0)
        self.assertEqual(result.stdout,'')

    def test_monitor_does_not_read_disabled_notification_payloads(self):
        source=(ROOT/'SCRIPT-8.4/Utilidad/monitor.sh').read_text()
        self.assertNotIn('/controlador/IDT.log',source)
        self.assertNotIn('/controlador/nombre.log',source)
        code=function('ureset_python','SCRIPT-8.4/Utilidad/monitor.sh')
        with tempfile.TemporaryDirectory() as folder:
            log=Path(folder)/'ports';log.write_text('8080\n')
            code=code.replace('/etc/VPS-MX/PortPD.log',str(log))
            stubs='ps() { printf "root 123 active-pydic-8080\\n"; }; screen() { printf UNEXPECTED; };\n'
            self.assertEqual(run(stubs+code+'\nureset_python').stdout,'')


if __name__=='__main__':unittest.main()
