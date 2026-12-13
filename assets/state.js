const key = 'applied-ai-academy-v1';
export const statuses = {
  'not-started': 'لم يبدأ', 'in-progress': 'قيد الدراسة', completed: 'مكتمل',
  review: 'يحتاج مراجعة', mastered: 'متقن',
};
const empty = () => ({ version: 1, theme: 'light', last: null, lessons: {}, projects: {}, goals: { lessons: 4, minutes: 180 }, activity: {} });
const record = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const own = (value, key) => Object.hasOwn(value, key);
const count = value => Number.isSafeInteger(value) && value >= 0;
const time = value => value === undefined || (count(value) && value <= 8640000000000000);

export function validate(data, ids, projects) {
  if (!record(data) || data.version !== 1 || !['light', 'dark'].includes(data.theme) ||
      !record(data.lessons) || !record(data.projects) || !record(data.goals) || !record(data.activity) ||
      !count(data.goals.lessons) || !count(data.goals.minutes) ||
      (data.last !== null && !ids.has(data.last))) return false;
  return Object.entries(data.lessons).every(([id, item]) =>
    ids.has(id) && record(item) && own(statuses, item.status) &&
    ['started', 'visited', 'finished', 'due'].every(field => time(item[field])) &&
    (item.confidence === undefined || [0, 1, 2, 3].includes(item.confidence)) &&
    (item.note === undefined || typeof item.note === 'string') &&
    (item.bookmark === undefined || typeof item.bookmark === 'boolean') &&
    (item.minutes === undefined || count(item.minutes)) &&
    (item.quiz === undefined || (count(item.quiz) && item.quiz <= 100)) &&
    (item.exercises === undefined || (Array.isArray(item.exercises) && item.exercises.every(value => typeof value === 'string')))
  ) && Object.entries(data.projects).every(([id, value]) => projects.has(id) && typeof value === 'boolean')
    && Object.entries(data.activity).every(([date, value]) => /^\d{4}-\d{2}-\d{2}$/.test(date) && count(value));
}

export function read(ids, projects) {
  try {
    const data = JSON.parse(localStorage.getItem(key));
    if (validate(data, ids, projects)) return data;
  } catch { /* A fresh session remains available if storage is blocked. */ }
  return empty();
}
export const save = data => localStorage.setItem(key, JSON.stringify(data));
export const reset = () => localStorage.removeItem(key);
export const completed = item => ['completed', 'mastered'].includes(item?.status);
export const day = date => [date.getFullYear(), date.getMonth() + 1, date.getDate()]
  .map((part, index) => String(part).padStart(index === 0 ? 4 : 2, '0')).join('-');
export function schedule(item, confidence, now = new Date()) {
  const delays = [1, 3, 7, 14, 30];
  const delay = confidence === 3 && item.confidence === 3 ? 30 : delays[confidence];
  item.confidence = confidence;
  const due = new Date(now);
  due.setDate(due.getDate() + delay);
  item.due = due.getTime();
}
