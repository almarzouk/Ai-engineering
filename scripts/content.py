"""Load the authored roadmap from content/: levels, stages, lessons and projects.

A lesson is one text file, content/lessons/<stage>/<slug>.txt, made of sections that start with a line
"=== name". content/AUTHORING.md documents the format.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / 'content'
SECTION = re.compile(r'^=== ([a-z_]+)(?: (\S.*?))?\s*$')
# language -> (example file name, default command, interpreter binary)
LANGUAGES = {
    'python': ('example.py', 'python3 example.py', 'python3'),
    'php': ('example.php', 'php example.php', 'php'),
}
META_KEYS = {
    'id', 'title', 'objective', 'reference', 'language', 'filename', 'command', 'match', 'runner',
    'live_command', 'live_env', 'required_env', 'minutes',
}
TEXT_SECTIONS = ('concept', 'use', 'practice', 'mistake', 'comparison', 'bridge', 'hint')
LIST_SECTIONS = ('walkthrough', 'takeaways')
REQUIRED = ('concept', 'use', 'practice', 'code', 'output', 'interview')
STRICT = ('mistake', 'comparison', 'walkthrough', 'takeaways', 'terms')


class ContentError(ValueError):
    """An authoring mistake, reported with the file that contains it."""


def split_sections(text):
    """Return [(name, argument, body)] for every "=== name [argument]" section, in file order."""
    sections = []
    for line in text.splitlines():
        match = SECTION.match(line)
        if match:
            sections.append([match.group(1), match.group(2) or '', []])
        elif sections:
            sections[-1][2].append(line)
        elif line.strip():
            raise ContentError('Text before the first "=== section" line')
    return [(name, argument, '\n'.join(body)) for name, argument, body in sections]


def paragraphs(body):
    """Join hard-wrapped lines; a blank line separates paragraphs."""
    return '\n\n'.join(' '.join(block.split()) for block in re.split(r'\n\s*\n', body.strip()) if block.strip())


def bullets(body):
    items = []
    for line in body.strip().splitlines():
        if line.startswith('- '):
            items.append(line[2:].strip())
        elif line.strip() and items:
            items[-1] += ' ' + line.strip()
        elif line.strip():
            raise ContentError('List items start with "- "')
    return items


def raw(body):
    """Source text exactly as written, without surrounding blank lines and with one final newline."""
    lines = body.split('\n')
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return '\n'.join(lines) + '\n'


def split_pair(body, marker):
    head, found, tail = body.partition('\n--- ' + marker)
    if not found:
        raise ContentError(f'Missing "--- {marker}" line')
    return paragraphs(head), paragraphs(tail)


def parse_quiz(body):
    fields = {'q': [], 'correct': [], 'wrong': [], 'why': []}
    current = None
    for line in body.strip().splitlines():
        key, colon, value = line.partition(':')
        if colon and key in fields:
            current = fields[key]
            current.append(value.strip())
        elif line.strip() and current:
            current[-1] += ' ' + line.strip()
        elif line.strip():
            raise ContentError('Quiz lines start with q:, correct:, wrong: or why:')
    if [len(fields[key]) for key in ('q', 'correct', 'wrong', 'why')] != [1, 1, 2, 1]:
        raise ContentError('A quiz needs one q:, one correct:, two wrong: and one why:')
    return {'label': fields['q'][0], 'good': fields['correct'][0], 'wrong': fields['wrong'], 'explanation': fields['why'][0]}


def parse_lesson(path, strict=False):
    """Parse one lesson file into the record published in data/curriculum.json."""
    path = Path(path)
    try:
        return _parse_lesson(path, strict)
    except ContentError as error:
        raise ContentError(f'{path}: {error}') from None


def _parse_lesson(path, strict):
    meta, single, lists = {}, {}, {}
    exercises, solutions, quiz, terms, files = [], [], [], [], {}
    for name, argument, body in split_sections(path.read_text(encoding='utf-8')):
        if name == 'meta':
            for line in body.strip().splitlines():
                key, colon, value = line.partition(':')
                if not colon or key.strip() not in META_KEYS:
                    raise ContentError(f'Unknown meta line: {line}')
                meta[key.strip()] = value.strip()
        elif name in TEXT_SECTIONS:
            single[name] = paragraphs(body)
        elif name in LIST_SECTIONS:
            lists[name] = bullets(body)
        elif name == 'code':
            single['code'] = raw(body)
        elif name == 'output':
            single['output'] = body.strip('\n')
        elif name == 'exercise':
            prompt, _, solution = body.partition('\n--- solution')
            exercises.append(paragraphs(prompt))
            solutions.append(paragraphs(solution))
        elif name == 'quiz':
            quiz.append(parse_quiz(body))
        elif name == 'interview':
            single['question'], single['answer'] = split_pair(body, 'answer')
        elif name == 'terms':
            for line in body.strip().splitlines():
                term, bar, definition = line.partition('|')
                if not bar or not term.strip() or not definition.strip():
                    raise ContentError(f'Term lines look like "Term | definition": {line}')
                terms.append({'term': term.strip(), 'definition': definition.strip()})
        elif name == 'file':
            target = Path(argument)
            if not argument or target.is_absolute() or '..' in target.parts or argument in files:
                raise ContentError(f'Invalid or repeated file path: {argument!r}')
            files[argument] = raw(body)
        else:
            raise ContentError(f'Unknown section: {name}')

    slug = meta.get('id')
    if slug != path.stem:
        raise ContentError(f'meta id {slug!r} must equal the file name')
    for key in ('title', 'objective', 'reference'):
        if not meta.get(key):
            raise ContentError(f'Missing meta {key}')
    if not meta['reference'].startswith('https://'):
        raise ContentError('reference must be an https URL')
    language = meta.get('language', 'python')
    if language not in LANGUAGES:
        raise ContentError(f'Unknown language: {language}')
    for key in REQUIRED:
        if not (single.get(key) if key != 'interview' else single.get('question')):
            raise ContentError(f'Missing section: {key}')
    if len(exercises) != 3:
        raise ContentError(f'Expected 3 exercises, found {len(exercises)}')
    if quiz and len(quiz) != 3:
        raise ContentError(f'Expected 3 quiz questions, found {len(quiz)}')
    for question in quiz:
        if len({question['good'], *question['wrong']}) != 3:
            raise ContentError(f'Quiz answers must differ: {question["label"]}')
    if meta.get('match', 'exact') not in ('exact', 'contains'):
        raise ContentError('match must be exact or contains')
    if not all(exercises):
        raise ContentError('An exercise has no prompt')
    if any(solutions) and not all(solutions):
        raise ContentError('Either every exercise has a "--- solution" or none has')
    if strict:
        missing = [key for key in STRICT if not (single.get(key) or lists.get(key) or (key == 'terms' and terms))]
        missing += [] if quiz else ['quiz']
        missing += [] if all(solutions) else ['a solution for each exercise']
        if missing:
            raise ContentError('A complete lesson also needs: ' + ', '.join(missing))

    filename = meta.get('filename', LANGUAGES[language][0])
    folder = f'examples/{slug}'
    lesson = {
        'id': slug, 'title': meta['title'], 'objective': meta['objective'],
        'concept': single['concept'], 'use': single['use'], 'practice': single['practice'],
        'reference': meta['reference'], 'language': language, 'filename': filename,
        'command': meta.get('command', LANGUAGES[language][1]), 'output': single['output'],
        'code': single['code'], 'example': f'{folder}/{filename}',
        'exercises': [{'id': f'{slug}-{number}', 'prompt': prompt} for number, prompt in enumerate(exercises, 1)],
        'question': single['question'], 'answer': single['answer'],
    }
    if all(solutions):
        lesson['solutions'] = solutions
    if meta.get('match', 'exact') != 'exact':
        lesson['match'] = meta['match']
    if meta.get('runner'):
        lesson['runner'] = meta['runner']
    if meta.get('required_env'):
        lesson['required_env'] = meta['required_env']
    if meta.get('live_command'):
        lesson['live'] = {
            'command': meta['live_command'],
            'env': [name.strip() for name in meta.get('live_env', '').split(',') if name.strip()],
        }
    if meta.get('minutes'):
        lesson['minutes'] = int(meta['minutes'])
    if 'requirements.txt' in files:
        lesson['requirements'] = f'{folder}/requirements.txt'
    companions = [name for name in files if name != 'requirements.txt']
    if companions:
        lesson['companion_files'] = [{'path': f'{folder}/{name}', 'label': name} for name in companions]
    for key in ('mistake', 'comparison', 'bridge'):
        if single.get(key):
            lesson[key] = single[key]
    if single.get('hint'):
        lesson['solution'] = single['hint']
    if quiz:
        lesson['quiz'] = quiz
    for key in LIST_SECTIONS:
        if lists.get(key):
            lesson[key] = lists[key]
    if terms:
        lesson['terms'] = terms
    lesson['_files'] = {filename: single['code'], **files}
    return lesson


def load(strict=True):
    """Return the whole roadmap. With strict=False, lessons that are listed but not written yet are skipped."""
    roadmap = json.loads((CONTENT / 'roadmap.json').read_text(encoding='utf-8'))
    stage_records = {stage['id']: stage for stage in roadmap['stages']}
    if len(stage_records) != len(roadmap['stages']):
        raise ContentError('Duplicate stage id in roadmap.json')
    levels, stages, lessons, missing = [], [], [], []
    seen = set()
    for level in roadmap['levels']:
        levels.append({key: level[key] for key in ('id', 'kind', 'label', 'title', 'summary', 'outcome', 'stages')})
        for stage_id in level['stages']:
            record = stage_records.pop(stage_id, None)
            if record is None:
                raise ContentError(f'Level {level["id"]} lists an unknown or repeated stage: {stage_id}')
            requires = record.get('requires', [])
            stage = {
                'id': stage_id, 'number': len(stages) + 1, 'level': level['id'], 'title': record['title'],
                'description': record['description'], 'outcome': record['outcome'], 'requires': requires,
            }
            stages.append(stage)
            previous = None
            for slug in record['lessons']:
                if slug in seen:
                    raise ContentError(f'Lesson listed twice: {slug}')
                seen.add(slug)
                path = CONTENT / 'lessons' / stage_id / f'{slug}.txt'
                if not path.is_file():
                    if strict:
                        raise ContentError(f'Missing lesson file: {path.relative_to(ROOT)}')
                    missing.append(slug)
                    continue
                lesson = parse_lesson(path)
                lesson['stage'] = stage_id
                lesson['prerequisites'] = [previous] if previous else []
                lesson['_requires'] = [] if previous else requires
                previous = slug
                lessons.append(lesson)
    if stage_records:
        raise ContentError('Stages not placed in a level: ' + ', '.join(stage_records))
    last_of = {}
    for lesson in lessons:
        last_of[lesson['stage']] = lesson['id']
    for lesson in lessons:
        lesson['prerequisites'] += [last_of[stage] for stage in lesson.pop('_requires') if stage in last_of]
    written = {path.stem for path in (CONTENT / 'lessons').glob('*/*.txt')}
    unlisted = written - seen
    if unlisted:
        raise ContentError('Lesson files not listed in roadmap.json: ' + ', '.join(sorted(unlisted)))
    projects = json.loads((CONTENT / 'projects.json').read_text(encoding='utf-8'))
    return {'levels': levels, 'stages': stages, 'lessons': lessons, 'projects': projects, 'missing': missing}
