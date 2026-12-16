"""Check the prose style of lesson files against content/AUTHORING.md.

    python3 scripts/lint.py content/lessons/<stage>/<lesson>.txt ...

Prints one line per finding and exits with 1 when there is any. Only prose sections are read, never code or output.
"""
import re
import sys
from pathlib import Path

import content

PROSE = {'concept', 'use', 'practice', 'mistake', 'comparison', 'bridge', 'walkthrough', 'takeaways', 'terms',
         'exercise', 'quiz', 'interview'}
RULES = [
    (re.compile('[—–]'), 'dash: use a comma, a colon or two sentences'),
    (re.compile('؛'), 'Arabic semicolon: split into two sentences'),
    (re.compile('[٠-٩]'), 'Arabic-Indic digit: use 0-9'),
    (re.compile('```'), 'code fence in prose: use single backticks, code belongs in "=== code"'),
    (re.compile(r'(^|[.:؟]\s+)في هذا الدرس|سنتعلم|سوف نتعلم|سنتعرف|هل تساءلت|هيا بنا|دعنا |لنبدأ|كما ذكرنا|من الجدير بالذكر|'
                'تجدر الإشارة|بكل بساطة|في عالم '), 'filler or lecture phrasing: state the fact directly'),
    (re.compile('!'), 'exclamation mark in prose'),
    (re.compile(r'[؀-ۿ][^`\n]*;'), 'Latin semicolon in Arabic prose'),
]


def lint(path):
    """Return (section, message) pairs for one lesson file."""
    findings = []
    for name, _, body in content.split_sections(Path(path).read_text(encoding='utf-8')):
        if name == 'meta':
            body = '\n'.join(line for line in body.splitlines() if line.startswith('objective:'))
        elif name not in PROSE:
            continue
        for paragraph in re.split(r'\n\s*\n', body.strip()):
            if paragraph.count('`') % 2:
                findings.append((name, 'unbalanced backticks in a paragraph'))
            prose = re.sub(r'`[^`\n]*`', '`x`', paragraph)  # inline code is not prose
            for pattern, message in RULES:
                found = pattern.search(prose)
                if found:
                    findings.append((name, f'{message}: ...{prose[max(0, found.start() - 25):found.end() + 25]!r}'))
    return findings


if __name__ == '__main__':
    total = 0
    for name in sys.argv[1:]:
        for section, message in lint(name):
            total += 1
            print(f'{Path(name).stem}: [{section}] {message}')
    print(f'{total} finding(s) in {len(sys.argv) - 1} file(s)')
    sys.exit(1 if total else 0)
