import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('paulirish', ROOT / 'scripts/install-paulirish-skills.py')
paulirish = importlib.util.module_from_spec(spec)
spec.loader.exec_module(paulirish)


class PaulIrishSkillsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / 'source with spaces'
        self.skills_root = self.repo / 'skills'
        for name in paulirish.CORE_SKILLS:
            skill_dir = self.skills_root / name
            skill_dir.mkdir(parents=True)
            (skill_dir / 'SKILL.md').write_text(f'Skill {name}\n')
            for extra in paulirish.REQUIRED_FILES.get(name, ()):
                if extra != 'SKILL.md':
                    (skill_dir / extra).write_text(f'Persona {extra}\n')
        extra_skill = self.skills_root / 'hot-reload-chrome-ext'
        (extra_skill / '.claude').mkdir(parents=True)
        (extra_skill / 'SKILL.md').write_text('Extra skill\n')
        (extra_skill / '.claude/settings.local.json').write_text('{}\n')
        self.dest_root = self.root / 'home/skills'

    def test_copy_preserves_local_edits_and_skips_claude_dir(self):
        src = self.skills_root / 'hot-reload-chrome-ext'
        dst = self.dest_root / 'hot-reload-chrome-ext'
        paulirish.install_skill(src, dst)
        self.assertEqual((dst / 'SKILL.md').read_text(), 'Extra skill\n')
        self.assertFalse((dst / '.claude').exists())
        (dst / 'SKILL.md').write_text('Owner version\n')
        paulirish.install_skill(src, dst)
        self.assertEqual((dst / 'SKILL.md').read_text(), 'Owner version\n')

    def test_copy_failure_does_not_leave_partial_skill(self):
        src = self.skills_root / 'grizzled-red-teaming'
        dst = self.dest_root / 'grizzled-red-teaming'
        with patch.object(paulirish.shutil, 'copytree', side_effect=OSError('copy failed')):
            with self.assertRaisesRegex(OSError, 'copy failed'):
                paulirish.install_skill(src, dst)
        self.assertFalse(dst.exists())
        self.assertEqual(list(dst.parent.iterdir()), [])

    def test_dangling_destination_is_preserved(self):
        dst = self.dest_root / 'lexicon'
        dst.parent.mkdir(parents=True)
        dst.symlink_to(self.root / 'missing', target_is_directory=True)
        paulirish.install_skill(self.skills_root / 'lexicon', dst)
        self.assertTrue(dst.is_symlink())

    def test_checkout_and_resolve_validation(self):
        with self.assertRaisesRegex(ValueError, 'existing path'):
            paulirish.checkout(self.repo)
        (self.repo / '.git').mkdir()
        with patch.object(
            paulirish.subprocess,
            'run',
            return_value=subprocess.CompletedProcess([], 0, stdout='https://example.com/other.git\n'),
        ):
            with self.assertRaisesRegex(ValueError, 'Unexpected Git origin'):
                paulirish.checkout(self.repo)
        with patch.object(
            paulirish.subprocess,
            'run',
            return_value=subprocess.CompletedProcess([], 0, stdout=paulirish.UPSTREAM),
        ):
            self.assertEqual(paulirish.checkout(self.repo), self.skills_root)
        self.assertEqual(paulirish.resolve_skills(self.skills_root), list(paulirish.CORE_SKILLS))
        all_skills = paulirish.resolve_skills(self.skills_root, install_all=True)
        self.assertIn('hot-reload-chrome-ext', all_skills)
        self.assertEqual(len(all_skills), len(paulirish.CORE_SKILLS) + 1)
        (self.skills_root / 'grizzled-red-teaming/grizz.md').unlink()
        with self.assertRaisesRegex(ValueError, 'Incomplete or missing skill'):
            paulirish.resolve_skills(self.skills_root)

    def test_all_host_paths_and_custom_codex_home(self):
        with patch.dict(os.environ, CODEX_HOME=str(self.root / 'custom codex')):
            self.assertEqual(
                paulirish.destinations(self.root, ['codex', 'agy', 'gemini']),
                [
                    self.root / 'custom codex/skills',
                    self.root / '.gemini/config/skills',
                    self.root / '.gemini/skills',
                ],
            )

    def test_dry_run_has_no_side_effects_or_subprocesses(self):
        with patch.object(paulirish.subprocess, 'run', side_effect=AssertionError('must not run')):
            paulirish.main(['--targets', 'codex,agy,gemini', '--data-dir', str(self.root / 'runtime'), '--dry-run'])
        self.assertFalse((self.root / 'runtime').exists())

    def test_invalid_arguments_rejected(self):
        with self.assertRaises(SystemExit):
            paulirish.main(['--targets', 'codex,'])
        with self.assertRaises(SystemExit):
            paulirish.main(['--targets', 'agy', '--all', '--skills', 'lexicon'])
        with self.assertRaises(SystemExit):
            paulirish.main(['--targets', 'agy', '--skills', '../escape'])


if __name__ == '__main__':
    unittest.main()
