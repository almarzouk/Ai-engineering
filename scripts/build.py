"""Assemble the single-file academy: template, styles, script, curriculum and lab files become index.html."""
import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'src'
OUTPUT = ROOT / 'index.html'
# Fields the page never reads; dropping them keeps the published file smaller.
UNUSED = {'levels': (), 'stages': (), 'lessons': ('example',), 'projects': ()}


def referenced_files(data):
    """Paths of every downloadable file that lessons and projects point to."""
    paths = []
    for lesson in data['lessons']:
        if 'requirements' in lesson:
            paths.append(lesson['requirements'])
        paths += [file['path'] for file in lesson.get('companion_files', [])]
    for project in data['projects']:
        paths += [project[key] for key in ('sample', 'starter', 'implementation', 'tests') if key in project]
        for milestone in project['milestones']:
            paths += [file['url'] for file in milestone.get('files', [])]
    return sorted(set(paths))


def embed(path):
    content = (ROOT / path).read_bytes()
    try:
        return {'text': content.decode('utf-8')}
    except UnicodeDecodeError:
        return {'base64': base64.b64encode(content).decode('ascii')}


def bundle():
    data = json.loads((ROOT / 'data/curriculum.json').read_text(encoding='utf-8'))
    page_data = {
        key: [{name: value for name, value in item.items() if name not in UNUSED[key]} for item in data[key]]
        for key in UNUSED
    }
    for lesson in page_data['lessons']:
        if 'solutions' in lesson:
            lesson.pop('solution', None)  # the single legacy hint is shown only when exercises have no solutions
    page_data['files'] = {path: embed(path) for path in referenced_files(data)}
    # "<" is escaped so no lesson text can close the JSON script element early.
    payload = (json.dumps(page_data, ensure_ascii=False, separators=(',', ':'))
               .replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029'))
    script = (SRC / 'app.js').read_text(encoding='utf-8')
    styles = (SRC / 'app.css').read_text(encoding='utf-8')
    assert '</script' not in script.lower(), 'app.js must not contain a closing script tag'
    assert '</style' not in styles.lower(), 'app.css must not contain a closing style tag'
    html = (SRC / 'template.html').read_text(encoding='utf-8')
    for name, value in (
        ('STAGES', str(len(data['stages']))), ('LESSONS', str(len(data['lessons']))),
        ('PROJECTS', str(len(data['projects']))), ('CSS', styles.strip()), ('JS', script.strip()),
        ('DATA', payload),
    ):
        html = html.replace('{{' + name + '}}', value)
    return html


def build():
    OUTPUT.write_text(bundle(), encoding='utf-8')
    return OUTPUT


if __name__ == '__main__':
    target = build()
    print(f'{target.relative_to(ROOT)} · {target.stat().st_size / 1024:.0f} KiB')
