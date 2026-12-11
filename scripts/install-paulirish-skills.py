#!/usr/bin/env python3
"""Install Paul Irish's curated engineering agent skills on Linux/WSL or native Windows."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

UPSTREAM = 'https://github.com/paulirish/skills.git'
REPO_DIR = 'paulirish-skills'
CORE_SKILLS = (
    'grizzled-red-teaming',
    'accretion-bouncer',
    'codebase-reckoning',
    'rethink',
    'lexicon',
    'authoring-agentic-skills',
)
REQUIRED_FILES = {
    'grizzled-red-teaming': ('SKILL.md', 'grizz.md'),
    'accretion-bouncer': ('SKILL.md', 'accretion_bouncer.md'),
}
IGNORE_PATTERNS = shutil.ignore_patterns('.claude', '__pycache__', '*.pyc')


def destinations(home, targets):
    roots = {
        'codex': Path(os.environ.get('CODEX_HOME') or home / '.codex'),
        'agy': home / '.gemini/config',
        'gemini': home / '.gemini',
    }
    return [roots[target].expanduser() / 'skills' for target in targets]


def checkout(repo):
    if (repo / '.git').exists():
        origin = subprocess.run(
            ['git', '-C', str(repo), 'remote', 'get-url', 'origin'],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        if origin.removesuffix('.git') != UPSTREAM.removesuffix('.git'):
            raise ValueError(f'Unexpected Git origin; preserving {repo}')
    else:
        if os.path.lexists(repo):
            raise ValueError(f'Refusing to replace existing path: {repo}')
        repo.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['git', 'clone', '--depth', '1', UPSTREAM, str(repo)], check=True)
    skills_root = repo / 'skills'
    if not skills_root.is_dir():
        raise ValueError(f'Incomplete paulirish/skills checkout: {repo}')
    return skills_root


def resolve_skills(skills_root, selected=None, install_all=False):
    if install_all:
        names = sorted(
            entry.name
            for entry in skills_root.iterdir()
            if entry.is_dir() and (entry / 'SKILL.md').is_file()
        )
        if not names:
            raise ValueError(f'No skills found in {skills_root}')
        return names

    names = list(selected if selected is not None else CORE_SKILLS)
    for name in names:
        if not name or '/' in name or '\\' in name or name in ('.', '..'):
            raise ValueError(f'Invalid skill name: {name}')
        skill_dir = skills_root / name
        required = REQUIRED_FILES.get(name, ('SKILL.md',))
        if not skill_dir.is_dir() or any(not (skill_dir / rel).is_file() for rel in required):
            raise ValueError(f'Incomplete or missing skill in checkout: {name}')
    return names


def install_skill(source, destination):
    if os.path.lexists(destination):
        print(f'[paulirish-skills] Preserved existing skill: {destination}')
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Stage the complete skill so an interrupted copy cannot become a skipped partial install.
    with tempfile.TemporaryDirectory(prefix='.paulirish-', dir=destination.parent) as temp:
        staged = Path(temp) / destination.name
        shutil.copytree(source, staged, ignore=IGNORE_PATTERNS)
        staged.rename(destination)
    print(f'[paulirish-skills] Installed: {destination}')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--targets', default='codex,agy,gemini')
    parser.add_argument('--data-dir', type=Path)
    parser.add_argument('--skills', help='Comma-separated subset of skills to install (defaults to curated core 6)')
    parser.add_argument('--all', action='store_true', dest='install_all', help='Install all skills from upstream repo')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args(argv)

    targets = args.targets.split(',')
    if any(target not in ('codex', 'agy', 'gemini') for target in targets):
        parser.error('Invalid targets; use codex,agy,gemini')
    if args.install_all and args.skills:
        parser.error('Use either --all or --skills, not both')

    selected = None
    if args.skills:
        selected = [item.strip() for item in args.skills.split(',')]
        if any(not item or '/' in item or '\\' in item or item in ('.', '..') for item in selected):
            parser.error('Invalid --skills list')

    home = Path.home()
    if args.data_dir is None:
        base = Path(os.environ['LOCALAPPDATA']) if os.name == 'nt' else Path(os.environ.get('XDG_DATA_HOME') or home / '.local/share')
        args.data_dir = base / 'scrooge-stack'
    repo = args.data_dir.expanduser() / 'sources' / REPO_DIR
    dest_roots = destinations(home, targets)

    if args.dry_run:
        label = 'all upstream skills' if args.install_all else ', '.join(selected or CORE_SKILLS)
        print(f'[dry-run] Would clone or reuse {UPSTREAM} at {repo}')
        for root in dest_roots:
            print(f'[dry-run] Would install Paul Irish skills ({label}) into {root} (preserve existing skills)')
        return

    if not shutil.which('git'):
        raise ValueError('Paul Irish skills installer requires git')

    skills_root = checkout(repo)
    skill_names = resolve_skills(skills_root, selected=selected, install_all=args.install_all)
    for root in dest_roots:
        for name in skill_names:
            install_skill(skills_root / name, root / name)
    print(f'[paulirish-skills] Ready ({len(skill_names)} skills). Restart selected agents to pick up new skills.')


if __name__ == '__main__':
    main()
