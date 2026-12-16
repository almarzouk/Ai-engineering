"""Check the roadmap: records, prerequisites, lab files, runnable examples, project tests and the built index.html.

    python3 scripts/validate.py                      full check of the published roadmap
    python3 scripts/validate.py --draft              the same, while listed lessons are still unwritten
    python3 scripts/validate.py --lesson FILE...     check lesson files on their own, before publishing them

Environment:
    ACADEMY_EXAMPLE_PYTHON  interpreter with the examples' third-party packages installed
    ACADEMY_LARAVEL_APP     path of a Laravel application used to run the Laravel lessons
    ACADEMY_PGVECTOR_DSN    PostgreSQL database with the vector extension, for the PostgreSQL examples
    ACADEMY_LIVE=1          also run the live commands of lessons whose provider variables are set
"""
import ast
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import venv
from tempfile import TemporaryDirectory
from urllib.parse import urlparse

import content
from build import OUTPUT, ROOT, bundle, referenced_files

TEXT_KEYS = ('title', 'concept', 'practice', 'objective', 'use', 'question', 'answer')


def unique(items):
    ids = [item['id'] for item in items]
    assert len(set(ids)) == len(ids), 'Duplicate IDs in records'
    return set(ids)


def route(url):
    path = (ROOT / urlparse(url).path).resolve()
    assert ROOT in path.parents and path.is_file(), f'Missing file: {url}'
    return path


def verify_graph(nodes):
    done = set()
    visiting = set()

    def visit(identifier):
        assert identifier in nodes, f'Unknown prerequisite: {identifier}'
        assert identifier not in visiting, f'Circular prerequisite: {identifier}'
        if identifier in done:
            return
        visiting.add(identifier)
        for previous in nodes[identifier]:
            visit(previous)
        visiting.remove(identifier)
        done.add(identifier)

    for node in nodes:
        visit(node)


def arguments(lesson):
    """Arguments after the example file in the lesson command, e.g. "python3 example.py 125 375"."""
    prefix = content.LANGUAGES[lesson['language']][1] + ' '
    return shlex.split(lesson['command'][len(prefix):]) if lesson['command'].startswith(prefix) else []


def compare(lesson, output):
    expected, actual = lesson['output'].strip(), output.strip()
    matches = expected in actual if lesson.get('match') == 'contains' else expected == actual
    assert matches, f'Unexpected output from {lesson["id"]}:\n--- expected\n{expected}\n--- actual\n{actual}'


def execute(command, merge=False, **options):
    """Run a command that must succeed and return its output. merge adds the error stream to that output."""
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE, timeout=180,
                            stderr=subprocess.STDOUT if merge else subprocess.PIPE, **options)
    problem = (result.stdout if merge else result.stderr).strip()[-2000:]
    assert result.returncode == 0, f'{" ".join(map(str, command))} exited with {result.returncode}:\n{problem}'
    return result.stdout


def run_lesson(lesson, folder):
    """Run the lesson example found in folder. Returns the reason it was skipped, or None when it ran."""
    example = Path(folder) / lesson['filename']
    files = [example] + [Path(folder) / file['label'] for file in lesson.get('companion_files', [])]
    php = shutil.which('php')
    for path in files:
        if path.suffix == '.py':
            ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
        elif path.suffix == '.php' and php:
            execute([php, '-l', str(path)])
    if lesson.get('runner') == 'laravel':
        app = os.environ.get('ACADEMY_LARAVEL_APP')
        if not app:
            return 'ACADEMY_LARAVEL_APP'
        for path in files:
            target = Path(app) / path.relative_to(folder)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
        # New Laravel apps ship laravel/pao, which replaces the test summary with JSON when it detects a coding
        # agent. PAO_DISABLE keeps the summary a learner sees in a terminal.
        env = {**os.environ, 'PAO_DISABLE': '1'}
        compare(lesson, execute(shlex.split(lesson['command']), cwd=app, env=env))
        live = lesson.get('live')
        if live and os.environ.get('ACADEMY_LIVE') == '1' and all(os.environ.get(name) for name in live['env']):
            execute(shlex.split(live['command']), cwd=app, env=env)
        return None
    if lesson['language'] == 'php':
        if not php:
            return 'php'
        interpreter = php
    else:
        interpreter = sys.executable
        if 'requirements' in lesson:
            interpreter = os.environ.get('ACADEMY_EXAMPLE_PYTHON')
            if not interpreter:
                return 'ACADEMY_EXAMPLE_PYTHON'
    if lesson.get('required_env') and not os.environ.get(lesson['required_env']):
        return lesson['required_env']
    if lesson['id'] == 'venv':
        with TemporaryDirectory() as temp:
            venv.EnvBuilder().create(temp)
            output = execute([Path(temp) / 'bin/python', example])
    else:
        output = execute([interpreter, example, *arguments(lesson)], cwd=ROOT)
    compare(lesson, output)
    live = lesson.get('live')
    if live and os.environ.get('ACADEMY_LIVE') == '1' and all(os.environ.get(name) for name in live['env']):
        prefix = content.LANGUAGES[lesson['language']][1] + ' '
        assert live['command'].startswith(prefix), f'Live command must start with "{prefix}"'
        execute([interpreter, example, *shlex.split(live['command'][len(prefix):])], cwd=ROOT)
    return None


