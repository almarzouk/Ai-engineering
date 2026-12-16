"""Publish the authored roadmap: example files, data/curriculum.json and index.html.

Run after editing anything under content/. Pass --draft while lessons listed in roadmap.json are still unwritten.
"""
import json
import shutil
import sys

import content
from build import ROOT, build

IGNORED = {'__pycache__', '.pytest_cache'}


def write_examples(lessons, prune):
    """examples/<lesson>/ is generated: it holds exactly the files declared in the lesson."""
    for lesson in lessons:
        folder = ROOT / 'examples' / lesson['id']
        files = lesson.pop('_files')
        for name, text in files.items():
            target = folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.is_file() or target.read_text(encoding='utf-8') != text:
                target.write_text(text, encoding='utf-8')
        for path in sorted(folder.rglob('*'), reverse=True):
            relative = path.relative_to(folder)
            if IGNORED & set(relative.parts):
                continue
            if path.is_file() and relative.as_posix() not in files:
                path.unlink()
            elif path.is_dir() and not any(path.iterdir()):
                path.rmdir()
    if prune:
        known = {lesson['id'] for lesson in lessons}
        for folder in (ROOT / 'examples').iterdir():
            if folder.is_dir() and folder.name not in known:
                shutil.rmtree(folder)


def publish(strict=True):
    data = content.load(strict=strict)
    missing = data.pop('missing')
    write_examples(data['lessons'], prune=strict)
    (ROOT / 'data').mkdir(exist_ok=True)
    (ROOT / 'data/curriculum.json').write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    target = build()
    print(f'{len(data["stages"])} stages, {len(data["lessons"])} lessons, {len(data["projects"])} projects -> '
          f'{target.relative_to(ROOT)} ({target.stat().st_size / 1024:.0f} KiB)')
    if missing:
        print(f'{len(missing)} lessons are listed in roadmap.json but not written yet:', ', '.join(missing))


if __name__ == '__main__':
    try:
        publish(strict='--draft' not in sys.argv)
    except content.ContentError as error:
        sys.exit(f'Content error: {error}')
