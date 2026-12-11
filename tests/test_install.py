import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.home = self.root / 'home'
        self.home.mkdir()
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.mock('git', '''#!/usr/bin/env python3
import os, pathlib, sys
if sys.argv[1:2] == ['-C']:
 print((pathlib.Path(sys.argv[2])/'.mock-origin').read_text()); sys.exit(0)
if os.environ.get('TEST_FAIL_URL') and any(os.environ['TEST_FAIL_URL'] in arg for arg in sys.argv): sys.exit(1)
p=pathlib.Path(sys.argv[-1]); (p/'.git').mkdir(parents=True)
(p/'.mock-origin').write_text(sys.argv[-2])
if 'ponytail' in str(p) or 'agentic-awesome-skills' in str(p):
 q=p/'skills'/'example'; q.mkdir(parents=True); (q/'SKILL.md').write_text('---\\nname: example\\ndescription: auto activate\\n---\\nBody\\n')
if 'modern-web-guidance' in str(p):
 q=p/'skills'/'modern-web-guidance'; (q/'guides').mkdir(parents=True)
 (q/'SKILL.md').write_text('Google web skill'); (q/'guides/dialog.md').write_text('Dialog guide')
 (p/'LICENSE').write_text('Upstream license')
if 'paulirish-skills' in str(p):
 for name in ('grizzled-red-teaming','accretion-bouncer','codebase-reckoning','rethink','lexicon','authoring-agentic-skills'):
  q=p/'skills'/name; q.mkdir(parents=True)
  (q/'SKILL.md').write_text(f'Paul skill {name}')
 (p/'skills/grizzled-red-teaming/grizz.md').write_text('Grizz persona')
 (p/'skills/accretion-bouncer/accretion_bouncer.md').write_text('Bouncer persona')
''')
        self.mock('graphify', '''#!/usr/bin/env python3
import os, pathlib
p=pathlib.Path(os.environ['HOME'])/'.codex/skills/graphify'; p.mkdir(parents=True)
(p/'SKILL.md').write_text('---\\nname: graphify\\ndescription: auto activate\\n---\\nBody\\n')
''')
        self.mock('zsh', '#!/bin/sh\nexit 0\n')
        self.mock('agy', '#!/bin/sh\nprintf "deploychan  http\\nkeenable  http\\nxerj  stdio\\n"\n')
        self.mock('shellcheck', '#!/bin/sh\nexit 0\n')
        self.mock('node', '#!/bin/sh\nprintf "v22.12.0\\n"\n')
        self.mock('npm', '#!/bin/sh\nexit 0\n')
        self.mock('npx', '#!/bin/sh\nexit 0\n')
        self.env = dict(os.environ, HOME=str(self.home), XDG_DATA_HOME=str(self.home / '.local/share'), PATH=str(self.bin) + os.pathsep + os.environ['PATH'])
        self.env.pop('CODEX_HOME', None)
        self.env.pop('ZSH_CUSTOM', None)

    def mock(self, name, content):
        path = self.bin / name
        path.write_text(content)
        path.chmod(0o755)

    def run_installer(self, *args, env=None, xerj=False):
        skip = ['--skip-obsidian'] + ([] if xerj else ['--skip-xerj'])
        return subprocess.run(['bash', str(ROOT / 'install.sh'), '--targets', 'agy', *skip, *args], env=env or self.env, cwd=self.root, text=True, capture_output=True)

    def test_dry_run_does_not_mutate_home_and_reports_order(self):
        result = self.run_installer('--dry-run')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(self.home.iterdir()), [])
        offsets = [result.stdout.index(f'{i}/10 ') for i in range(1, 11)]
        self.assertEqual(offsets, sorted(offsets))

    def test_codex_dry_run_never_invokes_codex(self):
        self.mock('codex', '#!/bin/sh\ntouch "$HOME/was-invoked"\n')
        result = subprocess.run(['bash', str(ROOT / 'install.sh'), '--targets', 'codex', '--skip-xerj', '--skip-zsh', '--dry-run'], env=self.env, cwd=self.root, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_obsidian_flags_reach_shared_helper_and_failure_stops(self):
        self.mock('python3', '#!' + sys.executable + '''
import json, os, pathlib, sys
if len(sys.argv) > 1 and pathlib.Path(sys.argv[1]).name == 'install-obsidian.py':
 (pathlib.Path(os.environ['HOME'])/'obsidian-args.json').write_text(json.dumps(sys.argv[2:]))
 sys.exit(int(os.environ.get('TEST_OBSIDIAN_EXIT', '0')))
os.execv(sys.executable, [sys.executable, *sys.argv[1:]])
''')
        cmd = ['bash', str(ROOT / 'install.sh'), '--targets', 'agy', '--skip-xerj', '--skip-zsh',
               '--obsidian-vault', '/test/Vault with spaces', '--obsidian-repo', '/test/Repo with spaces', '--obsidian-write']
        result = subprocess.run(cmd, env=self.env, cwd=self.root, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        args = json.loads((self.home / 'obsidian-args.json').read_text())
        self.assertEqual(args[args.index('--vault') + 1], '/test/Vault with spaces')
        self.assertEqual(args[args.index('--repo') + 1], '/test/Repo with spaces')
        self.assertIn('--enable-writes', args)
        failed = subprocess.run(cmd, env=dict(self.env, TEST_OBSIDIAN_EXIT='7'), cwd=self.root, text=True, capture_output=True)
        self.assertNotEqual(failed.returncode, 0)
        self.assertNotIn('9/10 Global instructions', failed.stdout)
        self.assertNotIn('10/10 Choirboy', failed.stdout)

    def test_only_obsidian_bypasses_other_clis_and_components(self):
        self.mock('python3', '#!' + sys.executable + '''
import json, os, pathlib, sys
if len(sys.argv) > 1 and sys.argv[1] == '-c':
 os.execv(sys.executable, [sys.executable, *sys.argv[1:]])
assert pathlib.Path(sys.argv[1]).name == 'install-obsidian.py'
(pathlib.Path(os.environ['HOME'])/'only-obsidian.json').write_text(json.dumps(sys.argv[2:]))
''')
        cmd = ['bash', str(ROOT / 'install.sh'), '--only-obsidian', '--targets', 'agy,gemini',
               '--obsidian-vault', '/test/Vault with spaces']
        result = subprocess.run(cmd, env=self.env, cwd=self.root, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('Ponytail', result.stdout)
        self.assertNotIn('Choirboy', result.stdout)
        self.assertFalse((self.home / '.local/share/scrooge-stack/sources').exists())
        args = json.loads((self.home / 'only-obsidian.json').read_text())
        self.assertEqual(args[args.index('--targets') + 1], 'agy,gemini')
        conflict = subprocess.run(cmd + ['--skip-obsidian'], env=self.env, cwd=self.root, text=True, capture_output=True)
        self.assertNotEqual(conflict.returncode, 0)

    def test_only_obsidian_dry_run_never_invokes_helper(self):
        self.mock('python3', '#!/bin/sh\ntouch "$HOME/unexpected-python"\nexit 1\n')
        result = subprocess.run(['bash', str(ROOT / 'install.sh'), '--only-obsidian', '--targets', 'gemini', '--dry-run'],
                                env=self.env, cwd=self.root, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_install_and_reinstall_preserve_configuration(self):
        config = self.home / '.gemini/config/mcp_config.json'
        config.parent.mkdir(parents=True)
        config.write_text(json.dumps({'other': {'keep': 42}, 'mcpServers': {'other': {'command': 'other'}}}))
        prompt = self.home / '.gemini/GEMINI.md'
        prompt.write_text('My own instructions\n')
        existing_skill = self.home / '.gemini/config/skills/example/SKILL.md'
        existing_skill.parent.mkdir(parents=True)
        existing_skill.write_text('My existing skill\n')
        rc = self.home / '.zshrc'
        rc.write_text('export PATH="$HOME/bin:$PATH"\nplugins=(git)\nsource "$ZSH/oh-my-zsh.sh"\n')
        first = self.run_installer()
        self.assertEqual(first.returncode, 0, first.stderr)
        updated = json.loads(config.read_text())
        self.assertEqual(updated['mcpServers']['other']['command'], 'other')
        self.assertEqual(updated['other']['keep'], 42)
        self.assertTrue(list(config.parent.glob('mcp_config.json.bak.*')))
        self.assertIn('My own instructions', prompt.read_text())
        self.assertEqual(existing_skill.read_text(), 'My existing skill\n')
        self.assertIn('export PATH="$HOME/bin:$PATH"', rc.read_text())
        snapshots = [p.read_text() for p in (config, prompt, rc)]
        second = self.run_installer()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual([p.read_text() for p in (config, prompt, rc)], snapshots)
        self.assertIn('description: auto activate', (self.home / '.gemini/config/skills/graphify/SKILL.md').read_text())
        self.assertIn('At the start of work on any project', prompt.read_text())
        self.assertIn('graphify-out/graph.json', prompt.read_text())

    def test_failure_stops_before_choirboy(self):
        env = dict(self.env, TEST_FAIL_URL='agentic-awesome-skills')
        result = self.run_installer('--skip-zsh', env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('10/10 Choirboy', result.stdout)

    def test_modern_web_install_preserves_skill_and_failure_stops(self):
        result = self.run_installer('--skip-zsh')
        self.assertEqual(result.returncode, 0, result.stderr)
        skill = self.home / '.gemini/config/skills/modern-web-guidance/SKILL.md'
        self.assertEqual(skill.read_text(), 'Google web skill')
        skill.write_text('Owner version')
        result = self.run_installer('--skip-zsh')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(skill.read_text(), 'Owner version')
        self.mock('node', '#!/bin/sh\nprintf "v20.0.0\\n"\n')
        result = self.run_installer('--skip-zsh')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Modern Web Guidance installation failed', result.stderr)
        self.assertNotIn('10/10 Choirboy', result.stdout)

    def test_paulirish_skills_install_preserves_skill_and_failure_stops(self):
        result = self.run_installer('--skip-zsh')
        self.assertEqual(result.returncode, 0, result.stderr)
        grizz_skill = self.home / '.gemini/config/skills/grizzled-red-teaming/SKILL.md'
        grizz_persona = self.home / '.gemini/config/skills/grizzled-red-teaming/grizz.md'
        bouncer_persona = self.home / '.gemini/config/skills/accretion-bouncer/accretion_bouncer.md'
        self.assertEqual(grizz_skill.read_text(), 'Paul skill grizzled-red-teaming')
        self.assertEqual(grizz_persona.read_text(), 'Grizz persona')
        self.assertEqual(bouncer_persona.read_text(), 'Bouncer persona')
        prompt_text = (self.home / '.gemini/GEMINI.md').read_text()
        self.assertIn('grizzled-red-teaming', prompt_text)
        self.assertIn('accretion-bouncer', prompt_text)
        grizz_skill.write_text('Owner grizz')
        repeat = self.run_installer('--skip-zsh')
        self.assertEqual(repeat.returncode, 0, repeat.stderr)
        self.assertEqual(grizz_skill.read_text(), 'Owner grizz')
        env = dict(self.env, TEST_FAIL_URL='paulirish/skills')
        bad_home = self.root / 'paulirish-fail-home'
        bad_home.mkdir()
        env['HOME'] = str(bad_home)
        env['XDG_DATA_HOME'] = str(bad_home / '.local/share')
        failed = self.run_installer('--skip-zsh', env=env)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn('Paul Irish skills installation failed', failed.stderr)
        self.assertNotIn('10/10 Choirboy', failed.stdout)

    def test_github_style_installs_for_all_hosts_and_preserves_local_edits(self):
        self.mock('codex', "#!/usr/bin/env python3\nimport json,sys\nurl = 'https://api.keenable.ai/mcp-public' if sys.argv[3] == 'keenable' else 'https://mcp.deploychan.webcam/mcp'\nprint(json.dumps({'transport': {'url': url}}))\n")
        self.mock('gemini', '#!/bin/sh\nexit 0\n')
        settings = self.home / '.gemini/settings.json'
        settings.parent.mkdir(parents=True)
        settings.write_text(json.dumps({'mcpServers': {name: {'url': url} for name, url in [('deploychan', 'https://mcp.deploychan.webcam/mcp'), ('keenable', 'https://api.keenable.ai/mcp-public')]}}))
        codex_home = self.home / 'custom codex'
        env = dict(self.env, CODEX_HOME=str(codex_home))
        prompt = codex_home / 'AGENTS.md'
        prompt.parent.mkdir(parents=True)
        prompt.write_text('Owner instructions\n<!-- scrooge-stack:begin -->\nOld rules\n<!-- scrooge-stack:end -->\n')
        cmd = ['bash', str(ROOT / 'install.sh'), '--targets', 'codex,agy,gemini',
               '--skip-xerj', '--skip-zsh', '--skip-obsidian']
        dry = subprocess.run(cmd + ['--dry-run'], env=env, cwd=self.root, text=True, capture_output=True)
        self.assertEqual(dry.returncode, 0, dry.stderr)
        skills = [codex_home / 'skills/github-markdown-style/SKILL.md',
                  self.home / '.gemini/config/skills/github-markdown-style/SKILL.md',
                  self.home / '.gemini/skills/github-markdown-style/SKILL.md']
        self.assertTrue(all(not path.exists() for path in skills))
        first = subprocess.run(cmd, env=env, cwd=self.root, text=True, capture_output=True)
        self.assertEqual(first.returncode, 0, first.stderr)
        expected = (ROOT / 'skills/github-markdown-style/SKILL.md').read_bytes()
        for path in skills:
            self.assertEqual(path.read_bytes(), expected)
        for path in [prompt, self.home / '.gemini/GEMINI.md']:
            self.assertIn('github-markdown-style', path.read_text())
            self.assertIn('https://github.com/SkrudjReal/example-git-markdown', path.read_text())
        self.assertIn('Owner instructions', prompt.read_text())
        self.assertNotIn('Old rules', prompt.read_text())
        self.assertTrue(list(codex_home.glob('AGENTS.md.bak.*')))
        snapshots = [path.read_bytes() for path in [prompt, self.home / '.gemini/GEMINI.md']]
        for path in skills:
            path.write_text('Owner-customized skill\n')
        second = subprocess.run(cmd, env=env, cwd=self.root, text=True, capture_output=True)
        self.assertEqual(second.returncode, 0, second.stderr)
        for path in skills:
            self.assertEqual(path.read_text(), 'Owner-customized skill\n')
        self.assertEqual([path.read_bytes() for path in [prompt, self.home / '.gemini/GEMINI.md']], snapshots)

    def test_keenable_registration_skill_and_conflict(self):
        result = self.run_installer('--skip-zsh')
        self.assertEqual(result.returncode, 0, result.stderr)
        config = self.home / '.gemini/config/mcp_config.json'
        data = json.loads(config.read_text())
        self.assertEqual(data['mcpServers']['keenable'], {'serverUrl': 'https://api.keenable.ai/mcp-public'})
        skill = self.home / '.gemini/config/skills/keenable-cli/SKILL.md'
        self.assertEqual(skill.read_bytes(), (ROOT / 'skills/keenable-cli/SKILL.md').read_bytes())
        self.assertIn('search_web_pages', (self.home / '.gemini/GEMINI.md').read_text())
        skill.write_text('Owner skill')
        repeat = self.run_installer('--skip-zsh')
        self.assertEqual(repeat.returncode, 0, repeat.stderr)
        self.assertEqual(skill.read_text(), 'Owner skill')
        data['mcpServers']['keenable']['serverUrl'] = 'https://other.invalid'
        config.write_text(json.dumps(data))
        original = config.read_bytes()
        conflict = self.run_installer('--skip-zsh')
        self.assertNotEqual(conflict.returncode, 0)
        self.assertEqual(config.read_bytes(), original)

    def test_conflicting_mcp_is_preserved(self):
        config = self.home / '.gemini/config/mcp_config.json'
        config.parent.mkdir(parents=True)
        original = '{"mcpServers":{"deploychan":{"serverUrl":"https://other.invalid"}}}'
        config.write_text(original)
        result = self.run_installer('--skip-zsh')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(config.read_text(), original)
        self.assertNotIn('10/10 Choirboy', result.stdout)

    def test_xerj_checksum_mismatch_stops_install(self):
        self.mock('curl', '''#!/usr/bin/env python3
import pathlib,sys
p=pathlib.Path(sys.argv[sys.argv.index('-o')+1])
p.write_text('0'*64 if str(p).endswith('.sha256') else 'not a release')
''')
        result = self.run_installer('--skip-zsh', xerj=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('SHA-256 verification failed', result.stderr)
        self.assertFalse((self.home / '.local/bin/xerj').exists())
        self.assertNotIn('10/10 Choirboy', result.stdout)

    def test_invalid_mcp_json_stops_install(self):
        config = self.home / '.gemini/config/mcp_config.json'
        config.parent.mkdir(parents=True)
        config.write_text('{broken')
        result = self.run_installer('--skip-zsh')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(config.read_text(), '{broken')
        self.assertNotIn('10/10 Choirboy', result.stdout)

    def test_unavailable_download_stops_install(self):
        self.mock('curl', '#!/bin/sh\nexit 22\n')
        result = self.run_installer('--skip-zsh', xerj=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('10/10 Choirboy', result.stdout)

    def test_shellcheck_install_dry_run_and_reinstall(self):
        (self.bin / 'shellcheck').unlink()
        system_bin = self.root / 'system-bin'
        system_bin.mkdir()
        for path in Path('/usr/bin').iterdir():
            if path.name != 'shellcheck':
                (system_bin / path.name).symlink_to(path)
        self.mock('id', '#!/bin/sh\nprintf "1000\\n"\n')
        self.mock('sudo', '#!/bin/sh\nexec "$@"\n')
        self.mock('apt-get', '''#!/bin/sh
printf '%s\\n' "$*" >> "$HOME/apt-calls"
printf '#!/bin/sh\\nexit 0\\n' > "$SCROOGE_TEST_BIN/shellcheck"
chmod +x "$SCROOGE_TEST_BIN/shellcheck"
''')
        env = dict(self.env, PATH=str(self.bin) + os.pathsep + str(system_bin), SCROOGE_TEST_BIN=str(self.bin))
        dry = self.run_installer('--skip-zsh', '--dry-run', env=env)
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertIn('sudo apt-get install -y shellcheck', dry.stdout)
        self.assertFalse((self.home / 'apt-calls').exists())
        first = self.run_installer('--skip-zsh', env=env)
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.run_installer('--skip-zsh', env=env)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual((self.home / 'apt-calls').read_text().splitlines(), ['install -y shellcheck'])
        self.assertFalse((self.home / '.local/bin/xerj').exists())

    def test_missing_target_cli_stops_before_changes(self):
        (self.bin / 'agy').unlink()
        env = dict(self.env, PATH=str(self.bin) + ':/usr/bin:/bin')
        result = self.run_installer('--skip-zsh', env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Missing prerequisite: agy', result.stderr)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_xerj_wrappers_require_key_and_bind_loopback(self):
        binary = self.home / '.local/bin/xerj'
        binary.parent.mkdir(parents=True)
        binary.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$HOME/xerj-args"\n')
        binary.chmod(0o755)
        mcp = subprocess.run(['bash', str(ROOT / 'scripts/xerj-mcp.sh')], env=self.env, capture_output=True, text=True)
        self.assertNotEqual(mcp.returncode, 0)
        self.assertFalse((self.home / 'xerj-args').exists())
        key = self.home / '.local/share/scrooge-stack/xerj-data/admin.key'
        key.parent.mkdir(parents=True)
        key.write_text('test-key')
        self.mock('cat', '#!/bin/sh\nexit 1\n')
        mcp = subprocess.run(['bash', str(ROOT / 'scripts/xerj-mcp.sh')], env=self.env, capture_output=True, text=True)
        self.assertNotEqual(mcp.returncode, 0)
        self.assertFalse((self.home / 'xerj-args').exists())
        start = subprocess.run(['bash', str(ROOT / 'scripts/xerj-start.sh')], env=self.env, capture_output=True, text=True)
        self.assertEqual(start.returncode, 0, start.stderr)
        args = (self.home / 'xerj-args').read_text().splitlines()
        self.assertIn('/dev/null', args)
        self.assertIn('127.0.0.1', args)
        self.assertNotIn('--insecure', args)


if __name__ == '__main__':
    unittest.main()
