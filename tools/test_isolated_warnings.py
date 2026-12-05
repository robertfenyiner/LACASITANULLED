"""Source fragment tests: no installers, accounts, systemd, or real credentials."""
from pathlib import Path
import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('bot_config',ROOT/'install/bot_config.py')
bot=importlib.util.module_from_spec(spec)
spec.loader.exec_module(bot)


def bash(script, **kwargs):
    return subprocess.check_output(['bash','-c',script],text=True,timeout=3,**kwargs)


class PrivateBotTests(unittest.TestCase):
    def setUp(self):
        self.values=dict(zip(bot.FIELDS,['fixture-token', 'qa user *', 'pa$"s\\word;$(false)']))

    def test_private_storage_and_constant_service_arguments(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            bot.configure(self.values,root)
            config=root/bot.CONFIG.relative_to('/')
            unit=root/bot.UNIT.relative_to('/')
            self.assertEqual(config.stat().st_mode & 0o777,0o600)
            self.assertEqual(config.parent.stat().st_mode & 0o777,0o700)
            self.assertEqual(json.loads(config.read_text()),self.values)
            self.assertTrue(all(v not in unit.read_text() for v in self.values.values()))
            with patch.object(bot.os,'execve') as execute:
                bot.launch(config)
            command,args,env=execute.call_args.args
            self.assertEqual(command,'/bin/bash')
            self.assertEqual(args,['/bin/bash',bot.SCRIPT,'id'])
            self.assertTrue(all(v not in args for v in self.values.values()))
            self.assertEqual({k:env[k] for k in bot.FIELDS},self.values)

    def test_missing_or_multiline_input_does_not_write_anything(self):
        for invalid in [{},dict(self.values, NETFREE_BOT_USER='bad\nline')]:
            with tempfile.TemporaryDirectory() as d:
                with self.assertRaises(ValueError): bot.configure(invalid,Path(d))
                self.assertEqual(list(Path(d).iterdir()),[])

    def test_generated_unit_validates_without_starting_a_service(self):
        with tempfile.TemporaryDirectory() as d:
            unit=Path(d)/'NetfreeFixture.service'
            unit.write_text(bot.SERVICE)
            result=subprocess.run(['systemd-analyze','verify','--man=no',str(unit)],capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)

    def test_launch_rejects_exposed_config(self):
        with tempfile.TemporaryDirectory() as d:
            bot.configure(self.values,Path(d))
            config=Path(d)/bot.CONFIG.relative_to('/')
            config.chmod(0o644)
            with patch.object(bot.os,'execve') as execute:
                with self.assertRaises(ValueError): bot.launch(config)
                execute.assert_not_called()

    def test_argument_adapter_preserves_special_characters_and_legacy_calls(self):
        # Read only the newly added adapter, never run the actual bot body.
        text=(ROOT/'install/ADMbot.sh').read_text()
        adapter=text[:text.index('\nfi\n')+4]
        output='\nprintf "%s\\0" "$@"\nprintf "ENV=%s" "${NETFREE_BOT_PASSWORD-unset}"'
        env=dict(os.environ,**self.values)
        result=bash('set -- id\n'+adapter+output,env=env)
        self.assertEqual(result.split('\0'),['id',*self.values.values(),'ENV=unset'])
        legacy=bash('set -- id old-token old-user old-pass\n'+adapter+'\nprintf "%s|" "$@"',env={})
        self.assertEqual(legacy,'id|old-token|old-user|old-pass|')
        fail=subprocess.run(['bash','-c','set -- id\n'+adapter],env={},capture_output=True,text=True,timeout=3)
        self.assertEqual(fail.returncode,1)
        self.assertNotIn('fixture',fail.stderr)


class ShellFragmentTests(unittest.TestCase):
    def test_long_getopt_preserves_caption_and_rejects_unknown_options(self):
        text=(ROOT/'vendor/shellbot/ShellBot.sh').read_text()
        end=text.index('phone_number:\' \\')
        start=text.rindex('local __param',0,end)
        end=text.index('\n\n',end)
        block=text[start:end]
        script='f() {\n'+block+'\neval set -- "$__param"\nprintf "%s|" "$@"\n}\nf "$@"'
        good=subprocess.run(['bash','-c',script,'test','--caption','quoted * caption'],capture_output=True,text=True,timeout=3)
        self.assertEqual(good.returncode,0)
        self.assertEqual(good.stdout,'--caption|quoted * caption|--|')
        bad=subprocess.run(['bash','-c',script,'test','--unknown-fixture'],capture_output=True,text=True,timeout=3)
        self.assertNotEqual(bad.returncode,0)
        self.assertEqual(bad.stdout,'')

    def test_member_response_handles_json_and_delimited_values(self):
        text=(ROOT/'vendor/shellbot/ShellBot.sh').read_text()
        start=text.index('case $_BOT_TYPE_RETURN_ in',text.index('if [[ ${_BOT_RULES_[$i:user_status]} ]]'))
        end=text.index('esac',start)+4
        block=text[start:end]
        json_function=next(l for l in text.splitlines() if l.lstrip().startswith('Json()'))
        setup='ShellBot.getChatMember() { printf "%s" "$fixture"; }; _BOT_DELM_="|"; u_message_chat_id=123; u_message_from_id=456\n'
        for mode,fixture in [('json','{"result":{"status":"member"}}'),('value','a|b|true|d|e|member|other')]:
            env=dict(os.environ,_BOT_TYPE_RETURN_=mode,fixture=fixture)
            self.assertEqual(bash(json_function+'\n'+setup+block+'\nprintf "%s" "$status"',env=env),'member')

    def test_user_display_preserves_spaces_and_numeric_formatting(self):
        text=(ROOT/'install/C-SSR.sh').read_text()
        line=next(l for l in text.splitlines() if 'user_list_all=' in l and 'Nombre de usuario:' in l)
        self.assertIn('qa * name',bash('user_username="qa * name"; user_port=443\n'+line+'\nprintf "%s" "$user_list_all"'))
        for name in ['install/menu','usercodes','verifi']:
            text=(ROOT/name).read_text()
            line=next(l for l in text.splitlines() if 'RECIVED=$(echo "$(echo ' in l)
            self.assertEqual(bash('RECIVED="1+2+"; byte() { cat; }\n'+line+'\nprintf "%s" "$RECIVED"'),'3')

    def test_pid_vectors_never_expand_or_signal_process_groups(self):
        text=(ROOT/'install/menu').read_text()
        start=text.index('nf_kill_pids() {')
        function=text[start:text.index('\n}',start)+2]
        script=function+'\nkill() { printf "%s|" "$@"; }; printf "%s\\n" 42 731 0 1 -10 "$(printf %s $$)" "*" "42;false" | nf_kill_pids -9'
        self.assertEqual(bash(script),'-9|--|42|731|')
        self.assertEqual(bash(function+'\nkill() { exit 99; }; nf_kill_pids -15 </dev/null'),'')

    def test_port_and_rule_arrays_do_not_expand_globs(self):
        for filename,var,needle in [('install/menu','TTOTAL2','read -r -a TTOTAL2'),
                                    ('install/squid.sh','totalporta','read -r -a totalporta'),
                                    ('multi-v2ray-x/v2ray_util/global_setting/clean_iptables.sh','LINE_ARRAY','read -r -a LINE_ARRAY')]:
            text=(ROOT/filename).read_text(errors='replace')
            line=next(l for l in text.splitlines() if needle in l)
            with tempfile.TemporaryDirectory() as d:
                Path(d,'unwanted-file').touch()
                out=bash('DPORT="443 8443 *"; portasx="$DPORT"; LINE="$DPORT"\n'+line+'\nprintf "%s|" "${'+var+'[@]}"',cwd=d)
            self.assertEqual(out,'443|8443|*|')

    def test_ipv4_validation_keeps_ifs_local(self):
        text=(ROOT/'shadowsocks_install/haproxy.sh').read_text()
        start=text.index('valid_ip(){')
        function=text[start:text.index('\n}',start)+2]
        for ip,expected in [('192.168.1.1',0),('256.1.2.3',1),('1.2.3',1),('*',1)]:
            result=subprocess.check_output(['bash','-c',function+'\nIFS=,; valid_ip "$1"; status=$?; printf "%s|%s" "$status" "$IFS"','test',ip],text=True,timeout=3)
            self.assertEqual(result,f'{expected}|,')

    def test_cent_os_regex_is_literal_even_with_matching_files(self):
        line=next(l for l in (ROOT/'install/C-SSR.sh').read_text().splitlines() if "grep '7\\..*'" in l)
        command=line[line.index('grep '):]
        with tempfile.TemporaryDirectory() as d:
            Path(d,'7.unwanted').touch()
            yes=subprocess.run(['bash','-c',command],input='CentOS Linux release 7.9\n',text=True,cwd=d)
            no=subprocess.run(['bash','-c',command],input='CentOS Linux release 7x9\n',text=True,cwd=d)
        self.assertEqual(yes.returncode,0)
        self.assertNotEqual(no.returncode,0)

    def test_json_helper_preserves_spaces_and_reports_bad_input(self):
        text=(ROOT/'vendor/shellbot/ShellBot.sh').read_text()
        function=next(l for l in text.splitlines() if l.lstrip().startswith('Json()'))
        self.assertEqual(bash(function+"\nJson '.result.status' '{\"result\":{\"status\":\"member with spaces\"}}'"),'member with spaces\n')
        result=subprocess.run(['bash','-c',function+"\nJson '.result.status' '{bad'"],capture_output=True,timeout=3)
        self.assertNotEqual(result.returncode,0)

    def test_json_builders_preserve_append_and_optional_fields(self):
        text=(ROOT/'vendor/shellbot/ShellBot.sh').read_text()
        starts=[m for m in range(len(text)) if text.startswith('local -n __input=$__input',m)]
        count=0
        for start in starts:
            end=text.index('return $?',start)
            block=text[start:end]
            if '__input=${__input:+$__input,}' not in block: continue
            setup='__input=result; __type=photo; __media=https://example.test/image; __title="Example title"; __caption="Caption with spaces"; __width=640; __height=480; __id=fixture'
            out=bash('f() {\n'+setup+'\n'+block+'\n}\nf; f; printf "[%s]" "$result"')
            parsed=json.loads(out)
            self.assertEqual(len(parsed),2)
            self.assertEqual(parsed[0],parsed[1])
            self.assertEqual(parsed[0]['caption'],'Caption with spaces')
            count+=1
        self.assertEqual(count,2)

    def test_monitor_accumulator_and_associative_keys(self):
        text=(ROOT/'verifi').read_text()
        reset=next(l for l in text.splitlines() if 'local ONLINES=""' in l)
        append=next(l for l in text.splitlines() if 'ONLINES+=' in l)
        assignment=next(l for l in text.splitlines() if 'conexao["$user"]=' in l)
        script='f() {\n'+reset+'\ndeclare -A conexao; user="qa-user"; PID="2+"\n'+assignment+'\n'+append+'\nPID="3+"\n'+append+'\nprintf "%s|%s" "${ONLINES}0" "${conexao[$user]}"\n}\nf'
        self.assertEqual(bash(script),'2+3+0|2')
        sleep=next(l for l in text.splitlines() if 'sleep "$limseg"' in l)
        # Mock sleep, so the test cannot wait or enter the live monitor loop.
        self.assertEqual(bash('sleep() { printf "%s|" "$@"; }; limseg=300\n'+sleep),'300|')

    def test_undefined_temp_cleanup_is_removed(self):
        text=(ROOT/'install/squidpass.sh').read_text(encoding='latin1')
        self.assertNotIn('$_tmp',text)
        self.assertNotIn('source trans',text)


if __name__=='__main__': unittest.main()
