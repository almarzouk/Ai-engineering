"""Generate independent HTML entry points for the static academy."""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    'index': 'الأكاديمية', 'dashboard': 'لوحة التقدم', 'roadmap': 'خريطة التعلم',
    'projects': 'المشاريع', 'glossary': 'القاموس', 'resources': 'المصادر',
    'playground': 'مختبر الأكواد', 'interview': 'المقابلات',
    'best-practices': 'أفضل الممارسات', 'settings': 'الإعدادات',
    'bookmarks': 'المحفوظات', 'notes': 'الملاحظات', 'assessments': 'التقييم والمراجعة',
}


def page(path, title, view, identifier=''):
    base = '../' * (len(path.parts) - 1)
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f'''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} | Applied AI Engineering Academy</title>
<link rel="stylesheet" href="{base}assets/academy.css">
<script type="module" src="{base}assets/academy.js"></script>
</head>
<body data-view="{view}" data-id="{identifier}" data-base="{base}">
<a class="skip" href="#content">انتقل إلى المحتوى</a>
<header class="top">
<a class="brand" href="{base}index.html"><span class="logo" aria-hidden="true">⌘</span><span lang="en" dir="ltr">Applied AI Engineering Academy</span></a>
<button id="search-open" aria-keyshortcuts="Control+k Meta+k">بحث <kbd>⌘ K</kbd></button>
<a class="quick" href="{base}dashboard.html">لوحة التقدم <span id="percent"></span></a>
<a id="resume" class="quick" href="{base}roadmap.html">تابع التعلم</a>
<button id="theme" aria-pressed="false">المظهر الداكن</button>
</header>
<div class="layout">
<aside aria-label="التنقل"><details id="navigation" open><summary>التنقل والمنهج</summary><nav id="nav"><a href="{base}roadmap.html">خريطة التعلم</a></nav></details></aside>
<main id="content" tabindex="-1"><h1>{escape(title)}</h1><p role="status">جارٍ تحميل المحتوى…</p><noscript>فعّل JavaScript لعرض محتوى الأكاديمية.</noscript></main>
</div>
<dialog id="search-dialog" aria-labelledby="search-title"><form method="dialog"><button>إغلاق</button></form>
<h2 id="search-title">البحث العام</h2><label>عبارة البحث <input type="search" id="query"></label>
<label>الفئة <select id="search-kind"><option value="">الكل</option></select></label><div id="results" aria-live="polite"></div></dialog>
<p id="status" role="status" class="toast"></p>
</body></html>
''', encoding='utf-8')


def build():
    data = json.loads((ROOT / 'data/curriculum.json').read_text())
    for name, title in PAGES.items():
        page(Path(name + '.html'), title, name)
    for stage in data['stages']:
        page(Path(stage['url']), stage['title'], 'stage', stage['id'])
    for lesson in data['lessons']:
        page(Path(lesson['url']), lesson['title'], 'lesson', lesson['id'])
    for project in data['projects']:
        page(Path(project['url']), project['title'], 'project', project['id'])


if __name__ == '__main__':
    build()
