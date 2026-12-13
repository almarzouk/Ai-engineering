"""Check static records, routes, prerequisites and runnable local examples."""
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import venv
from tempfile import TemporaryDirectory
from urllib.parse import urlparse

from build import PAGES, ROOT


def unique(items):
    ids = {item['id'] for item in items}
    assert len(ids) == len(items), 'Duplicate IDs in records'
    return ids


def route(url):
    path = (ROOT / urlparse(url).path).resolve()
    assert ROOT in path.parents and path.is_file(), f'Missing route: {url}'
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


def check():
    data = json.loads(route('data/curriculum.json').read_text())
    stages, lessons, projects = (data[key] for key in ('stages', 'lessons', 'projects'))
    stage_ids, lesson_ids, _ = map(unique, (stages, lessons, projects))
    unique([exercise for lesson in lessons for exercise in lesson['exercises']])
    verify_graph({stage['id']: [stage['prerequisite']] if stage['prerequisite'] else [] for stage in stages})
    verify_graph({lesson['id']: lesson['prerequisites'] for lesson in lessons})
    pages = {route(f'{name}.html') for name in PAGES}
    for item in stages + lessons + projects:
        path = route(item['url'])
        assert path not in pages, f'Duplicate page: {path}'
        pages.add(path)
    assert pages == set(ROOT.glob('*.html')) | set(ROOT.glob('curriculum/**/*.html')) | set(ROOT.glob('projects/**/*.html'))
    for project in projects:
        for milestone in project['milestones']:
            assert milestone['lesson'] in lesson_ids and milestone['task'].strip()
            for item in milestone.get('files', []):
                assert item['label'].strip()
                route(item['url'])
        for key in ('starter', 'implementation', 'tests', 'sample'):
            if key in project:
                route(project[key])
    skipped = []
    for lesson in lessons:
        assert lesson['stage'] in stage_ids
        for key in ('title', 'concept', 'practice', 'objective', 'use', 'question', 'answer', 'solution'):
            assert lesson[key].strip(), f'Empty {key}: {lesson["id"]}'
        assert len(lesson['exercises']) == 3
        if 'quiz' in lesson:
            assert len(lesson['quiz']) == 3
            assert len(lesson['solutions']) == len(lesson['exercises'])
            assert all(solution.strip() for solution in lesson['solutions'])
            for question in lesson['quiz']:
                assert question['label'].strip() and question['explanation'].strip()
                assert len(set([question['good'], *question['wrong']])) == 3
        assert urlparse(lesson['reference']).scheme == 'https'
        example = route(lesson['example'])
        assert example.read_text() == lesson['code']
        ast.parse(lesson['code'], filename=str(example))
        for file in lesson.get('companion_files', []):
            path = route(file['path'])
            ast.parse(path.read_text(), filename=str(path))
        interpreter = sys.executable
        if 'requirements' in lesson:
            route(lesson['requirements'])
            interpreter = os.environ.get('ACADEMY_EXAMPLE_PYTHON')
            if not interpreter:
                skipped.append(lesson['id'])
                continue
        if lesson.get('required_env') and not os.environ.get(lesson['required_env']):
            skipped.append(lesson['id'])
            continue
        if lesson['id'] == 'venv':
            with TemporaryDirectory() as temp:
                venv.EnvBuilder().create(temp)
                output = subprocess.check_output([Path(temp) / 'bin/python', example], text=True)
        else:
            args = ['125', '375'] if lesson['id'] == 'python' else []
            output = subprocess.check_output([interpreter, example, *args], text=True)
        assert output.strip() == lesson['output'], f'Unexpected output: {example}'
    print(f'{len(pages)} routes, {len(stages)} stages, {len(lessons) - len(skipped)} executed examples, {len(projects)} project pages passed')

    if skipped:
        print('Setup required for these example runs:', ', '.join(skipped))


if __name__ == '__main__':
    check()
