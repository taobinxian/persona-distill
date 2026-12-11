#!/bin/sh
set -eu
repo_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
exec python3 - "$repo_dir" "$@" <<'PYEOF'
import argparse, os, shutil, sys, zipfile
from pathlib import Path

repo = Path(sys.argv[1])
parser = argparse.ArgumentParser(description='Install persona-distill skill or export a clean ZIP package.')
parser.add_argument('--skill-dir', action='append', type=Path, help='Target skills directory (repeatable)')
parser.add_argument('--export-zip', type=Path, help='Export clean ZIP archive (e.g. for Doubao/Qianwen/WorkBuddy UI upload)')
parser.add_argument('--dry-run', action='store_true', help='Preview destinations without writing files')
args = parser.parse_args(sys.argv[2:])

skills_root = repo / 'skills'
skill_dirs = sorted(p for p in skills_root.iterdir() if p.is_dir() and (p / 'SKILL.md').exists())

if args.export_zip:
    zip_path = args.export_zip.expanduser().resolve()
    print(f'ZIP -> {zip_path}')
    if not args.dry_run:
        zip_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            for s in skill_dirs:
                for item in sorted(s.rglob('*')):
                    if not item.is_file():
                        continue
                    if item.name == '.DS_Store' or '__pycache__' in item.parts or item.suffix == '.pyc':
                        continue
                    arcname = Path(s.name) / item.relative_to(s)
                    zf.write(item, arcname.as_posix())
    raise SystemExit(0)

home = Path.home()
codex_home = Path(os.environ.get('CODEX_HOME') or home / '.codex')
roots = [
    # Cross-agent & international tools
    home / '.agents',
    codex_home,
    home / '.claude',
    home / '.cursor',
    home / '.gemini' / 'antigravity',
    home / '.gemini' / 'config',
    # Domestic AI agents & desktop workbenches
    home / '.dsh',
    home / '.workbuddy',
    home / '.workbuddy-ai',
    home / '.codebuddy',
    home / '.qoder',
    home / '.qoder-cn',
    home / '.qoderwork',
    home / '.qwen',
    home / '.trae',
    home / '.trae-cn',
    home / '.openclaw',
    home / '.qclaw',
]

available = [r / 'skills' for r in roots if r.is_dir()]

# Optional Doubao desktop agent workspace skills directory (only if parent workspace exists)
doubao_candidates = [
    home / 'Library' / 'Application Support' / 'Doubao' / 'User Data' / 'Default' / '.doubao' / 'agent_mode' / 'workspace',
]
local_appdata = os.environ.get('LOCALAPPDATA')
if local_appdata:
    doubao_candidates.append(Path(local_appdata) / 'Doubao' / 'User Data' / 'Default' / '.doubao' / 'agent_mode' / 'workspace')

for ws in doubao_candidates:
    if ws.is_dir():
        available.append(ws / '.user_skills')

destinations = args.skill_dir or available or [home / '.agents' / 'skills']

for s in skill_dirs:
    for dest in destinations:
        target = dest.expanduser().resolve() / s.name
        print(f'{s.name} -> {target}')
        if not args.dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(s, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.DS_Store'))
PYEOF