def run_project(project):
    """Run the project's tests from the repository root. Returns the reason they were skipped, or None when they ran."""
    words = shlex.split(project['test_command'])
    if project['stack'] == 'laravel':
        # The files under projects/<id>/laravel/ mirror the application tree. They build on the Laravel lessons,
        # which the lesson checks have already copied into the same application.
        app = os.environ.get('ACADEMY_LARAVEL_APP')
        if not app or not shutil.which('php'):
            return 'ACADEMY_LARAVEL_APP' if not app else 'php'
        source = ROOT / 'projects' / project['id'] / 'laravel'
        for path in source.rglob('*'):
            if path.is_file():
                target = Path(app) / path.relative_to(source)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
        execute(words, cwd=app, env={**os.environ, 'PAO_DISABLE': '1'})
        return None
    if words[0] == 'php':
        words[0] = shutil.which('php')
        if not words[0]:
            return 'php'
    elif words[0] == 'python3':
        # The interpreter that has the lesson libraries also runs the project tests, so fewer of them skip themselves.
        words[0] = os.environ.get('ACADEMY_EXAMPLE_PYTHON') or sys.executable
        if words[0] == sys.executable and (route(project['tests']).parent / 'requirements.txt').is_file():
            return 'ACADEMY_EXAMPLE_PYTHON'
    report = execute(words, merge=True, cwd=ROOT)
    ran, skipped = re.search(r'^Ran (\d+) tests?', report, re.M), re.search(r'skipped=(\d+)', report)
    if ran and skipped and ran.group(1) == skipped.group(1):
        return 'a service its tests look for, every test skipped itself'
    return None


def check_record(lesson):
    for key in TEXT_KEYS:
        assert lesson[key].strip(), f'Empty {key}: {lesson["id"]}'
    assert len(lesson['exercises']) == 3
    assert urlparse(lesson['reference']).scheme == 'https'
    for question in lesson.get('quiz', []):
        assert question['label'].strip() and question['explanation'].strip()


def check_files(paths):
    """Check lesson files on their own. Nothing in the repository is written."""
    failed = 0
    for name in paths:
        try:
            lesson = content.parse_lesson(name)
            check_record(lesson)
            with TemporaryDirectory() as temp:
                for relative, text in lesson['_files'].items():
                    target = Path(temp) / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(text, encoding='utf-8')
                skipped = run_lesson(lesson, temp)
            print(f'OK   {lesson["id"]}' + (f'  (example not run: needs {skipped})' if skipped else ''))
        except (AssertionError, content.ContentError, SyntaxError, subprocess.TimeoutExpired) as error:
            failed += 1
            print(f'FAIL {name}\n     {error}')
    return failed


def check(strict=True):
    data = content.load(strict=strict)
    missing = data.pop('missing')
    files = {lesson['id']: lesson.pop('_files') for lesson in data['lessons']}
    published = json.loads(route('data/curriculum.json').read_text(encoding='utf-8'))
    assert published == data, 'data/curriculum.json is out of date. Run python3 scripts/author.py'
    levels, stages, lessons, projects = (data[key] for key in ('levels', 'stages', 'lessons', 'projects'))
    stage_ids, lesson_ids, _ = map(unique, (stages, lessons, projects))
    unique([exercise for lesson in lessons for exercise in lesson['exercises']])
    assert {stage for level in levels for stage in level['stages']} == stage_ids
    verify_graph({stage['id']: stage['requires'] for stage in stages})
    verify_graph({lesson['id']: lesson['prerequisites'] for lesson in lessons})
    for path in referenced_files(data):
        route(path)
    assert OUTPUT.is_file() and OUTPUT.read_text(encoding='utf-8') == bundle(), \
        'index.html is out of date. Run python3 scripts/build.py'
    for project in projects:
        for milestone in project['milestones']:
            assert milestone['lesson'] in lesson_ids and milestone['task'].strip(), f'Project milestone: {project["id"]}'
            for item in milestone.get('files', []):
                assert item['label'].strip()
                route(item['url'])
        for key in ('starter', 'implementation', 'tests', 'sample'):
            if key in project:
                route(project[key])
    skipped = {}
    for lesson in lessons:
        assert lesson['stage'] in stage_ids
        check_record(lesson)
        folder = ROOT / 'examples' / lesson['id']
        for relative, text in files[lesson['id']].items():
            assert (folder / relative).read_text(encoding='utf-8') == text, \
                f'examples/{lesson["id"]}/{relative} is out of date. Run python3 scripts/author.py'
        reason = run_lesson(lesson, folder)
        if reason:
            skipped.setdefault(reason, []).append(lesson['id'])
    ran = len(lessons) - sum(map(len, skipped.values()))
    untested = {}
    for project in projects:
        reason = run_project(project) if 'test_command' in project else 'a test command'
        if reason:
            untested.setdefault(reason, []).append(project['id'])
    tested = len(projects) - sum(map(len, untested.values()))
    print(f'index.html is current: {len(levels)} levels, {len(stages)} stages, {len(lessons)} lessons, {len(projects)} projects, '
          f'{len(referenced_files(data))} embedded files, {ran} executed examples passed, {tested} project test suites passed')
    for reason, ids in skipped.items():
        print(f'Not run, needs {reason} ({len(ids)}):', ', '.join(ids))
    for reason, ids in untested.items():
        print(f'Project tests not run, needs {reason} ({len(ids)}):', ', '.join(ids))
    if missing:
        print(f'Draft: {len(missing)} listed lessons are not written yet')


if __name__ == '__main__':
    arguments_ = sys.argv[1:]
    if '--lesson' in arguments_:
        names = [name for name in arguments_ if not name.startswith('--')]
        sys.exit(1 if check_files(names) else 0)
    try:
        check(strict='--draft' not in arguments_)
    except (AssertionError, content.ContentError) as error:
        sys.exit(f'Validation failed: {error}')
