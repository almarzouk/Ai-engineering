import { statuses, read, save, reset, validate, completed, day, schedule } from './state.js';

const $ = selector => document.querySelector(selector);
const { base, view, id } = document.body.dataset;
const main = $('#content');
const e = value => String(value ?? '').replace(/[&<>"']/g, ch =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[ch]);
const link = (url, label, active = false) => `<a href="${base}${e(url)}"${active ? ' aria-current="page"' : ''}>${e(label)}</a>`;
const section = (id, title, body) => `<section id="${id}"><h2>${title}</h2>${body}</section>`;
const list = entries => entries.length ? `<ul>${entries.map(entry => `<li>${entry}</li>`).join('')}</ul>` : '<p class="muted">لا توجد عناصر هنا بعد.</p>';
const card = (title, body) => `<div class="card"><h3>${title}</h3>${body}</div>`;
const codeBlock = (code, language = '') => {
  const pattern = /("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|\b(?:from|import|def|return|if|else|assert|try|except|raise|for|in|print|None|True|False)\b)/g;
  const html = language === 'python' ? code.split(pattern).map((token, i) =>
    i % 2 ? `<span class="${/^["']/.test(token) ? 'string' : 'keyword'}">${e(token)}</span>` : e(token)).join('') : e(code);
  return `<div class="code"><pre dir="ltr"><code>${html}</code></pre><button data-copy type="button">نسخ الكود</button></div>`;
};

async function start() {
  const response = await fetch(base + 'data/curriculum.json');
  if (!response.ok) throw new Error('Curriculum unavailable');
  const { stages, lessons, projects } = await response.json();
  const byId = new Map(lessons.map(item => [item.id, item]));
  const projectIds = new Set(projects.map(item => item.id));
  let state = read(byId, projectIds);
  const lesson = byId.get(id);
  const stage = stages.find(item => item.id === (lesson?.stage ?? id));
  const finished = rows => rows.filter(item => completed(state.lessons[item.id])).length;
  const date = value => new Date(value).toLocaleDateString('ar');
  const nextLesson = () => lessons.find(item => !completed(state.lessons[item.id])) ?? lessons.at(-1);
  const resume = () => byId.get(state.last) ?? nextLesson();
  const lessonLink = item => link(item.url, item.title, item.id === id);
  const statusOf = item => statuses[state.lessons[item.id]?.status ?? 'not-started'];
  const heading = (title, detail = '') => `<h1>${e(title)}</h1>${detail ? `<p class="muted">${e(detail)}</p>` : ''}`;
  function announce(message) { $('#status').textContent = message; }
  function updateHeader() {
    const theme = $('#theme');
    document.documentElement.dataset.theme = state.theme;
    theme.setAttribute('aria-pressed', state.theme === 'dark');
    theme.textContent = state.theme === 'dark' ? 'المظهر الفاتح' : 'المظهر الداكن';
    $('#percent').textContent = Math.round(finished(lessons) / lessons.length * 100) + '٪';
    $('#resume').href = base + resume().url;
  }
  function persist(message) {
    try { save(state); if (message) announce(message); }
    catch { announce('تعذّر الحفظ المحلي. صدّر نسخة قبل مغادرة الصفحة.'); }
    updateHeader();
  }

  const nav = {
    roadmap: 'خريطة التعلم', dashboard: 'لوحة التقدم', projects: 'المشاريع',
    assessments: 'التقييم والمراجعة', glossary: 'القاموس', interview: 'المقابلات',
    'best-practices': 'أفضل الممارسات', resources: 'المصادر', playground: 'مختبر الأكواد',
    bookmarks: 'المحفوظات', notes: 'الملاحظات', settings: 'الإعدادات',
  };
  function renderNav() {
    $('#nav').innerHTML = Object.entries(nav).map(([name, title]) => link(name + '.html', title, view === name)).join('')
      + stages.map(item => {
        const rows = lessons.filter(row => row.stage === item.id);
        return `<details${stage === item ? ' open' : ''}><summary>${item.number} · <bdi>${e(item.title)}</bdi> · ${finished(rows)}/${rows.length}</summary>
          ${link(item.url, 'صفحة المرحلة', view === 'stage' && stage === item)}
          <div class="nested">${rows.map(row => lessonLink(row) + `<small>${e(statusOf(row))}</small>`).join('')}</div></details>`;
      }).join('');
  }
  if (matchMedia('(max-width: 50rem)').matches) $('#navigation').open = false;
  $('#theme').onclick = () => { state.theme = state.theme === 'light' ? 'dark' : 'light'; persist(); };
  updateHeader();
  renderNav();

  const index = lessons.flatMap(item => [
    { type: 'الدروس', title: item.title, url: item.url + '#concept', text: item.concept + ' ' + item.objective },
    { type: 'الأكواد', title: item.title, url: item.url + '#lab', text: item.code + ' ' + item.command },
    { type: 'الممارسات', title: item.title, url: item.url + '#practice', text: item.practice },
    { type: 'المقابلات', title: item.title, url: item.url + '#interview', text: item.question + ' ' + item.answer },
  ]).concat(projects.map(item => ({ type: 'المشاريع', title: item.title, url: item.url, text: item.description })));
  $('#search-kind').insertAdjacentHTML('beforeend', [...new Set(index.map(item => item.type))]
    .map(type => `<option>${e(type)}</option>`).join(''));
  const search = $('#search-dialog');
  function openSearch() {
    if (!search.open) search.showModal();
    $('#query').focus();
  }
  $('#search-open').onclick = openSearch;
  document.addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
      event.preventDefault();
      openSearch();
    }
  });
  function searchResults() {
    const term = $('#query').value.trim().toLowerCase();
    const filter = $('#search-kind').value;
    if (!term) { $('#results').textContent = 'اكتب كلمة بالعربية أو الإنجليزية.'; return; }
    const matches = index.filter(entry => (!filter || filter === entry.type) &&
      (entry.title + ' ' + entry.text).toLowerCase().includes(term));
    $('#results').innerHTML = list(matches.slice(0, 40).map(entry => {
      const cursor = entry.text.toLowerCase().indexOf(term);
      const start = Math.max(0, cursor - 35);
      const fragment = cursor < 0 ? e(entry.text.slice(0, 100)) : e(entry.text.slice(start, cursor))
        + '<mark>' + e(entry.text.slice(cursor, cursor + term.length)) + '</mark>' + e(entry.text.slice(cursor + term.length, cursor + term.length + 65));
      return link(entry.url, entry.title) + ` <small>${e(entry.type)}</small><p>${fragment}</p>`;
    }));
    if (!matches.length) $('#results').textContent = 'لا نتائج تطابق العبارة والفئة.';
  }
  $('#query').oninput = searchResults;
  $('#search-kind').onchange = searchResults;
  search.addEventListener('click', event => { if (event.target.closest('a')) search.close(); });
  searchResults();

  const stageCards = () => stages.map(item => {
    const rows = lessons.filter(row => row.stage === item.id);
    return card(link(item.url, item.title), `<p>${e(item.description)}</p><progress aria-label="${e(item.title)}" value="${finished(rows)}" max="${rows.length}"></progress><small>${finished(rows)} من ${rows.length} درس</small>`);
  }).join('');
  const review = () => lessons.filter(item => state.lessons[item.id]?.status === 'review' || (state.lessons[item.id]?.due ?? Infinity) <= Date.now());
  const topicList = mapper => '<div class="grid">' + lessons.map(mapper).join('') + '</div>';

  if (view === 'index') {
    main.innerHTML = `<section class="hero"><p class="eyebrow">مسار تعلّم تطبيقي</p><h1 lang="en" dir="ltr">Applied AI Engineering Academy</h1>
      <p>من أدوات Python إلى أنظمة الأعمال المبنية على النماذج والمستندات. تعلّم بالعربية وجرّب كل مثال محلياً.</p>
      <div class="actions"><a class="button primary" href="${resume().url}">تابع التعلّم</a>${link('roadmap.html', 'استكشف خريطة التعلم')}</div>
      <small>${stages.length} مرحلة · ${lessons.length} درس متاح في هذه النسخة</small></section>
      <section class="section"><h2>المراحل التعليمية</h2><div class="grid">${stageCards()}</div></section>`;
  } else if (view === 'stage') {
    main.innerHTML = heading(stage.title, stage.description) + list(lessons.filter(item => item.stage === id)
      .map(item => lessonLink(item) + ' · ' + e(statusOf(item))));
  } else if (view === 'roadmap') {
    main.innerHTML = heading('خريطة التعلم', 'رتّبت المراحل من أساسيات Python إلى عزل بيانات عملاء المنصة.')
      + stages.map(item => `<section class="section path-step"><svg viewBox="0 0 24 48" width="24" height="48" aria-hidden="true"><path d="M12 0v48" stroke="currentColor"/><circle cx="12" cy="24" r="7" fill="currentColor"/></svg>
        <div><h2>${link(item.url, item.title)}</h2>${list(lessons.filter(row => row.stage === item.id).map(row => lessonLink(row) + ' · ' + e(statusOf(row))))}</div></section>`).join('');
  } else if (view === 'projects') {
    main.innerHTML = heading('المشاريع') + '<div class="grid">' + projects.map(item => card(link(item.url, item.title), `<p>${e(item.description)}</p>`)).join('') + '</div>';
  } else if (view === 'project') {
    const project = projects.find(item => item.id === id);
    main.innerHTML = heading(project.title, project.description) + '<ol>' + project.milestones.map(item =>
      `<li>${lessonLink(byId.get(item.lesson))}<p>${e(item.task)}</p>${item.files ? `<details><summary>ملفات التطبيق المرجعي</summary>
      ${list(item.files.map(file => link(file.url, file.label)))}${codeBlock(item.command)}</details>` : ''}</li>`).join('') + `</ol><label><input id="project-complete" type="checkbox" ${state.projects[id] ? 'checked' : ''}> أكملت خطوات المشروع</label>`;
    if (project.implementation) {
      main.insertAdjacentHTML('beforeend', section('files', e(project.milestone_label ?? 'ملفات التطبيق'), list([
        link(project.sample, 'بيانات اصطناعية'),
        ...(project.starter ? [link(project.starter, 'ملف البداية')] : []),
      ]) + codeBlock(project.command) + `<details><summary>المرجع والاختبارات بعد المحاولة</summary>
        ${list([link(project.implementation, 'التطبيق المرجعي'), link(project.tests, 'اختبارات Python')])}
        ${codeBlock(project.test_command)}</details>`));
    }
    $('#project-complete').onchange = event => { state.projects[id] = event.target.checked; persist('حُفظت حالة المشروع.'); };
  } else if (view === 'bookmarks' || view === 'notes') {
    const notes = view === 'notes';
    main.innerHTML = heading(nav[view]) + list(lessons.filter(item => state.lessons[item.id]?.[notes ? 'note' : 'bookmark'])
      .map(item => lessonLink(item) + (notes ? `<p>${e(state.lessons[item.id].note)}</p>` : '')));
  } else if (view === 'resources') {
    main.innerHTML = heading(nav[view]) + list(lessons.map(item => `${lessonLink(item)} · <a href="${e(item.reference)}">المرجع الرسمي</a>`));
  } else if (view === 'interview') {
    main.innerHTML = heading(nav[view]) + topicList(item => card(lessonLink(item), `<details><summary>${e(item.question)}</summary><p>${e(item.answer)}</p></details>`));
  } else if (view === 'glossary') {
    main.innerHTML = heading(nav[view]) + topicList(item => card(lessonLink(item), `<p>${e(item.concept.split('. ')[0])}.</p>`));
  } else if (view === 'best-practices') {
    main.innerHTML = heading(nav[view]) + topicList(item => card(lessonLink(item), `<p>${e(item.practice)}</p>`));
  } else if (view === 'playground') {
    main.innerHTML = heading(nav[view], 'نزّل العينة أو انسخها، ثم شغّلها بمفسر Python محلياً.')
      + `<label>اختر مثالاً <select id="example-choice">${lessons.map(item => `<option value="${e(item.id)}">${e(item.title)}</option>`).join('')}</select></label><div id="example-view"></div>`;
    const loadExample = () => {
      const item = byId.get($('#example-choice').value);
      $('#example-view').innerHTML = link(item.example, 'افتح ملف Python') + codeBlock(item.code, 'python') + codeBlock(item.command);
    };
    $('#example-choice').onchange = loadExample;
    loadExample();
  } else if (view === 'assessments') {
    const results = lessons.filter(item => Number.isInteger(state.lessons[item.id]?.quiz));
    const week = lessons.filter(item => {
      const finish = state.lessons[item.id]?.finished;
      return finish && Date.now() - finish < 7 * 86400000;
    });
    const practice = results.filter(item => state.lessons[item.id].quiz < 67);
    const openProjects = projects.filter(item => state.projects[item.id] === false);
    main.innerHTML = heading(nav[view]) + section('due', 'المراجعات المستحقة', list(review().map(lessonLink)))
      + section('quiz-results', 'نتائج الاختبارات', list(results.map(item => lessonLink(item) + ' · ' + state.lessons[item.id].quiz + '٪')))
      + section('week-review', 'مراجعة آخر سبعة أيام',
        '<h3>الدروس المكتملة</h3>' + list(week.map(lessonLink))
        + '<h3>اختبارات تحتاج إعادة محاولة</h3>' + list(practice.map(lessonLink))
        + '<h3>مشاريع سجّلتها كغير مكتملة</h3>' + list(openProjects.map(item => link(item.url, item.title)))
        + `<h3>أهداف الأسبوع القادم</h3><p>${state.goals.lessons} درس · ${state.goals.minutes} دقيقة · ${link('settings.html', 'تعديل الأهداف')}</p>`);
  } else if (view === 'dashboard') {
    const scores = Object.values(state.lessons).flatMap(item => item.quiz === undefined ? [] : [item.quiz]);
    const minutes = Object.values(state.activity).reduce((sum, value) => sum + value, 0);
    const days = Array.from({ length: 28 }, (_, i) => {
      const stamp = new Date();
      stamp.setDate(stamp.getDate() - (27 - i));
      return day(stamp);
    });
    let streak = 0;
    for (const date of [...days].reverse()) {
      if (!state.activity[date] && date === days.at(-1)) continue;
      if (!state.activity[date]) break;
      streak++;
    }
    const week = days.slice(-7);
    const weekMinutes = week.reduce((sum, date) => sum + (state.activity[date] ?? 0), 0);
    const weekLessons = lessons.filter(item => state.lessons[item.id]?.finished && week.includes(day(new Date(state.lessons[item.id].finished)))).length;
    main.innerHTML = heading('لوحة التقدم') + '<div class="grid">' + [
      ['الدروس المكتملة', finished(lessons) + ' / ' + lessons.length],
      ['وقت الدراسة التقريبي', minutes + ' دقيقة'],
      ['سلسلة الدراسة', streak + ' يوم'],
      ['متوسط نتائج الاختبارات', scores.length ? Math.round(scores.reduce((sum, value) => sum + value, 0) / scores.length) + '٪' : 'لا نتائج'],
      ['المشاريع المكتملة', Object.values(state.projects).filter(Boolean).length],
      ['المراجعات المستحقة', review().length],
    ].map(([label, value]) => card(label, `<strong>${value}</strong>`)).join('') + '</div>'
      + section('next', 'تابع التعلّم', lessonLink(resume()) + '<p>الدرس المقترح بعد ذلك · ' + lessonLink(nextLesson()) + '</p>')
      + section('activity', 'نشاط آخر 28 يوماً', `<div class="heatmap">${days.map(date => `<span class="${state.activity[date] ? 'active' : ''}" title="${date} · ${state.activity[date] ?? 0} دقيقة">${date.slice(-2)}</span>`).join('')}</div>`)
      + section('weekly', 'الهدف الأسبوعي', `<p>${weekLessons} من ${state.goals.lessons} درس · ${weekMinutes} من ${state.goals.minutes} دقيقة</p>${link('settings.html', 'تعديل الأهداف')}`)
      + section('skills', 'المهارات', '<div class="grid">' + stageCards() + '</div>');
  } else if (view === 'settings') {
    main.innerHTML = heading('الإعدادات', 'تحفظ الأكاديمية بيانات الدراسة في متصفح هذا الجهاز.')
      + `<form id="goals"><label>دروس أسبوعياً <input name="lessons" type="number" min="0" max="200" value="${state.goals.lessons}" required></label>
        <label>دقائق أسبوعياً <input name="minutes" type="number" min="0" max="10080" value="${state.goals.minutes}" required></label><button>حفظ الهدف</button></form>
        <section class="section"><h2>النسخ الاحتياطي</h2><div class="actions"><button id="export">تصدير JSON</button>
        <label>استيراد نسخة <input type="file" id="import" accept=".json,application/json"></label><button id="reset">إعادة ضبط بيانات الدراسة</button></div></section>`;
    $('#goals').onsubmit = event => {
      event.preventDefault();
      state.goals = Object.fromEntries([...new FormData(event.currentTarget)].map(([key, value]) => [key, Number(value)]));
      persist('حُفظ الهدف.');
    };
    $('#export').onclick = () => {
      const url = URL.createObjectURL(new Blob([JSON.stringify(state, null, 2)], { type: 'application/json' }));
      const anchor = Object.assign(document.createElement('a'), { href: url, download: 'academy-progress.json' });
      anchor.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    };
    $('#import').onchange = async event => {
      const input = event.target;
      try {
        const data = JSON.parse(await input.files[0].text());
        if (!validate(data, byId, projectIds)) throw new Error('Invalid progress');
        if (confirm('استبدال بيانات الدراسة بالنسخة المستوردة؟')) {
          save(data);
          location.reload();
        }
      } catch { announce('تعذّر استيراد الملف. تحقق من صحة النسخة وإصدارها.'); }
      finally { input.value = ''; }
    };
    $('#reset').onclick = () => {
      if (confirm('حذف جميع بيانات الدراسة المحلية؟')) {
        try { reset(); location.reload(); } catch { announce('تعذّر حذف البيانات المحلية.'); }
      }
    };
  } else if (lesson) {
    renderLesson();
  }

  function renderLesson() {
    const lessonIndex = lessons.indexOf(lesson);
    const started = Date.now();
    const data = state.lessons[id] ??= { status: 'in-progress', started };
    if (data.status === 'not-started') { data.status = 'in-progress'; data.started = started; }
    data.visited = started;
    state.last = id;
    persist();
    renderNav();
    const headings = [['concept', 'المفهوم'], ['why', 'حالة الاستخدام'], ['lab', 'التطبيق'],
      ['practice', 'أفضل الممارسات'], ['exercises', 'التمارين'], ['quiz', 'الاختبار'], ['interview', 'المقابلة'], ['summary', 'الملخص']];
    if (lesson.mistake) headings.splice(4, 0, ['diagnostics', 'تشخيص الأخطاء']);
    const [previous, next] = [lessons[lessonIndex - 1], lessons[lessonIndex + 1]];
    const choices = lesson.quiz ?? [
      { label: 'ما نتيجة تشغيل العينة كما هي؟', good: lesson.output, wrong: ['خطأ عند تحميل الملف', 'لا توجد مخرجات'] },
      { label: 'ما القرار الذي يحقق هدف الدرس؟', good: lesson.objective, wrong: ['تأجيل تحديد شروط النجاح حتى التشغيل الفعلي', 'الحكم على النجاح من بدء العملية فقط'] },
      { label: lesson.question, good: lesson.answer, wrong: ['نعتمد على المدخلات كما وصلت من المصدر دائماً', 'نفوّض قرار التطبيق إلى المخرجات المطبوعة'] },
    ];
    main.innerHTML = `<p class="eyebrow">${link('index.html', 'الأكاديمية')} / ${link(stage.url, stage.title)} / الدرس ${lessonIndex + 1}</p>`
      + heading(lesson.title, lesson.objective)
      + `<p>المتطلب السابق · ${previous ? lessonLink(previous) : 'خبرة أساسية في تطوير البرمجيات'} · 20–35 دقيقة</p>
      <div class="lesson-layout"><article>`
      + section('concept', 'المفهوم', `<p>${e(lesson.concept)}</p>`)
      + section('why', 'حالة الاستخدام', `<p>${e(lesson.use)}</p>`)
      + section('lab', 'التطبيق', `<ol><li>افتح مجلداً مستقلاً للعمل ونزّل <a href="${base}${e(lesson.example)}" download>example.py</a>.</li>${lesson.requirements ? `<li>في مجلد المثال احفظ <a href="${base}${e(lesson.requirements)}" download>requirements.txt</a>، ثم ثبّت الحزم باستخدام بيئة افتراضية.${codeBlock('python3 -m venv .venv\nsource .venv/bin/activate\npython3 -m pip install -r requirements.txt')}</li>` : ''}${lesson.companion_files ? `<li>احفظ الملفات المرافقة وفق المسارات المعروضة داخل مجلد المثال.
        ${list(lesson.companion_files.map(file => `<a href="${base}${e(file.path)}" download><bdi>${e(file.label)}</bdi></a>`))}</li>` : ''}<li>اقرأ الملف وحدد المدخلات المتوقعة.</li><li>شغّل الأمر من مجلد المثال وقارن الخرج.</li></ol><details open><summary>كود المثال</summary>${codeBlock(lesson.code, 'python')}</details>${codeBlock(lesson.command)}<p>الخرج المتوقع</p>${codeBlock(lesson.output)}`)
      + section('practice', 'أفضل الممارسات', `<p>${e(lesson.practice)}</p>`)
      + (lesson.mistake ? section('diagnostics', 'تشخيص الأخطاء ومقارنة الحلول', `<p>${e(lesson.mistake)}</p><p>${e(lesson.comparison)}</p>`) : '')
      + section('exercises', 'التمارين', `<ol>${lesson.exercises.map((exercise, i) =>
        `<li><strong>${['أساسي', 'متوسط', 'متقدم'][i]}</strong><p>${e(exercise.prompt)}</p>
          <label><input type="checkbox" data-exercise="${e(exercise.id)}" ${data.exercises?.includes(exercise.id) ? 'checked' : ''}> سجّل المحاولة</label>${lesson.solutions ? `<details><summary>حل التمرين</summary><p>${e(lesson.solutions[i])}</p></details>` : ''}</li>`).join('')}</ol>
        <details><summary>تلميح</summary><p>${e(lesson.practice)}</p></details>${lesson.solutions ? '' : `<details><summary>الحل المقترح</summary>${codeBlock(lesson.solution)}</details>`}`)
      + section('quiz', 'الاختبار', `<form id="quiz-form">${choices.map((item, index) => {
        const answers = [...item.wrong];
        answers.splice((lessonIndex + index) % 3, 0, item.good);
        return `<fieldset><legend>${e(item.label)}</legend>${answers.map(answer => `<label><input required type="radio" name="q${index}" value="${e(answer)}"> ${e(answer)}</label>`).join('')}</fieldset>`;
      }).join('')}<button>احسب النتيجة</button> <button type="reset">محاولة جديدة</button><div id="score" aria-live="polite">${data.quiz === undefined ? '' : 'آخر نتيجة محفوظة · ' + data.quiz + '٪'}</div></form>`)
      + section('interview', 'المقابلة', `<details><summary>${e(lesson.question)}</summary><p>${e(lesson.answer)}</p></details>`)
      + section('summary', 'الملخص', `<p>${e(lesson.objective)}</p><p><a href="${e(lesson.reference)}">المصدر الرسمي</a></p>${next ? lessonLink(next) : ''}`)
      + `</article><nav class="toc" aria-label="فهرس الدرس"><strong>في هذا الدرس</strong>${headings.map(([id, title]) => `<a href="#${id}">${title}</a>`).join('')}</nav></div>
        <section class="panel"><h2>متابعة الدرس</h2><div class="actions"><button id="complete" class="primary">إكمال الدرس</button>
        <label>الحالة <select id="lesson-status">${Object.entries(statuses).map(([key, title]) => `<option value="${key}" ${key === data.status ? 'selected' : ''}>${title}</option>`).join('')}</select></label>
        <label><input type="checkbox" id="bookmark" ${data.bookmark ? 'checked' : ''}> إضافة إلى المحفوظات</label></div>
        <label>تقييم الفهم <select id="confidence"><option value="">اختر</option>${['لم أفهم', 'فهم جزئي', 'فهم جيد', 'أتقنت الدرس'].map((value, i) =>
          `<option value="${i}" ${data.confidence === i ? 'selected' : ''}>${value}</option>`).join('')}</select></label>
        <p id="due-date">${data.due ? 'المراجعة التالية · ' + date(data.due) : ''}</p>
        <label>ملاحظات شخصية <textarea id="note">${e(data.note)}</textarea></label><button id="save-note">حفظ الملاحظة</button>
        <div class="actions">${previous ? link(previous.url, 'الدرس السابق') : ''}${next ? link(next.url, 'الدرس التالي') : ''}</div></section>`;
    function changeStatus(value) {
      data.status = value;
      if (completed(data)) {
        data.finished ??= Date.now();
        if (!data.due) schedule(data, data.confidence ?? 0);
      } else {
        delete data.finished;
      }
      $('#lesson-status').value = value;
      $('#due-date').textContent = data.due ? 'المراجعة التالية · ' + date(data.due) : '';
      persist('حُفظت حالة الدرس.');
      renderNav();
    }
    $('#complete').onclick = () => changeStatus('completed');
    $('#lesson-status').onchange = event => changeStatus(event.target.value);
    $('#bookmark').onchange = event => { data.bookmark = event.target.checked; persist('حُفظت حالة العلامة.'); };
    $('#save-note').onclick = () => { data.note = $('#note').value; persist('حُفظت الملاحظة.'); };
    $('#confidence').onchange = event => {
      if (!event.target.value) return;
      schedule(data, Number(event.target.value));
      $('#due-date').textContent = 'المراجعة التالية · ' + date(data.due);
      persist('حُفظ موعد المراجعة.');
    };
    main.querySelectorAll('[data-exercise]').forEach(input => {
      input.onchange = () => {
        const attempts = new Set(data.exercises);
        if (input.checked) attempts.add(input.dataset.exercise);
        else attempts.delete(input.dataset.exercise);
        data.exercises = [...attempts];
        persist();
      };
    });
    $('#quiz-form').onsubmit = event => {
      event.preventDefault();
      const responses = new FormData(event.target);
      const correct = choices.filter((item, index) => responses.get('q' + index) === item.good).length;
      data.quiz = Math.round(correct / choices.length * 100);
      $('#score').innerHTML = `<p>النتيجة · ${data.quiz}٪</p>` + list(choices.map((item, index) =>
        `${responses.get('q' + index) === item.good ? 'صحيح' : 'راجع الإجابة'} · ${e(item.good)}${item.explanation ? `<p>${e(item.explanation)}</p>` : ''}`));
      persist();
    };
    $('#quiz-form').onreset = () => { $('#score').textContent = 'اختر إجابات المحاولة الجديدة.'; };
    let visibleSeconds = 0;
    setInterval(() => {
      if (document.visibilityState !== 'visible') return;
      if (++visibleSeconds < 60) return;
      visibleSeconds = 0;
      const today = day(new Date());
      data.minutes = (data.minutes ?? 0) + 1;
      state.activity[today] = (state.activity[today] ?? 0) + 1;
      persist();
    }, 1000);
  }

  main.addEventListener('click', async event => {
    const button = event.target.closest('[data-copy]');
    if (!button) return;
    try {
      await navigator.clipboard.writeText(button.closest('.code').querySelector('code').textContent);
      announce('نُسخ النص.');
    } catch { announce('تعذر النسخ. حدد النص لنسخه يدوياً.'); }
  });
  if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
}
start().catch(error => {
  console.error(error);
  main.innerHTML = '<h1>تعذّر تحميل الأكاديمية</h1><p>افتح الصفحة عبر خادم HTTP محلي ثم أعد تحميلها.</p>';
});
