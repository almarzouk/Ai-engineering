(() => {
  'use strict';

  /* ---------- Data ---------- */
  const { levels, stages, lessons, projects, files } = JSON.parse(document.getElementById('academy-data').textContent);
  const byId = new Map(lessons.map(item => [item.id, item]));
  const stageById = new Map(stages.map(item => [item.id, item]));
  const levelById = new Map(levels.map(item => [item.id, item]));
  const projectById = new Map(projects.map(item => [item.id, item]));
  const stageRows = new Map(stages.map(stage => [stage.id, lessons.filter(item => item.stage === stage.id)]));
  const lessonsOf = stage => stageRows.get(stage.id);
  const stagesOf = level => level.stages.map(id => stageById.get(id));
  const levelRows = level => stagesOf(level).flatMap(lessonsOf);
  // The global position drives "previous" and "next". The number shown beside a lesson counts inside its stage.
  const position = new Map(lessons.map((item, index) => [item.id, index]));
  const numberOf = new Map(stages.flatMap(stage => lessonsOf(stage).map((item, index) => [item.id, index + 1])));
  const coreLevels = levels.filter(level => level.kind !== 'track');
  const STACKS = { python: 'Python', php: 'PHP', laravel: 'Laravel' };
  const stackOf = lesson => lesson.runner === 'laravel' ? 'laravel' : lesson.language;
  const codeKind = name => name.endsWith('.py') ? 'python' : name.endsWith('.php') ? 'php' : '';
  const baseName = path => path.split('/').pop();
  // Placeholder values for the live mode of a lesson. The reader replaces them with the provider's own values.
  const ENV_HINTS = {
    LLM_BASE_URL: 'http://localhost:11434/v1', LLM_API_KEY: 'your-api-key', LLM_MODEL: 'your-model-name',
    LLM_EMBEDDING_MODEL: 'your-embedding-model-name', ANTHROPIC_MODEL: 'your-model-name', ANTHROPIC_API_KEY: 'your-api-key',
  };

  /* ---------- Helpers ---------- */
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const main = $('#content');
  const esc = value => String(value ?? '').replace(/[&<>"']/g, ch =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[ch]);
  const bdi = value => `<bdi>${esc(value)}</bdi>`;
  const pad = value => String(value).padStart(2, '0');
  const href = (...parts) => '#/' + parts.filter(Boolean).map(encodeURIComponent).join('/');
  const percent = (done, total) => total ? Math.round(done / total * 100) : 0;
  // Fractions stay left-to-right so "3 / 105" never reads as "105 / 3" inside Arabic text.
  const frac = (done, total) => `<span class="num" dir="ltr">${done} / ${total}</span>`;

  // Arabic prose carries identifiers and shell commands. A left-to-right run that looks like code is isolated
  // as one <code> element, so a phrase such as "python3 -m invoice_tools 125 375" keeps its order in RTL text.
  const ASCII_RUN = /(?:[A-Za-z_$@]|--?[A-Za-z])[\x21-\x7E]*(?: [\x21-\x7E]+)*/g;
  const CODE_HINT = /[_=$]|\w[(\[]|(?:^| )--?[A-Za-z]|\.(?:py|txt|json|csv|pdf|md|db|toml|ya?ml|env|html)\b|\b[a-z_]\w*\.[a-z_]\w*|^(?:python3?|pip3?|pytest|uvicorn|curl|git|source) /;
  function trimRun(match) {
    const stop = match.search(/\. /);
    const run = stop < 0 ? match : match.slice(0, stop);
    let end = run.length;
    for (;;) {
      const last = run[end - 1];
      const body = run.slice(0, end);
      const unbalanced = (open, close) => last === close && body.split(close).length > body.split(open).length;
      if (' .,:;!([{'.includes(last) || (last === '?' && /\w/.test(run[end - 2] ?? '')) || unbalanced('(', ')') || unbalanced('[', ']')) end--;
      else return body;
    }
  }
  // Authors mark inline code with backticks. Text outside backticks still goes through the detection below,
  // which is what the older lessons rely on.
  function rich(value) {
    const parts = String(value ?? '').split('`');
    if (parts.length % 2 === 0) parts.push(parts.splice(-2).join('`'));  // an unpaired backtick stays literal
    return parts.map((part, index) => index % 2 ? `<code>${esc(part)}</code>` : detectCode(part)).join('');
  }
  // A blank line in a lesson text starts a new paragraph.
  const paragraphs = (value, attrs = ' class="prose"') => String(value ?? '').split(/\n{2,}/).filter(part => part.trim())
    .map(part => `<p${attrs}>${rich(part.trim())}</p>`).join('');
  const prose = value => paragraphs(value);
  function detectCode(text) {
    let html = '';
    let last = 0;
    const pattern = new RegExp(ASCII_RUN);
    for (let match; (match = pattern.exec(text));) {
      const run = trimRun(match[0]);
      // Scanning resumes right after the trimmed run, so text cut off at a sentence end is examined again.
      pattern.lastIndex = match.index + Math.max(run.length, 1);
      if (!run || !CODE_HINT.test(run)) continue;
      html += esc(text.slice(last, match.index)) + `<code>${esc(run)}</code>`;
      last = match.index + run.length;
    }
    return html + esc(text.slice(last));
  }

  const ICONS = {
    home: 'M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z',
    map: 'M9 4 3 6.5V20l6-2.5 6 2.5 6-2.5V4l-6 2.5zM9 4v13.5M15 6.5V20',
    box: 'M21 8 12 3 3 8v8l9 5 9-5zM3 8l9 5 9-5M12 13v8',
    code: 'm8 8-4 4 4 4M16 8l4 4-4 4M13.5 5l-3 14',
    chart: 'M5 20v-8M11 20V5M17 20v-5M3 20h18',
    refresh: 'M20 11a8 8 0 0 0-14.9-3M4 4v4h4M4 13a8 8 0 0 0 14.9 3M20 20v-4h-4',
    bookmark: 'M6 4h12v17l-6-4-6 4z',
    note: 'M5 4h14v16H5zM9 9h6M9 13h6M9 17h3',
    book: 'M5 4h13a1 1 0 0 1 1 1v15H7a2 2 0 0 1-2-2zM5 18a2 2 0 0 1 2-2h12',
    chat: 'M4 5h16v11H9l-5 4z',
    shield: 'M12 3 4 6v6c0 4.5 3.2 7.8 8 9 4.8-1.2 8-4.5 8-9V6zM9 12l2 2 4-4',
    link: 'M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1',
    sliders: 'M4 7h10M18 7h2M4 17h2M10 17h10M16 5v4M8 15v4',
    search: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4',
    sun: 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5 19 19M5 19l1.5-1.5M17.5 6.5 19 5',
    moon: 'M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z',
    menu: 'M4 7h16M4 12h16M4 17h16',
    close: 'M6 6l12 12M18 6 6 18',
    check: 'M5 12.5l4.5 4.5L19 7.5',
    copy: 'M9 9h11v11H9zM5 15H4V4h11v1',
    download: 'M12 4v11M7 11l5 5 5-5M5 20h14',
    back: 'M10 6l6 6-6 6',
    forward: 'M14 6l-6 6 6 6',
    file: 'M7 3h7l5 5v13H7zM14 3v5h5',
    clock: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 8v4l3 2',
    external: 'M14 4h6v6M20 4l-9 9M18 14v6H4V6h6',
    terminal: 'M4 5h16v14H4zM8 10l3 2-3 2M13 14h3',
    target: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z',
    bulb: 'M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3z',
    alert: 'M12 4 3 20h18zM12 10v4M12 17v.5',
    edit: 'M4 20h4L19 9l-4-4L4 16zM13 7l4 4',
    question: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.7M12 17v.5',
    flag: 'M5 21V4h13l-2 4 2 4H5',
  };
  const icon = (name, size = 18) => `<svg class="icon" viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${ICONS[name]}"/></svg>`;

  /* ---------- Code rendering ---------- */
  const PY_KEYWORDS = new Set('False None True and as assert async await break case class continue def del elif else except finally for from global if import in is lambda match nonlocal not or pass raise return try while with yield'.split(' '));
  const PY_BUILTINS = new Set('abs all any bool bytes dict enumerate filter float frozenset getattr hasattr int isinstance iter len list map max min next object open print range repr reversed round set setattr sorted str sum super tuple type zip Exception KeyError LookupError RuntimeError TypeError ValueError'.split(' '));
  const PHP_KEYWORDS = new Set('abstract and array as bool break callable case catch class clone const continue declare default do echo else elseif empty enum extends false final finally float fn for foreach function global if implements include include_once instanceof int interface isset iterable list match mixed namespace never new null object or parent print private protected public readonly require require_once return self static string switch throw trait true try unset use var void while yield'.split(' '));
  const PHP_BUILTINS = new Set('array_filter array_key_exists array_keys array_map array_merge array_slice array_sum array_values count explode fclose feof fgets fopen fwrite getenv implode in_array is_array is_int is_string json_decode json_encode max min number_format printf round sprintf str_contains str_starts_with strlen strtolower substr trim usort'.split(' '));
  // Each language names the same token groups: c comment, s string, d decorator or tag, n number, v variable, w word.
  const LANGS = {
    python: {
      token: /(?<c>#[^\n]*)|(?<s>(?:\b[rbfuRBFU]{1,2})?(?:"""[\s\S]*?"""|'''[\s\S]*?'''|"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'))|(?<d>@[A-Za-z_][\w.]*)|\b(?<n>\d[\d_]*(?:\.\d+)?)\b|\b(?<w>[A-Za-z_]\w*)\b/g,
      keywords: PY_KEYWORDS, builtins: PY_BUILTINS, definers: new Set(['def', 'class']),
    },
    php: {
      token: /(?<c>\/\/[^\n]*|#(?!\[)[^\n]*|\/\*[\s\S]*?\*\/)|(?<s>"(?:[^"\\]|\\[\s\S])*"|'(?:[^'\\]|\\[\s\S])*')|(?<d><\?php\b|\?>|#\[[^\]\n]*\])|\b(?<n>\d[\d_]*(?:\.\d+)?)\b|(?<v>\$[A-Za-z_]\w*)|\b(?<w>[A-Za-z_]\w*)\b/g,
      keywords: PHP_KEYWORDS, builtins: PHP_BUILTINS, definers: new Set(['function', 'class', 'interface', 'trait', 'enum']),
    },
  };
  function highlight(code, language) {
    const { token, keywords, builtins, definers } = LANGS[language];
    let html = '';
    let last = 0;
    let previous = '';
    const tag = (kind, text) => `<span class="tok-${kind}">${esc(text)}</span>`;
    for (const match of code.matchAll(token)) {
      const { c, s, d, n, v, w } = match.groups;
      const gap = code.slice(last, match.index);
      html += esc(gap);
      last = match.index + match[0].length;
      if (c) html += tag('c', c);
      else if (s) html += tag('s', s);
      else if (d) html += tag('d', d);
      else if (n) html += tag('n', n);
      else if (v) html += tag('v', v);
      // A name directly after "def" or "function" is a definition. "function (" is a closure and has no name.
      else if (definers.has(previous) && !gap.trim()) html += tag('f', w);
      else if (keywords.has(w)) html += tag('k', w);
      else if (builtins.has(w)) html += tag('b', w);
      else html += esc(w);
      if (w) previous = w;
      else if (!c) previous = '';
    }
    return html + esc(code.slice(last));
  }
  function codeBlock(code, { label = 'text', kind = '', save = '' } = {}) {
    const text = String(code ?? '').replace(/\n$/, '');
    const body = LANGS[kind] ? highlight(text, kind)
      : kind === 'term' ? text.split('\n').map(line => `<span class="line">${esc(line)}</span>`).join('')
        : esc(text);
    return `<div class="code ${kind === 'term' ? 'term' : kind === 'out' ? 'out' : ''}">
      <div class="code-bar"><span>${esc(label)}</span><div class="tools">
        ${save ? `<button type="button" data-save="${esc(save)}">${icon('download', 14)} تنزيل</button>` : ''}
        <button type="button" data-copy>${icon('copy', 14)} نسخ</button></div></div>
      <pre dir="ltr" tabindex="0"><code>${body}</code></pre></div>`;
  }

  /* ---------- Study state (browser storage) ---------- */
  const KEY = 'applied-ai-academy-v1';
  const STATUSES = {
    'not-started': 'لم يبدأ', 'in-progress': 'قيد الدراسة', completed: 'مكتمل',
    review: 'يحتاج مراجعة', mastered: 'متقن',
  };
  const THEMES = ['auto', 'light', 'dark'];
  const emptyState = () => ({ version: 1, theme: 'auto', last: null, lessons: {}, projects: {}, goals: { lessons: 4, minutes: 180 }, activity: {} });
  const isRecord = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  const isCount = value => Number.isSafeInteger(value) && value >= 0;
  const isTime = value => value === undefined || (isCount(value) && value <= 8640000000000000);
  function validState(data) {
    if (!isRecord(data) || data.version !== 1 || !THEMES.includes(data.theme) ||
        !isRecord(data.lessons) || !isRecord(data.projects) || !isRecord(data.goals) || !isRecord(data.activity) ||
        !isCount(data.goals.lessons) || !isCount(data.goals.minutes) ||
        (data.last !== null && !byId.has(data.last))) return false;
    return Object.entries(data.lessons).every(([id, item]) =>
      byId.has(id) && isRecord(item) && Object.hasOwn(STATUSES, item.status) &&
      ['started', 'visited', 'finished', 'due'].every(field => isTime(item[field])) &&
      (item.confidence === undefined || [0, 1, 2, 3].includes(item.confidence)) &&
      (item.note === undefined || typeof item.note === 'string') &&
      (item.bookmark === undefined || typeof item.bookmark === 'boolean') &&
      (item.minutes === undefined || isCount(item.minutes)) &&
      (item.quiz === undefined || (isCount(item.quiz) && item.quiz <= 100)) &&
      (item.exercises === undefined || (Array.isArray(item.exercises) && item.exercises.every(value => typeof value === 'string')))
    ) && Object.entries(data.projects).every(([id, value]) => projectById.has(id) && typeof value === 'boolean')
      && Object.entries(data.activity).every(([date, value]) => /^\d{4}-\d{2}-\d{2}$/.test(date) && isCount(value));
  }
  function readState() {
    try {
      const data = JSON.parse(localStorage.getItem(KEY));
      if (validState(data)) return data;
    } catch { /* Blocked or damaged storage starts a fresh session. */ }
    return emptyState();
  }
  let state = readState();
  const dayKey = date => [date.getFullYear(), pad(date.getMonth() + 1), pad(date.getDate())].join('-');
  const formatDate = value => new Date(value).toLocaleDateString('ar', { day: 'numeric', month: 'long', year: 'numeric' });
  const isDone = item => ['completed', 'mastered'].includes(item?.status);
  const statusKey = lesson => state.lessons[lesson.id]?.status ?? 'not-started';
  const doneCount = rows => rows.filter(item => isDone(state.lessons[item.id])).length;
  const isComplete = rows => rows.length > 0 && doneCount(rows) === rows.length;
  const nextLesson = () => lessons.find(item => !isDone(state.lessons[item.id])) ?? lessons.at(-1);
  const resumeLesson = () => byId.get(state.last) ?? nextLesson();
  const dueLessons = () => lessons.filter(item => state.lessons[item.id]?.status === 'review' || (state.lessons[item.id]?.due ?? Infinity) <= Date.now());
  function scheduleReview(item, confidence, now = new Date()) {
    const delays = [1, 3, 7, 14];
    const delay = confidence === 3 && item.confidence === 3 ? 30 : delays[confidence];
    item.confidence = confidence;
    const due = new Date(now);
    due.setDate(due.getDate() + delay);
    item.due = due.getTime();
  }

  let toastTimer;
  function toast(message) {
    const node = $('#status');
    node.textContent = message;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { node.textContent = ''; }, 2600);
  }
  function persist(message) {
    try {
      localStorage.setItem(KEY, JSON.stringify(state));
      if (message) toast(message);
    } catch { toast('تعذّر الحفظ في المتصفح. صدّر نسخة احتياطية من الإعدادات.'); }
    renderChrome();
  }

  /* ---------- Chrome: app bar and curriculum rail ---------- */
  const darkQuery = matchMedia('(prefers-color-scheme: dark)');
  const isDark = () => state.theme === 'dark' || (state.theme === 'auto' && darkQuery.matches);
  function applyTheme() {
    const root = document.documentElement;
    if (state.theme === 'auto') delete root.dataset.theme;
    else root.dataset.theme = state.theme;
    const button = $('#theme');
    button.innerHTML = icon(isDark() ? 'sun' : 'moon');
    button.setAttribute('aria-label', isDark() ? 'التبديل إلى المظهر الفاتح' : 'التبديل إلى المظهر الداكن');
    $('meta[name="theme-color"]').content = isDark() ? '#111b20' : '#ffffff';
  }
  const NAV = [
    ['التعلّم', [['home', 'الرئيسية', 'home'], ['roadmap', 'خريطة التعلم', 'map'], ['projects', 'المشاريع', 'box'], ['playground', 'مختبر الأكواد', 'code']]],
    ['المتابعة', [['dashboard', 'لوحة التقدم', 'chart'], ['review', 'المراجعة والتقييم', 'refresh'], ['bookmarks', 'المحفوظات', 'bookmark'], ['notes', 'الملاحظات', 'note']]],
    ['المراجع', [['glossary', 'المصطلحات', 'book'], ['interview', 'أسئلة المقابلات', 'chat'], ['practices', 'أفضل الممارسات', 'shield'], ['resources', 'المصادر الرسمية', 'link'], ['settings', 'الإعدادات', 'sliders']]],
  ];
  const TITLES = Object.fromEntries(NAV.flatMap(([, items]) => items.map(([name, title]) => [name, title])));
  let route = { name: 'home' };
  const openStages = new Set();
  function renderChrome() {
    const total = percent(doneCount(lessons), lessons.length);
    $('#percent').textContent = total + '٪';
    $('#ring-value').style.strokeDashoffset = String(100 - total);
    const resume = resumeLesson();
    $('#resume').href = href('lesson', resume.id);
    $('#resume').title = resume.title;
    const counts = { review: dueLessons().length };
    const activeLesson = route.name === 'lesson' ? byId.get(route.id) : null;
    $('#nav').innerHTML = NAV.map(([label, items]) => `<div class="rail-group"><div class="rail-label">${label}</div>${items.map(([name, title, glyph]) =>
      `<a href="${name === 'home' ? '#/' : href(name)}"${route.name === name ? ' aria-current="page"' : ''}>${icon(glyph)}<span>${title}</span>${counts[name] ? `<span class="rail-count num">${counts[name]}</span>` : ''}</a>`).join('')}</div>`).join('')
      + levels.map(level => `<div class="rail-group${level.kind === 'track' ? ' is-track' : ''}"><div class="rail-label">${esc(level.label)} · ${esc(level.title)}</div>${stagesOf(level).map(stage => {
        const rows = lessonsOf(stage);
        const done = doneCount(rows);
        const open = openStages.has(stage.id);
        return `<details class="stage-node${isComplete(rows) ? ' is-done' : ''}" data-stage="${esc(stage.id)}"${open ? ' open' : ''}>
          <summary><span class="num">${pad(stage.number)}</span>${bdi(stage.title)}<span class="rail-count num">${done}/${rows.length}</span></summary>
          <div class="stage-lessons"><a href="${href('stage', stage.id)}"${route.name === 'stage' && route.id === stage.id ? ' aria-current="page"' : ''}>نظرة على المرحلة</a>
          ${rows.map(row => `<a href="${href('lesson', row.id)}"${activeLesson === row ? ' aria-current="page"' : ''}><span class="dot ${statusKey(row)}" title="${STATUSES[statusKey(row)]}"></span>${bdi(row.title)}</a>`).join('')}</div></details>`;
      }).join('')}</div>`).join('');
  }
  $('#nav').addEventListener('click', event => {
    const node = event.target.closest('summary')?.parentElement;
    if (!node?.dataset.stage) return;
    // The click toggles the element after this handler, so the new state is the opposite of the current one.
    if (node.open) openStages.delete(node.dataset.stage);
    else openStages.add(node.dataset.stage);
  });
  const closeNav = () => { document.body.classList.remove('nav-open'); $('#menu').setAttribute('aria-expanded', 'false'); };
  $('#menu').onclick = () => {
    const open = document.body.classList.toggle('nav-open');
    $('#menu').setAttribute('aria-expanded', String(open));
  };
  $('#scrim').onclick = closeNav;
  $('#theme').onclick = () => { state.theme = isDark() ? 'light' : 'dark'; applyTheme(); persist(); };
  darkQuery.addEventListener('change', applyTheme);

  /* ---------- Shared view pieces ---------- */
  const statusChip = lesson => `<span class="chip ${statusKey(lesson)}">${STATUSES[statusKey(lesson)]}</span>`;
  const bar = (done, total, label) => `<div class="bar${total && done === total ? ' is-done' : ''}" role="progressbar" aria-label="${esc(label)}" aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="${done}"><span style="inline-size:${percent(done, total)}%"></span></div>`;
  const pageHead = (title, lead = '', eyebrow = '') => `<header class="page-head">${eyebrow ? `<p class="eyebrow">${eyebrow}</p>` : ''}<h1>${title}</h1>${lead ? `<p>${lead}</p>` : ''}</header>`;
  const empty = message => `<p class="empty">${message}</p>`;
  // Inside its own stage a lesson shows its number there. In mixed lists the stage number comes first: 03.12.
  const lessonRow = (lesson, extra = '', local = false) => `<a class="row" href="${href('lesson', lesson.id)}"><span class="num" dir="ltr">${local ? '' : pad(stageById.get(lesson.stage).number) + '.'}${pad(numberOf.get(lesson.id))}</span>
    <span class="row-body"><strong>${bdi(lesson.title)}</strong><small>${extra || rich(lesson.objective)}</small></span>${statusChip(lesson)}</a>`;
  const lessonRows = (rows, message, extra, local) => rows.length ? `<div class="rows">${rows.map(row => lessonRow(row, extra?.(row), local)).join('')}</div>` : empty(message);
  const stackChip = key => `<span class="chip stack-${key}">${STACKS[key]}</span>`;
  const outcome = text => `<p class="outcome">${icon('flag', 15)}<span>${rich(text)}</span></p>`;
  const levelCard = level => {
    const rows = levelRows(level);
    return `<article class="level${level.kind === 'track' ? ' is-track' : ''}${isComplete(rows) ? ' is-done' : ''}">
      <header class="level-head"><span class="level-tag">${esc(level.label)}</span><h3>${esc(level.title)}</h3><span class="chip outline num">${doneCount(rows)}/${rows.length}</span></header>
      <p>${rich(level.summary)}</p>
      <div class="level-stages">${stagesOf(level).map(stage => {
        const stageLessons = lessonsOf(stage);
        return `<a class="stage-link${isComplete(stageLessons) ? ' is-done' : ''}" href="${href('stage', stage.id)}"><span class="num">${pad(stage.number)}</span>${bdi(stage.title)}<span class="num muted">${doneCount(stageLessons)}/${stageLessons.length}</span></a>`;
      }).join('')}</div>${outcome(level.outcome)}</article>`;
  };
  const projectStack = project => project.stack ?? 'python';
  const projectCard = project => `<a class="card" href="${href('project', project.id)}"><div class="card-top"><span class="chips">${stackChip(projectStack(project))}<span class="chip outline">${project.milestones.length} خطوات</span></span>
    ${state.projects[project.id] ? '<span class="chip completed">مكتمل</span>' : ''}</div><h3>${bdi(project.title)}</h3><p>${rich(project.description)}</p></a>`;
  const fileButton = (path, label) => `<button type="button" class="file" data-file="${esc(path)}">${icon('file', 15)}<span>${bdi(label)}</span></button>`;
  const stat = (value, label, tone = '') => `<div class="stat ${tone}"><b>${value}</b><span>${label}</span></div>`;

  /* ---------- Views ---------- */
  const views = {
    home() {
      const done = doneCount(lessons);
      const resume = resumeLesson();
      const started = Object.keys(state.lessons).length > 0;
      main.innerHTML = `<div class="page">
        <section class="hero"><div class="hero-copy"><p class="eyebrow">من الصفر إلى الاحتراف · بالعربية</p>
          <h1>خارطة طريق مهندس الذكاء الاصطناعي</h1>
          <p>تبدأ من أول طلب ترسله إلى نموذج لغوي، وتنتهي بنظام يعمل في الإنتاج: نماذج، استرجاع، وكلاء، تقييم، أمان، وتصميم أنظمة. كل درس مثال تشغّله على جهازك، ومعه مسار تطبيقي للبناء بلغة PHP وإطار Laravel.</p>
          <div class="actions"><a class="btn btn-primary" href="${href('lesson', resume.id)}">${started ? 'تابع التعلّم' : 'ابدأ الدرس الأول'} ${icon('forward', 16)}</a>
          <a class="btn" href="${href('roadmap')}">${icon('map', 16)} خريطة التعلم</a></div></div>
          <div class="hero-next"><p class="eyebrow">${started ? 'توقفت عند' : 'نقطة البداية'}</p><h2>${bdi(resume.title)}</h2><p>${rich(resume.objective)}</p>
          ${bar(done, lessons.length, 'التقدم الكلي')}<p>${frac(done, lessons.length)} درس · <span class="num">${percent(done, lessons.length)}٪</span></p></div></section>
        <section class="stats" aria-label="أرقام الخارطة">${stat(coreLevels.length, 'مستويات متدرجة')}${stat(stages.length, 'مرحلة')}${stat(lessons.length, 'درس بمثال قابل للتشغيل')}${stat(projects.length, 'مشاريع تطبيقية')}</section>
        <section><div class="section-title"><h2>المستويات</h2><a href="${href('roadmap')}">عرض الخريطة كاملة</a></div>
          <div class="levels">${levels.map(levelCard).join('')}</div></section>
        <section><div class="section-title"><h2>المشاريع</h2><a href="${href('projects')}">كل المشاريع</a></div><div class="grid">${projects.map(projectCard).join('')}</div></section>
        <section><div class="section-title"><h2>طريقة الدراسة</h2></div><div class="grid how">
          <div class="card"><h3>اقرأ المفهوم وحالة الاستخدام</h3><p>كل درس يشرح مفهوماً واحداً بمثال من أنظمة الأعمال: فواتير، مستندات، وطلبات عملاء.</p></div>
          <div class="card"><h3>شغّل المثال محلياً</h3><p>كل مثال يعمل دون مفتاح ودون اتصال. الدروس التي تستدعي نموذجاً فيها وضع حيّ تفعّله ببيانات مزوّدك.</p></div>
          <div class="card"><h3>حلّ التمارين والاختبار</h3><p>ثلاثة تمارين متدرجة بحلولها، واختبار قصير مع شرح كل إجابة، ثم سؤال مقابلة.</p></div>
          <div class="card"><h3>راجع في موعدها</h3><p>قيّم فهمك بعد الدرس، فيتحدد موعد المراجعة التالية بحسب تقييمك.</p></div></div></section></div>`;
    },

    roadmap() {
      const current = resumeLesson().stage;
      main.innerHTML = `<div class="page">${pageHead('خريطة التعلم', `${coreLevels.length} مستويات يبني كل منها على ما قبله، من فهم النموذج اللغوي إلى تصميم نظام كامل. المسار التطبيقي يُدرس بالتوازي بعد المستوى 0.`)}
        ${levels.map(level => `<section class="level-block${level.kind === 'track' ? ' is-track' : ''}">
          <header class="level-banner"><span class="level-tag">${esc(level.label)}</span><h2>${esc(level.title)}</h2><p>${rich(level.summary)}</p>${outcome(level.outcome)}</header>
          <div class="path">${stagesOf(level).map(stage => {
            const rows = lessonsOf(stage);
            const done = doneCount(rows);
            const cls = isComplete(rows) ? 'is-done' : stage.id === current ? 'is-active' : '';
            return `<div class="path-step ${cls}"><span class="path-pin">${pad(stage.number)}</span>
              <details class="path-card"${stage.id === current ? ' open' : ''}><summary><h3>${bdi(stage.title)}</h3><span class="chip outline num">${done}/${rows.length}</span>
              <p>${rich(stage.description)}</p>${bar(done, rows.length, stage.title)}</summary>
              ${lessonRows(rows, 'دروس هذه المرحلة قيد الإعداد.', null, true)}</details></div>`;
          }).join('')}</div></section>`).join('')}</div>`;
    },

    stage({ id }) {
      const stage = stageById.get(id);
      if (!stage) return notFound();
      const level = levelById.get(stage.level);
      const rows = lessonsOf(stage);
      const done = doneCount(rows);
      const index = stages.indexOf(stage);
      // The applied track is read beside the core path, so paging never crosses from one into the other.
      const [previous, next] = [stages[index - 1], stages[index + 1]].map(other => other && levelById.get(other.level).kind === level.kind ? other : null);
      const start = rows.find(row => !isDone(state.lessons[row.id])) ?? rows[0];
      const requires = stage.requires.map(key => stageById.get(key));
      main.innerHTML = `<div class="page"><nav class="crumbs" aria-label="المسار"><a href="#/">الرئيسية</a>/<a href="${href('roadmap')}">خريطة التعلم</a>/<span>${esc(level.label)} · ${esc(level.title)}</span></nav>
        ${pageHead(bdi(stage.title), rich(stage.description), `المرحلة ${stage.number} من ${stages.length}`)}
        <div class="panel"><div class="goal"><div><span>${done} من ${rows.length} درس مكتمل</span><span class="num">${percent(done, rows.length)}٪</span></div>${bar(done, rows.length, stage.title)}</div>
          ${outcome(stage.outcome)}
          <div class="actions">${start ? `<a class="btn btn-primary" href="${href('lesson', start.id)}">${done ? 'تابع المرحلة' : 'ابدأ المرحلة'} ${icon('forward', 16)}</a>` : ''}
          <span class="muted">المتطلب السابق · ${requires.length ? requires.map(item => `<a href="${href('stage', item.id)}">${bdi(item.title)}</a>`).join('، ') : 'خبرة في لغة برمجة واحدة'}</span></div></div>
        <section><div class="section-title"><h2>دروس المرحلة</h2></div>${lessonRows(rows, 'دروس هذه المرحلة قيد الإعداد.', null, true)}</section>
        <nav class="pager" aria-label="التنقل بين المراحل">${previous ? `<a href="${href('stage', previous.id)}"><small>${icon('back', 14)} المرحلة السابقة</small><strong>${bdi(previous.title)}</strong></a>` : ''}
          ${next ? `<a class="next" href="${href('stage', next.id)}"><small>المرحلة التالية ${icon('forward', 14)}</small><strong>${bdi(next.title)}</strong></a>` : ''}</nav></div>`;
    },

    lesson({ id, sub }) {
      const lesson = byId.get(id);
      if (!lesson) return notFound();
      const index = position.get(id);
      const stage = stageById.get(lesson.stage);
      const level = levelById.get(stage.level);
      const stageLessons = lessonsOf(stage);
      const [previous, next] = [lessons[index - 1], lessons[index + 1]].map(other => other && levelById.get(stageById.get(other.stage).level).kind === level.kind ? other : null);
      const requires = lesson.prerequisites.map(key => byId.get(key)).filter(Boolean);
      const now = Date.now();
      const data = state.lessons[id] ??= { status: 'in-progress', started: now };
      if (data.status === 'not-started') { data.status = 'in-progress'; data.started = now; }
      data.visited = now;
      state.last = id;
      persist();

      const choices = lesson.quiz ?? [
        { label: 'ما نتيجة تشغيل العينة كما هي؟', good: lesson.output, wrong: ['خطأ عند تحميل الملف', 'لا توجد مخرجات'] },
        { label: 'ما القرار الذي يحقق هدف الدرس؟', good: lesson.objective, wrong: ['تأجيل تحديد شروط النجاح حتى التشغيل الفعلي', 'الحكم على النجاح من بدء العملية فقط'] },
        { label: lesson.question, good: lesson.answer, wrong: ['نعتمد على المدخلات كما وصلت من المصدر دائماً', 'نفوّض قرار التطبيق إلى المخرجات المطبوعة'] },
      ];
      const sections = [['concept', 'المفهوم', 'bulb'], ['why', 'حالة الاستخدام', 'target'], ['lab', 'التطبيق العملي', 'terminal'], ['practice', 'أفضل الممارسات', 'shield'],
        ...(lesson.mistake ? [['diagnostics', 'تشخيص الأخطاء', 'alert']] : []),
        ['exercises', 'التمارين', 'edit'], ['quiz', 'الاختبار', 'question'], ['interview', 'سؤال المقابلة', 'chat'], ['summary', 'الملخص', 'flag']];
      const heading = key => { const [, title, glyph] = sections.find(item => item[0] === key); return `<h2>${icon(glyph, 20)}${title}</h2>`; };
      const grades = ['أساسي', 'متوسط', 'متقدم'];
      const stack = stackOf(lesson);
      const companions = lesson.companion_files ?? [];
      const companionList = `<div class="files">${companions.map(file => fileButton(file.path, file.label)).join('')}</div>`;
      const setupLesson = byId.get('laravel-ai-lab-setup');
      const liveGuide = byId.get('llm-first-live-call');
      const labSteps = [
        ...(stack === 'laravel' ? [
          `<p>تعمل داخل تطبيق Laravel المخصص للمختبر${setupLesson && setupLesson !== lesson ? `، وهو التطبيق الذي جهّزته في درس <a href="${href('lesson', setupLesson.id)}">${bdi(setupLesson.title)}</a>` : ''}. يُحفظ كل ملف في مساره داخل التطبيق.</p>`,
          companions.length ? `<p>احفظ الملفات المرافقة في المسارات المعروضة.</p>${companionList}` : '',
        ] : [
          `<p>أنشئ مجلداً مستقلاً للعمل واحفظ فيه ملف المثال باسم <code>${esc(lesson.filename)}</code>.${stack === 'php' ? ' تحتاج PHP 8.2 أو أحدث.' : ''}</p>`,
          lesson.requirements ? `<p>احفظ ملف التبعيات بجانبه، ثم ثبّت الحزم داخل بيئة افتراضية.</p><div class="files">${fileButton(lesson.requirements, 'requirements.txt')}</div>
            ${codeBlock('python3 -m venv .venv\nsource .venv/bin/activate\npython3 -m pip install -r requirements.txt', { label: 'shell', kind: 'term' })}` : '',
          companions.length ? `<p>احفظ الملفات المرافقة وفق المسارات المعروضة داخل مجلد المثال.</p>${companionList}` : '',
        ]),
        lesson.required_env ? `<p>هذا المثال يتصل بقاعدة مختبر. اضبط متغير البيئة <code>${esc(lesson.required_env)}</code> قبل التشغيل.</p>` : '',
        `<p>اقرأ الملف وحدّد المدخلات المتوقعة قبل التشغيل.</p>${codeBlock(lesson.code, { label: lesson.filename, kind: codeKind(lesson.filename), save: 'lesson:' + id })}
          ${lesson.walkthrough ? `<div class="walk"><h3>شرح الكود</h3><ul>${lesson.walkthrough.map(item => `<li>${rich(item)}</li>`).join('')}</ul></div>` : ''}`,
        `<p>شغّل الأمر من ${stack === 'laravel' ? 'جذر التطبيق' : 'مجلد المثال'}.</p>${codeBlock(lesson.command, { label: 'shell', kind: 'term' })}`,
        `<p>${lesson.match === 'contains' ? 'تأكد من ظهور هذه السطور ضمن ما تطبعه الطرفية.' : 'قارن ما ظهر في الطرفية بالخرج المتوقع.'}</p>${codeBlock(lesson.output, { label: 'الخرج المتوقع', kind: 'out' })}`,
        lesson.live ? `<p>ما شغّلته حتى الآن يعالج رداً مسجَّلاً دون شبكة. لإرسال طلب حقيقي اضبط متغيرات مزوّدك ثم شغّل الوضع الحي. سيختلف نص الإجابة من تشغيل إلى آخر.</p>
          ${codeBlock([...lesson.live.env.map(name => `export ${name}="${ENV_HINTS[name] ?? 'value'}"`), lesson.live.command].join('\n'), { label: 'shell', kind: 'term' })}
          <p class="muted">القيم المعروضة أمثلة، ضع مكانها قيم مزوّدك.${liveGuide && liveGuide !== lesson ? ` شرح هذه المتغيرات في درس <a href="${href('lesson', liveGuide.id)}">${bdi(liveGuide.title)}</a>.` : ''}</p>` : '',
      ].filter(Boolean);

      main.innerHTML = `<div class="page"><div class="lesson"><div class="block" style="gap:2rem">
        <header class="lesson-head"><nav class="crumbs" aria-label="المسار"><a href="#/">الرئيسية</a>/<a href="${href('stage', stage.id)}">${bdi(stage.title)}</a>/<span>الدرس ${numberOf.get(id)} من ${stageLessons.length}</span></nav>
          <h1>${bdi(lesson.title)}</h1><p class="lead">${rich(lesson.objective)}</p>
          <div class="meta"><span id="status-chip">${statusChip(lesson)}</span>${stackChip(stack)}<span>${icon('clock', 15)} ${lesson.minutes ? lesson.minutes + ' دقيقة تقريباً' : '20–35 دقيقة'}</span>
          <span>المتطلب السابق · ${requires.length ? requires.map(item => `<a href="${href('lesson', item.id)}">${bdi(item.title)}</a>`).join('، ') : 'خبرة في لغة برمجة واحدة'}</span></div></header>
        <article class="article">
          <section id="sec-concept">${heading('concept')}${prose(lesson.concept)}
            ${lesson.bridge ? `<div class="callout is-bridge"><h3>${icon('link', 16)} للقادم من PHP و Laravel</h3>${prose(lesson.bridge)}</div>` : ''}</section>
          <section id="sec-why">${heading('why')}${prose(lesson.use)}</section>
          <section id="sec-lab">${heading('lab')}<ol class="steps">${labSteps.map(step => `<li><div>${step}</div></li>`).join('')}</ol></section>
          <section id="sec-practice">${heading('practice')}<div class="callout">${prose(lesson.practice)}</div></section>
          ${lesson.mistake ? `<section id="sec-diagnostics">${heading('diagnostics')}
            <div class="callout is-warm"><h3>${icon('alert', 16)} الخطأ الشائع</h3>${prose(lesson.mistake)}</div>
            <div class="callout"><h3>${icon('check', 16)} مقارنة الحلول</h3>${prose(lesson.comparison)}</div></section>` : ''}
          <section id="sec-exercises">${heading('exercises')}${lesson.exercises.map((exercise, i) => `<div class="exercise"><div class="exercise-top"><span class="chip ${i === 2 ? 'warm' : i === 1 ? 'in-progress' : ''}">${grades[i]}</span>
            <label class="check"><input type="checkbox" data-exercise="${esc(exercise.id)}"${data.exercises?.includes(exercise.id) ? ' checked' : ''}> سجّلت محاولتي</label></div>
            ${prose(exercise.prompt)}${lesson.solutions ? `<details class="fold"><summary>حل التمرين</summary><div>${paragraphs(lesson.solutions[i], '')}</div></details>` : ''}</div>`).join('')}
            ${lesson.solutions ? '' : `<details class="fold"><summary>الحل المقترح</summary><div>${paragraphs(lesson.solution, '')}</div></details>`}</section>
          <section id="sec-quiz">${heading('quiz')}<form class="quiz" id="quiz-form">${choices.map((item, q) => {
            const answers = [...item.wrong];
            answers.splice((index + q) % 3, 0, item.good);
            return `<fieldset class="question" data-question="${q}"><legend>${q + 1}. ${rich(item.label)}</legend>${answers.map((answer, a) =>
              `<label class="option"><input required type="radio" name="q${q}" id="q${q}-${a}" value="${esc(answer)}"><span>${rich(answer)}</span></label>`).join('')}</fieldset>`;
          }).join('')}
            <div class="actions"><button class="btn btn-primary">احسب النتيجة</button><button class="btn" type="reset">محاولة جديدة</button>
            <span id="score" class="score" aria-live="polite">${data.quiz === undefined ? '' : 'آخر نتيجة محفوظة · ' + data.quiz + '٪'}</span></div></form></section>
          <section id="sec-interview">${heading('interview')}<details class="fold"><summary>${rich(lesson.question)}</summary><div>${prose(lesson.answer)}</div></details></section>
          <section id="sec-summary">${heading('summary')}
            ${lesson.takeaways ? `<ul class="takeaways">${lesson.takeaways.map(item => `<li>${rich(item)}</li>`).join('')}</ul>` : `<p class="prose">${rich(lesson.objective)}</p>`}
            ${lesson.terms ? `<h3>مصطلحات الدرس</h3><dl class="terms">${lesson.terms.map(item => `<div><dt>${bdi(item.term)}</dt><dd>${rich(item.definition)}</dd></div>`).join('')}</dl>` : ''}
            <div class="actions"><a class="btn" href="${esc(lesson.reference)}" target="_blank" rel="noopener">${icon('external', 16)} المرجع الرسمي</a></div></section>
        </article>
        <section class="panel" aria-labelledby="tracker-title"><h2 id="tracker-title">متابعة الدرس</h2><div class="tracker">
          <label class="field"><span>الحالة</span><select id="lesson-status">${Object.entries(STATUSES).map(([key, title]) => `<option value="${key}"${key === data.status ? ' selected' : ''}>${title}</option>`).join('')}</select></label>
          <label class="field"><span>تقييم الفهم (يحدد موعد المراجعة)</span><select id="confidence"><option value="">اختر</option>${['لم أفهم', 'فهم جزئي', 'فهم جيد', 'أتقنت الدرس'].map((value, i) =>
            `<option value="${i}"${data.confidence === i ? ' selected' : ''}>${value}</option>`).join('')}</select></label>
          <label class="field wide"><span>ملاحظات شخصية</span><textarea id="note" placeholder="اكتب ما تريد تذكّره من هذا الدرس">${esc(data.note)}</textarea></label>
          <div class="actions wide"><button id="complete" class="btn btn-primary" type="button">${icon('check', 16)} إكمال الدرس</button><button id="save-note" class="btn" type="button">حفظ الملاحظة</button>
          <label class="check"><input type="checkbox" id="bookmark"${data.bookmark ? ' checked' : ''}> إضافة إلى المحفوظات</label><span id="due-date" class="muted">${data.due ? 'المراجعة التالية · ' + formatDate(data.due) : ''}</span></div></div></section>
        <nav class="pager" aria-label="التنقل بين الدروس">${previous ? `<a href="${href('lesson', previous.id)}"><small>${icon('back', 14)} الدرس السابق</small><strong>${bdi(previous.title)}</strong></a>` : ''}
          ${next ? `<a class="next" href="${href('lesson', next.id)}"><small>الدرس التالي ${icon('forward', 14)}</small><strong>${bdi(next.title)}</strong></a>` : ''}</nav>
        </div><nav class="toc" aria-label="فهرس الدرس"><strong>في هذا الدرس</strong>${sections.map(([key, title]) => `<a href="${href('lesson', id, key)}" data-toc="${key}">${title}</a>`).join('')}</nav></div></div>`;

      const showDue = () => { $('#due-date').textContent = data.due ? 'المراجعة التالية · ' + formatDate(data.due) : ''; };
      function changeStatus(value) {
        data.status = value;
        if (isDone(data)) {
          data.finished ??= Date.now();
          if (!data.due) scheduleReview(data, data.confidence ?? 0);
        } else {
          delete data.finished;
        }
        $('#lesson-status').value = value;
        $('#status-chip').innerHTML = statusChip(lesson);
        showDue();
        persist('حُفظت حالة الدرس.');
      }
      $('#complete').onclick = () => changeStatus('completed');
      $('#lesson-status').onchange = event => changeStatus(event.target.value);
      $('#bookmark').onchange = event => { data.bookmark = event.target.checked; persist(data.bookmark ? 'أضيف الدرس إلى المحفوظات.' : 'أزيل الدرس من المحفوظات.'); };
      $('#save-note').onclick = () => { data.note = $('#note').value; persist('حُفظت الملاحظة.'); };
      $('#confidence').onchange = event => {
        if (!event.target.value) return;
        scheduleReview(data, Number(event.target.value));
        showDue();
        persist('حُفظ موعد المراجعة.');
      };
      $$('[data-exercise]', main).forEach(input => {
        input.onchange = () => {
          const attempts = new Set(data.exercises);
          if (input.checked) attempts.add(input.dataset.exercise);
          else attempts.delete(input.dataset.exercise);
          data.exercises = [...attempts];
          persist();
        };
      });
      const form = $('#quiz-form');
      const clearMarks = () => {
        $$('.option', form).forEach(node => node.classList.remove('is-right', 'is-wrong'));
        $$('.explain', form).forEach(node => node.remove());
      };
      form.onsubmit = event => {
        event.preventDefault();
        clearMarks();
        const answers = new FormData(form);
        let correct = 0;
        choices.forEach((item, q) => {
          const picked = answers.get('q' + q);
          const right = picked === item.good;
          if (right) correct++;
          const box = $(`[data-question="${q}"]`, form);
          $$('.option', box).forEach(option => {
            const value = $('input', option).value;
            if (value === item.good) option.classList.add('is-right');
            else if (value === picked) option.classList.add('is-wrong');
          });
          box.insertAdjacentHTML('beforeend', `<p class="explain"><strong>${right ? 'صحيح' : 'راجع الإجابة'}</strong> · ${rich(item.explanation ?? item.good)}</p>`);
        });
        data.quiz = Math.round(correct / choices.length * 100);
        const score = $('#score');
        score.textContent = `النتيجة · ${data.quiz}٪ (${correct} من ${choices.length})`;
        score.className = 'score ' + (data.quiz >= 67 ? 'is-good' : 'is-low');
        persist();
      };
      form.onreset = () => { clearMarks(); $('#score').textContent = 'اختر إجابات المحاولة الجديدة.'; $('#score').className = 'score'; };

      const spy = new IntersectionObserver(entries => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue;
          const key = entry.target.id.slice(4);
          $$('[data-toc]', main).forEach(link => link.classList.toggle('is-active', link.dataset.toc === key));
        }
      }, { rootMargin: '-15% 0px -70% 0px' });
      $$('.article > section', main).forEach(node => spy.observe(node));
      cleanup = () => spy.disconnect();
      if (sub) scrollToSection(sub);
    },

    projects() {
      const groups = [['python', 'مشاريع Python'], ['laravel', 'مشاريع Laravel'], ['php', 'مشاريع PHP']]
        .map(([key, title]) => [title, projects.filter(item => projectStack(item) === key)]).filter(([, rows]) => rows.length);
      main.innerHTML = `<div class="page">${pageHead('المشاريع', 'مشاريع تطبيقية ببيانات اصطناعية. كل خطوة مرتبطة بدرس، ومعها ملفات مرجعية واختبارات تشغّلها محلياً.')}
        ${groups.map(([title, rows]) => `<section><div class="section-title"><h2>${title}</h2><span class="muted num">${rows.length}</span></div><div class="grid">${rows.map(projectCard).join('')}</div></section>`).join('')}</div>`;
    },

    project({ id }) {
      const project = projectById.get(id);
      if (!project) return notFound();
      const stack = projectStack(project);
      const starter = [project.sample && fileButton(project.sample, 'بيانات اصطناعية'), project.starter && fileButton(project.starter, 'ملف البداية')].filter(Boolean);
      const reference = [project.implementation && fileButton(project.implementation, 'التطبيق المرجعي'), project.tests && fileButton(project.tests, 'اختبارات ' + STACKS[stack]),
        ...(project.files ?? []).map(file => fileButton(file.path, file.label))].filter(Boolean);
      main.innerHTML = `<div class="page"><nav class="crumbs" aria-label="المسار"><a href="#/">الرئيسية</a>/<a href="${href('projects')}">المشاريع</a></nav>
        ${pageHead(bdi(project.title), rich(project.description), `${STACKS[stack]} · ${project.milestones.length} خطوات`)}
        ${project.brief ? `<section class="panel"><h2>ما ستبنيه</h2>${prose(project.brief)}</section>` : ''}
        ${reference.length ? `<section class="panel"><h2>${esc(project.milestone_label ?? 'ملفات التطبيق')}</h2>${starter.length ? `<div class="files">${starter.join('')}</div>` : ''}
          ${project.command ? codeBlock(project.command, { label: 'shell', kind: 'term' }) : ''}
          <details class="fold"><summary>المرجع والاختبارات بعد المحاولة</summary><div><div class="files">${reference.join('')}</div>
          ${project.test_command ? codeBlock(project.test_command, { label: 'shell', kind: 'term' }) : ''}</div></details></section>` : ''}
        <section><div class="section-title"><h2>خطوات المشروع</h2></div><ol class="milestones">${project.milestones.map(item => {
          const lesson = byId.get(item.lesson);
          return `<li class="milestone"><div>${prose(item.task)}
            ${lesson ? `<p class="muted">الدرس المرتبط · <a href="${href('lesson', lesson.id)}">${bdi(lesson.title)}</a> ${statusChip(lesson)}</p>` : ''}
            ${item.files ? `<div class="files">${item.files.map(file => fileButton(file.url, file.label)).join('')}</div>` : ''}
            ${item.command ? codeBlock(item.command, { label: 'shell', kind: 'term' }) : ''}</div></li>`;
        }).join('')}</ol></section>
        <div class="panel"><label class="check"><input id="project-complete" type="checkbox"${state.projects[id] ? ' checked' : ''}> أكملت خطوات المشروع</label></div></div>`;
      $('#project-complete').onchange = event => { state.projects[id] = event.target.checked; persist('حُفظت حالة المشروع.'); };
    },

    dashboard() {
      const scores = Object.values(state.lessons).flatMap(item => item.quiz === undefined ? [] : [item.quiz]);
      const minutes = Object.values(state.activity).reduce((sum, value) => sum + value, 0);
      const days = Array.from({ length: 28 }, (_, i) => {
        const stamp = new Date();
        stamp.setDate(stamp.getDate() - (27 - i));
        return dayKey(stamp);
      });
      let streak = 0;
      for (const date of [...days].reverse()) {
        if (!state.activity[date] && date === days.at(-1)) continue;
        if (!state.activity[date]) break;
        streak++;
      }
      const week = days.slice(-7);
      const weekMinutes = week.reduce((sum, date) => sum + (state.activity[date] ?? 0), 0);
      const weekLessons = lessons.filter(item => state.lessons[item.id]?.finished && week.includes(dayKey(new Date(state.lessons[item.id].finished)))).length;
      const due = dueLessons().length;
      const resume = resumeLesson();
      const level = value => !value ? '' : value < 15 ? 'l1' : value < 45 ? 'l2' : 'l3';
      const goal = (label, value, target) => `<div class="goal"><div><span>${label}</span>${frac(value, target)}</div>${bar(Math.min(value, target), target, label)}</div>`;
      main.innerHTML = `<div class="page">${pageHead('لوحة التقدم', 'تُحفظ هذه الأرقام في متصفحك على هذا الجهاز.')}
        <section class="stats">${stat(`<span dir="ltr">${doneCount(lessons)}<small class="muted"> / ${lessons.length}</small></span>`, 'الدروس المكتملة')}${stat(minutes, 'دقيقة دراسة تقريباً')}${stat(streak, 'أيام متتالية')}
          ${stat(scores.length ? Math.round(scores.reduce((sum, value) => sum + value, 0) / scores.length) + '٪' : '—', 'متوسط الاختبارات')}${stat(Object.values(state.projects).filter(Boolean).length, 'مشاريع مكتملة')}${stat(due, 'مراجعات مستحقة', due ? 'is-warm' : '')}</section>
        <section class="panel"><h2>تابع التعلّم</h2>${lessonRows([resume, ...(nextLesson() === resume ? [] : [nextLesson()])])}
          ${due ? `<a class="btn" href="${href('review')}">${icon('refresh', 16)} لديك ${due} مراجعة مستحقة</a>` : ''}</section>
        <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,22rem),1fr))">
          <section class="panel"><h2>نشاط آخر 28 يوماً</h2><div class="heat">${days.map(date => `<span class="${level(state.activity[date])}" title="${date} · ${state.activity[date] ?? 0} دقيقة">${Number(date.slice(-2))}</span>`).join('')}</div>
            <p class="muted">يُحتسب الوقت أثناء فتح صفحة الدرس فقط.</p></section>
          <section class="panel"><h2>هدف هذا الأسبوع</h2>${goal('الدروس', weekLessons, state.goals.lessons)}${goal('الدقائق', weekMinutes, state.goals.minutes)}
            <a href="${href('settings')}">تعديل الأهداف</a></section></div>
        <section class="panel"><h2>التقدم حسب المرحلة</h2><div>${stages.map(stage => {
          const rows = lessonsOf(stage);
          const done = doneCount(rows);
          return `<a class="skill" href="${href('stage', stage.id)}"><span><span class="num muted">${pad(stage.number)}</span> ${bdi(stage.title)}</span>${bar(done, rows.length, stage.title)}<span class="num muted">${done}/${rows.length}</span></a>`;
        }).join('')}</div></section></div>`;
    },

    review() {
      const due = dueLessons();
      const results = lessons.filter(item => Number.isInteger(state.lessons[item.id]?.quiz));
      const week = lessons.filter(item => {
        const finish = state.lessons[item.id]?.finished;
        return finish && Date.now() - finish < 7 * 86400000;
      });
      const retry = results.filter(item => state.lessons[item.id].quiz < 67);
      const openProjects = projects.filter(item => state.projects[item.id] === false);
      main.innerHTML = `<div class="page">${pageHead('المراجعة والتقييم', 'بعد كل درس قيّم فهمك. تعود الدروس إلى هذه الصفحة بعد يوم أو 3 أو 7 أو 14 يوماً بحسب تقييمك.')}
        <section id="due"><div class="section-title"><h2>المراجعات المستحقة</h2><span class="chip ${due.length ? 'warm' : ''} num">${due.length}</span></div>
          ${lessonRows(due, 'لا مراجعات مستحقة الآن.', row => state.lessons[row.id]?.due ? 'استحقت في ' + formatDate(state.lessons[row.id].due) : 'وسمتها بأنها تحتاج مراجعة')}</section>
        <section id="quiz-results"><div class="section-title"><h2>نتائج الاختبارات</h2></div>${lessonRows(results, 'لم تحلّ أي اختبار بعد.', row => 'آخر نتيجة · ' + state.lessons[row.id].quiz + '٪')}</section>
        <section id="week-review" class="panel"><h2>مراجعة آخر سبعة أيام</h2>
          <h3>الدروس المكتملة</h3>${lessonRows(week, 'لم تكمل دروساً هذا الأسبوع.')}
          <h3>اختبارات تحتاج إعادة محاولة</h3>${lessonRows(retry, 'لا اختبارات دون 67٪.', row => 'آخر نتيجة · ' + state.lessons[row.id].quiz + '٪')}
          <h3>مشاريع سجّلتها كغير مكتملة</h3>${openProjects.length ? `<div class="grid">${openProjects.map(projectCard).join('')}</div>` : empty('لا مشاريع معلّقة.')}
          <h3>أهداف الأسبوع القادم</h3><p>${state.goals.lessons} درس · ${state.goals.minutes} دقيقة · <a href="${href('settings')}">تعديل الأهداف</a></p></section></div>`;
    },

    glossary() {
      // The first lesson that defines a term owns its entry.
      const entries = new Map();
      for (const lesson of lessons) {
        for (const item of lesson.terms ?? []) {
          const key = item.term.toLowerCase();
          if (!entries.has(key)) entries.set(key, { ...item, lesson });
        }
      }
      const sorted = [...entries.values()].sort((a, b) => a.term.localeCompare(b.term, 'en', { sensitivity: 'base' }));
      main.innerHTML = `<div class="page">${pageHead('المصطلحات', 'تعريف كل مصطلح كما ورد في الدرس الذي قدّمه أول مرة، مرتبة أبجدياً.')}
        <div class="toolbar"><label class="field"><span>تصفية بالنص</span><input type="search" id="filter-text" placeholder="اكتب مصطلحاً أو كلمة من تعريفه"></label>
        <label class="field"><span>المرحلة</span><select id="filter-stage"><option value="">كل المراحل</option>${stages.map(stage => `<option value="${esc(stage.id)}">${pad(stage.number)} · ${esc(stage.title)}</option>`).join('')}</select></label></div>
        <div id="catalog" aria-live="polite"></div></div>`;
      const draw = () => {
        const term = $('#filter-text').value.trim().toLowerCase();
        const only = $('#filter-stage').value;
        const rows = sorted.filter(item => (!only || item.lesson.stage === only) && (!term || (item.term + ' ' + item.definition).toLowerCase().includes(term)));
        $('#catalog').innerHTML = rows.length ? `<p class="muted"><span class="num">${rows.length}</span> مصطلح</p><dl class="terms is-wide">${rows.map(item =>
          `<div><dt>${bdi(item.term)}</dt><dd>${rich(item.definition)} <a class="term-source" href="${href('lesson', item.lesson.id, 'summary')}">${bdi(item.lesson.title)}</a></dd></div>`).join('')}</dl>`
          : empty(sorted.length ? 'لا مصطلحات تطابق التصفية.' : 'لم تُضف مصطلحات بعد.');
      };
      $('#filter-text').oninput = draw;
      $('#filter-stage').onchange = draw;
      draw();
    },
    interview: () => catalog('أسئلة المقابلات', 'سؤال لكل درس. حاول الإجابة بصوتك أولاً ثم افتح الإجابة المقترحة.',
      lesson => lesson.question + ' ' + lesson.answer, (text, lesson) => `<details class="fold"><summary>${rich(lesson.question)}</summary><div>${paragraphs(lesson.answer, '')}</div></details>`),
    practices: () => catalog('أفضل الممارسات', 'قرارات هندسية عملية مستخلصة من كل درس.',
      lesson => lesson.practice, text => paragraphs(text, '')),
    resources: () => catalog('المصادر الرسمية', 'التوثيق الرسمي الذي استند إليه كل درس.',
      lesson => lesson.reference, (text, lesson) => `<p><a href="${esc(lesson.reference)}" target="_blank" rel="noopener" dir="ltr">${esc(new URL(lesson.reference).hostname)}</a></p>
        <div class="card-foot"><a class="btn btn-small" href="${esc(lesson.reference)}" target="_blank" rel="noopener">${icon('external', 14)} افتح المرجع</a></div>`),

    playground() {
      const selected = byId.get(route.id) ?? resumeLesson();
      main.innerHTML = `<div class="page">${pageHead('مختبر الأكواد', 'تصفّح أمثلة الدروس كلها. نزّل الملف أو انسخه ثم شغّله على جهازك بالأمر المعروض تحته.')}
        <label class="field"><span>اختر مثالاً</span><select id="example-choice">${stages.filter(stage => lessonsOf(stage).length).map(stage => `<optgroup label="${pad(stage.number)} · ${esc(stage.title)}">${lessonsOf(stage).map(item =>
          `<option value="${esc(item.id)}"${item === selected ? ' selected' : ''}>${esc(item.title)}</option>`).join('')}</optgroup>`).join('')}</select></label>
        <div id="example-view" class="block"></div></div>`;
      const show = () => {
        const item = byId.get($('#example-choice').value);
        const extra = [...(item.requirements ? [fileButton(item.requirements, 'requirements.txt')] : []), ...(item.companion_files ?? []).map(file => fileButton(file.path, file.label))];
        $('#example-view').innerHTML = `<p class="muted">${stackChip(stackOf(item))} ${rich(item.objective)} · <a href="${href('lesson', item.id)}">افتح الدرس</a></p>
          ${extra.length ? `<div class="files">${extra.join('')}</div>` : ''}
          ${codeBlock(item.code, { label: item.filename, kind: codeKind(item.filename), save: 'lesson:' + item.id })}
          ${codeBlock(item.command, { label: 'shell', kind: 'term' })}${codeBlock(item.output, { label: 'الخرج المتوقع', kind: 'out' })}`;
      };
      $('#example-choice').onchange = show;
      show();
    },

    bookmarks() {
      const rows = lessons.filter(item => state.lessons[item.id]?.bookmark);
      main.innerHTML = `<div class="page">${pageHead('المحفوظات', 'الدروس التي أضفتها للعودة إليها لاحقاً.')}${lessonRows(rows, 'لم تحفظ أي درس بعد. فعّل «إضافة إلى المحفوظات» أسفل أي درس.')}</div>`;
    },

    notes() {
      const rows = lessons.filter(item => state.lessons[item.id]?.note);
      main.innerHTML = `<div class="page">${pageHead('الملاحظات', 'ملاحظاتك الشخصية على الدروس.')}
        ${rows.length ? `<div class="grid">${rows.map(item => `<div class="card"><h3><a href="${href('lesson', item.id)}">${bdi(item.title)}</a></h3><p style="white-space:pre-wrap">${esc(state.lessons[item.id].note)}</p></div>`).join('')}</div>`
          : empty('لا ملاحظات بعد. اكتب ملاحظتك في قسم «متابعة الدرس» أسفل أي درس.')}</div>`;
    },

    settings() {
      main.innerHTML = `<div class="page">${pageHead('الإعدادات', 'تحفظ الأكاديمية بيانات دراستك في متصفح هذا الجهاز فقط، ولا ترسلها إلى أي خادم.')}
        <section class="panel"><h2>المظهر</h2><label class="field" style="max-inline-size:20rem"><span>نمط الألوان</span><select id="theme-choice">
          ${[['auto', 'حسب إعداد النظام'], ['light', 'فاتح'], ['dark', 'داكن']].map(([key, title]) => `<option value="${key}"${state.theme === key ? ' selected' : ''}>${title}</option>`).join('')}</select></label></section>
        <section class="panel"><h2>الهدف الأسبوعي</h2><form id="goals" class="tracker" style="max-inline-size:36rem">
          <label class="field"><span>دروس أسبوعياً</span><input id="goal-lessons" name="lessons" type="number" min="0" max="200" value="${state.goals.lessons}" required></label>
          <label class="field"><span>دقائق أسبوعياً</span><input id="goal-minutes" name="minutes" type="number" min="0" max="10080" value="${state.goals.minutes}" required></label>
          <div class="wide"><button class="btn btn-primary">حفظ الهدف</button></div></form></section>
        <section class="panel"><h2>النسخ الاحتياطي</h2><p class="muted">صدّر تقدمك إلى ملف JSON لنقله إلى متصفح أو جهاز آخر.</p>
          <div class="actions"><button id="export" class="btn" type="button">${icon('download', 16)} تصدير JSON</button>
          <label class="btn" for="import">استيراد نسخة</label><input class="sr" type="file" id="import" accept=".json,application/json">
          <button id="reset" class="btn" type="button" style="color:var(--bad)">إعادة ضبط بيانات الدراسة</button></div></section></div>`;
      $('#theme-choice').onchange = event => { state.theme = event.target.value; applyTheme(); persist('حُفظ المظهر.'); };
      $('#goals').onsubmit = event => {
        event.preventDefault();
        state.goals = Object.fromEntries([...new FormData(event.currentTarget)].map(([key, value]) => [key, Number(value)]));
        persist('حُفظ الهدف.');
      };
      $('#export').onclick = () => download('academy-progress.json', JSON.stringify(state, null, 2), 'application/json');
      $('#import').onchange = async event => {
        const input = event.target;
        try {
          const data = JSON.parse(await input.files[0].text());
          if (!validState(data)) throw new Error('Invalid progress');
          if (confirm('استبدال بيانات الدراسة بالنسخة المستوردة؟')) {
            state = data;
            applyTheme();
            persist('استُوردت النسخة.');
            render();
          }
        } catch { toast('تعذّر استيراد الملف. تحقق من أنه نسخة مصدّرة من الأكاديمية.'); }
        finally { input.value = ''; }
      };
      $('#reset').onclick = () => {
        if (!confirm('حذف جميع بيانات الدراسة المحفوظة في هذا المتصفح؟')) return;
        try { localStorage.removeItem(KEY); } catch { /* Nothing stored. */ }
        state = emptyState();
        applyTheme();
        renderChrome();
        render();
        toast('أُعيد ضبط بيانات الدراسة.');
      };
    },
  };

  // Reference pages share one layout: a text filter, a stage filter, and cards grouped by stage.
  function catalog(title, lead, textOf, bodyOf) {
    main.innerHTML = `<div class="page">${pageHead(title, lead)}
      <div class="toolbar"><label class="field"><span>تصفية بالنص</span><input type="search" id="filter-text" placeholder="اكتب كلمة بالعربية أو الإنجليزية"></label>
      <label class="field"><span>المرحلة</span><select id="filter-stage"><option value="">كل المراحل</option>${stages.map(stage => `<option value="${esc(stage.id)}">${pad(stage.number)} · ${esc(stage.title)}</option>`).join('')}</select></label></div>
      <div id="catalog" class="block" style="gap:2rem" aria-live="polite"></div></div>`;
    const draw = () => {
      const term = $('#filter-text').value.trim().toLowerCase();
      const only = $('#filter-stage').value;
      const groups = stages.filter(stage => !only || stage.id === only).map(stage => {
        const rows = lessonsOf(stage).filter(lesson => !term || (lesson.title + ' ' + textOf(lesson)).toLowerCase().includes(term));
        return rows.length ? `<section><div class="section-title"><h2><span class="stage-no">${pad(stage.number)}</span> ${bdi(stage.title)}</h2><span class="muted num">${rows.length}</span></div>
          <div class="grid">${rows.map(lesson => `<div class="card"><h3><a href="${href('lesson', lesson.id)}">${bdi(lesson.title)}</a></h3>${bodyOf(textOf(lesson), lesson)}</div>`).join('')}</div></section>` : '';
      }).join('');
      $('#catalog').innerHTML = groups || empty('لا عناصر تطابق التصفية.');
    };
    $('#filter-text').oninput = draw;
    $('#filter-stage').onchange = draw;
    draw();
  }
  function notFound() {
    main.innerHTML = `<div class="page">${pageHead('الصفحة غير موجودة', 'الرابط الذي فتحته لا يطابق درساً أو صفحة في الأكاديمية.')}
      <div class="actions"><a class="btn btn-primary" href="#/">العودة إلى الرئيسية</a><a class="btn" href="${href('roadmap')}">خريطة التعلم</a></div></div>`;
    return 'الصفحة غير موجودة';
  }

  /* ---------- Router ---------- */
  let cleanup = null;
  function parseRoute() {
    let parts;
    try { parts = location.hash.replace(/^#\/?/, '').split('/').filter(Boolean).map(decodeURIComponent); }
    catch { parts = ['missing']; }
    return { name: parts[0] ?? 'home', id: parts[1], sub: parts[2] };
  }
  function scrollToSection(key) {
    requestAnimationFrame(() => document.getElementById('sec-' + key)?.scrollIntoView({ block: 'start' }));
  }
  function render() {
    const target = parseRoute();
    const sameLesson = target.name === 'lesson' && route.name === 'lesson' && target.id === route.id && $('#quiz-form');
    route = target;
    if (sameLesson) {
      if (route.sub) scrollToSection(route.sub);
      return;
    }
    cleanup?.();
    cleanup = null;
    closeNav();
    const lessonStage = route.name === 'lesson' ? byId.get(route.id)?.stage : route.name === 'stage' ? route.id : null;
    if (lessonStage) openStages.add(lessonStage);
    const view = Object.hasOwn(views, route.name) ? views[route.name] : notFound;
    const fallback = view(route);
    const title = fallback ?? (route.name === 'lesson' ? byId.get(route.id).title
      : route.name === 'stage' ? stageById.get(route.id).title
        : route.name === 'project' ? projectById.get(route.id).title
          : route.name === 'home' ? '' : TITLES[route.name]);
    document.title = (title ? title + ' · ' : '') + 'Applied AI Engineering Academy';
    renderChrome();
    if (!(route.name === 'lesson' && route.sub)) scrollTo(0, 0);
    $('#nav [aria-current="page"]')?.scrollIntoView({ block: 'nearest' });
  }
  addEventListener('hashchange', () => { render(); main.focus({ preventScroll: true }); });

  /* ---------- Study time ---------- */
  let visibleSeconds = 0;
  setInterval(() => {
    if (route.name !== 'lesson' || document.visibilityState !== 'visible') return;
    const data = state.lessons[route.id];
    if (!data || ++visibleSeconds < 60) return;
    visibleSeconds = 0;
    const today = dayKey(new Date());
    data.minutes = (data.minutes ?? 0) + 1;
    state.activity[today] = (state.activity[today] ?? 0) + 1;
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch { /* Reported on the next explicit save. */ }
  }, 1000);

  /* ---------- Files: view, copy, download ---------- */
  function download(name, content, type = 'text/plain;charset=utf-8') {
    const url = URL.createObjectURL(content instanceof Blob ? content : new Blob([content], { type }));
    const anchor = Object.assign(document.createElement('a'), { href: url, download: name });
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function fileBlob(path) {
    const entry = files[path];
    if (entry.text !== undefined) return new Blob([entry.text], { type: 'text/plain;charset=utf-8' });
    const bytes = Uint8Array.from(atob(entry.base64), ch => ch.charCodeAt(0));
    return new Blob([bytes], { type: path.endsWith('.pdf') ? 'application/pdf' : 'application/octet-stream' });
  }
  const fileDialog = $('#file-dialog');
  function openFile(path) {
    const entry = files[path];
    if (!entry) { toast('الملف غير متاح في هذه النسخة.'); return; }
    const name = path.split('/').pop();
    $('#file-title').textContent = path;
    $('#file-save').dataset.save = path;
    $('#file-body').innerHTML = entry.text !== undefined
      ? codeBlock(entry.text, { label: name, kind: codeKind(name) })
      : `<div style="padding:1.5rem" class="block"><p>هذا ملف ثنائي (${esc(name)}). نزّله لفتحه على جهازك.</p></div>`;
    if (!fileDialog.open) fileDialog.showModal();
  }
  document.addEventListener('click', async event => {
    const copy = event.target.closest('[data-copy]');
    if (copy) {
      try {
        await navigator.clipboard.writeText(copy.closest('.code').querySelector('code').textContent);
        toast('نُسخ النص.');
      } catch { toast('تعذّر النسخ. حدّد النص وانسخه يدوياً.'); }
      return;
    }
    const save = event.target.closest('[data-save]');
    if (save) {
      const target = save.dataset.save;
      if (target.startsWith('lesson:')) { const lesson = byId.get(target.slice(7)); download(baseName(lesson.filename), lesson.code); }
      else download(target.split('/').pop(), fileBlob(target));
      return;
    }
    const file = event.target.closest('[data-file]');
    if (file) { openFile(file.dataset.file); return; }
    const close = event.target.closest('[data-close]');
    if (close) close.closest('dialog').close();
  });
  for (const dialog of $$('dialog')) {
    dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
  }

  /* ---------- Search ---------- */
  const searchIndex = lessons.flatMap(item => [
    { type: 'الدروس', title: item.title, url: href('lesson', item.id, 'concept'), text: [item.objective, item.concept, item.use, item.bridge ?? '', ...(item.takeaways ?? [])].join(' ') },
    { type: 'الأكواد', title: item.title, url: href('lesson', item.id, 'lab'), text: [item.code, item.command, ...(item.walkthrough ?? [])].join(' ') },
    ...(item.terms ?? []).map(entry => ({ type: 'المصطلحات', title: entry.term, url: href('lesson', item.id, 'summary'), text: entry.definition })),
    { type: 'الممارسات', title: item.title, url: href('lesson', item.id, 'practice'), text: item.practice + ' ' + (item.mistake ?? '') },
    { type: 'المقابلات', title: item.title, url: href('lesson', item.id, 'interview'), text: item.question + ' ' + item.answer },
  ]).concat(projects.map(item => ({ type: 'المشاريع', title: item.title, url: href('project', item.id), text: item.description })),
    stages.map(item => ({ type: 'المراحل', title: item.title, url: href('stage', item.id), text: item.description })));
  const searchDialog = $('#search-dialog');
  $('#search-kind').insertAdjacentHTML('beforeend', [...new Set(searchIndex.map(item => item.type))].map(type => `<option>${type}</option>`).join(''));
  function openSearch() {
    if (!searchDialog.open) searchDialog.showModal();
    $('#query').focus();
    $('#query').select();
  }
  function runSearch() {
    const term = $('#query').value.trim().toLowerCase();
    const kind = $('#search-kind').value;
    const results = $('#results');
    if (!term) {
      results.innerHTML = `<p class="muted">اكتب كلمة بالعربية أو الإنجليزية، مثل <code>total_cents</code> أو «فاتورة».</p>`;
      return;
    }
    const matches = searchIndex.filter(entry => (!kind || kind === entry.type) && (entry.title + ' ' + entry.text).toLowerCase().includes(term));
    if (!matches.length) { results.innerHTML = '<p class="muted">لا نتائج تطابق العبارة والفئة.</p>'; return; }
    results.innerHTML = `<p class="muted"><span class="num">${matches.length}</span> نتيجة${matches.length > 40 ? ' · تظهر أول 40' : ''}</p>` + matches.slice(0, 40).map(entry => {
      const text = entry.text.replace(/\s+/g, ' ');
      const cursor = text.toLowerCase().indexOf(term);
      const start = Math.max(0, cursor - 40);
      const fragment = cursor < 0 ? esc(text.slice(0, 110))
        : (start ? '…' : '') + esc(text.slice(start, cursor)) + '<mark>' + esc(text.slice(cursor, cursor + term.length)) + '</mark>' + esc(text.slice(cursor + term.length, cursor + term.length + 70));
      return `<a class="result" href="${entry.url}"><span class="result-top"><strong>${bdi(entry.title)}</strong><span class="chip">${entry.type}</span></span><p dir="auto">${fragment}</p></a>`;
    }).join('');
  }
  $('#search-open').onclick = openSearch;
  $('#query').oninput = runSearch;
  $('#search-kind').onchange = runSearch;
  $('#results').addEventListener('click', event => { if (event.target.closest('a')) searchDialog.close(); });
  searchDialog.addEventListener('keydown', event => {
    const links = $$('.result', searchDialog);
    if (!links.length) return;
    const at = links.indexOf(document.activeElement);
    if (event.key === 'ArrowDown') { event.preventDefault(); links[Math.min(at + 1, links.length - 1)].focus(); }
    else if (event.key === 'ArrowUp') { event.preventDefault(); (at <= 0 ? $('#query') : links[at - 1]).focus(); }
    else if (event.key === 'Enter' && event.target.id === 'query') { event.preventDefault(); links[0].click(); }
  });
  document.addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
      event.preventDefault();
      openSearch();
    } else if (event.key === 'Escape') closeNav();
  });

  /* ---------- Start ---------- */
  $('#search-open kbd').textContent = /Mac|iPhone|iPad/.test(navigator.platform) ? '⌘ K' : 'Ctrl K';
  applyTheme();
  runSearch();
  render();
})();
