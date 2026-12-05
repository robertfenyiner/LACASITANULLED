#!/usr/bin/env python3
"""Exercise selection and user-list invariants without real accounts or services."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


def get_function(name,text):
    start=text.index(name+'() {')
    return text[start:text.index('\n}',start)+2]


class SelectionTest(unittest.TestCase):
    def test_rejects_patterns_and_accepts_exact_numeric_choice(self):
        for name in ['install/menu','usercodes','chekuser.sh','install/wireguard.sh']:
            with self.subTest(source=name):
                function=get_function('selection_fun',(ROOT/name).read_text())
                script='fun_trans() { printf "%s\\n" "$*"; }\n'+function+'\nselection_fun 3'
                result=subprocess.run(['bash','-c',script],input='*\n[0-9]\n1|2\n-1\n9999999999999999999999\n4\n2\n',text=True,capture_output=True,timeout=3,check=True)
                self.assertEqual(result.stdout,'2\n')

    def test_zero_and_eof_without_infinite_loop(self):
        function=get_function('selection_fun',(ROOT/'install/menu').read_text())
        script='fun_trans() { printf "%s\\n" "$*"; }\n'+function+'\nselection_fun 19'
        self.assertEqual(subprocess.run(['bash','-c',script],input='0\n',text=True,capture_output=True,timeout=3,check=True).stdout,'0\n')
        eof=subprocess.run(['bash','-c',script],input='',text=True,capture_output=True,timeout=3)
        self.assertNotEqual(eof.returncode,0)

    def test_does_not_overwrite_parent_loop_variables(self):
        function=get_function('selection_fun',(ROOT/'install/menu').read_text())
        script='fun_trans() { :; }\ni=77\nrange=(keep intact)\n'+function+'\nselection_fun 2\nprintf "%s|%s" "$i" "${range[*]}"'
        output=subprocess.run(['bash','-c',script],input='1\n',text=True,capture_output=True,check=True).stdout
        self.assertEqual(output,'1\n77|keep intact')


class UserChoicesTest(unittest.TestCase):
    def test_one_based_indexes_preserve_first_real_user(self):
        for name in ['install/menu','usercodes']:
            function=get_function('nf_load_user_choices',(ROOT/name).read_text())
            script='users() { printf "%s\\n" "" alpha "" "qa*" beta; }\n'+function+'\nnf_load_user_choices users\nprintf "COUNT=%s\\n" "${#usuarios_ativos[@]}"\nprintf "USER=%s\\n" "${usuarios_ativos[@]:1}"\nprintf "FIRST=%s" "${usuarios_ativos[1]}"'
            with tempfile.TemporaryDirectory() as folder:
                Path(folder,'qa-unwanted-expansion').touch()
                result=subprocess.check_output(['bash','-c',script],text=True,cwd=folder)
            self.assertEqual(result,'COUNT=4\nUSER=alpha\nUSER=qa*\nUSER=beta\nFIRST=alpha')

    def test_empty_producer_has_only_dummy_index(self):
        function=get_function('nf_load_user_choices',(ROOT/'install/menu').read_text())
        script='users() { printf "\\n\\n"; }\n'+function+'\nnf_load_user_choices users\nprintf "%s" "${#usuarios_ativos[@]}"'
        self.assertEqual(subprocess.check_output(['bash','-c',script],text=True),'1')

    def test_all_numbered_user_loops_skip_dummy(self):
        for name in ['install/menu','usercodes']:
            source=(ROOT/name).read_text()
            self.assertNotIn('for us in "${usuarios_ativos[@]}"; do',source)
            self.assertNotIn('${#usuarios_ativos[@]} -eq 0',source)


class ScalarArgumentsTest(unittest.TestCase):
    def test_option_labels_do_not_expand_filename_wildcards(self):
        for name in ['install/menu','chekuser.sh']:
            code=get_function('menu_func',(ROOT/name).read_text())
            stubs='msg() { printf "%s\\n" "$2"; }\nfun_trans() { printf "%s\\n" "$*"; }\n'
            with tempfile.TemporaryDirectory() as folder:
                Path(folder,'SHOULD_NOT_APPEAR').touch()
                output=subprocess.check_output(['bash','-c',stubs+code+'\nmenu_func "-vd etiqueta *"'],text=True,cwd=folder)
            self.assertIn('*',output)
            self.assertNotIn('SHOULD_NOT_APPEAR',output)

    def test_port_parser_does_not_append_literal_braces(self):
        import re
        for name in ['install/menu','install/slowdns.sh','usercodes','verifi']:
            source=(ROOT/name).read_text()
            command=next(line.strip() for line in source.splitlines() if line.strip().startswith("Port=$(printf '%s\\n' \"$port\""))
            script='port="sshd 123 root 3u IPv4 456 0t0 TCP *:22"\n'+command+'\nprintf "%s" "$Port"'
            self.assertEqual(subprocess.check_output(['bash','-c',script],text=True),'22')


if __name__=='__main__':unittest.main()
