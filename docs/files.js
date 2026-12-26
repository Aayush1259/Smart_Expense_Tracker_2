// Bank files (CSV) in, spending files out.
import { CATEGORIES } from './store.js';

const NAMES = { date: ['date', 'transaction date', 'posting date'], amount: ['amount', 'debit'], text: ['description', 'details', 'name', 'merchant'] };

export function parseCsv(content) {
  const rows = [[]];
  let field = '', quoted = false;
  const text = content.replace(/^\uFEFF/, '');
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c !== '"') field += c;
      else if (text[i + 1] === '"') { field += '"'; i++; } else quoted = false;
    } else if (c === '"') quoted = true;
    else if (c === ',' || c === '\n') {
      rows.at(-1).push(field);
      field = '';
      if (c === '\n') rows.push([]);
    } else if (c !== '\r') field += c;
  }
  rows.at(-1).push(field);
  return rows.filter((r) => r.some((f) => f.trim()));
}

const NUMBERS = /^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})$/, MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
function readDate(text, dayFirst) {
  let year, month, day, m;
  if ((m = text.match(/^(\d{4})-(\d{2})-(\d{2})/))) [, year, month, day] = m;
  else if ((m = text.match(NUMBERS))) [, month, day, year] = dayFirst ? [m[0], m[2], m[1], m[3]] : m;
  else if ((m = text.match(/^(\d{1,2})[ -]([a-z]{3})[a-z]*[ -](\d{4}|\d{2})$/i))) [day, month, year] = [m[1], MONTHS.indexOf(m[2].toLowerCase()) + 1, m[3]];
  if (!m) return null;
  if (year.length === 2) year = `20${year}`;
  if (month < 1 || month > 12 || day < 1 || day > new Date(year, month, 0).getDate()) return null;
  return [year, String(month).padStart(2, '0'), String(day).padStart(2, '0')].join('-');
}

/** Returns the new spending lines. A line that is already saved, or money coming in, is left out. */
export function readBankFile(content, saved, preferDayFirst = false) {
  const [head = [], ...rows] = parseCsv(content);
  const names = head.map((h) => h.replace(/\(.*\)/, '').trim().toLowerCase());
  const at = Object.fromEntries(Object.entries(NAMES).map(([key, options]) => [key, names.indexOf(options.find((o) => names.includes(o)))]));
  if (Object.values(at).includes(-1)) throw new Error('The file needs columns named Date, Description and Amount.');
  // 05/12 can be 5 December or May 12. Another date in the same file often shows which.
  const dates = rows.map((r) => (r[at.date] || '').trim().match(NUMBERS)).filter(Boolean);
  const dayFirst = dates.some((m) => m[1] > 12) || (preferDayFirst && !dates.some((m) => m[2] > 12));
  const kind = names.indexOf('category');
  const lines = rows.map((r) => {
    const typed = (r[at.amount] || '').replace(/[$₹€£,\s]/g, '').replace(/^\((.+)\)$/, '-$1');
    return { date: readDate((r[at.date] || '').trim(), dayFirst), text: (r[at.text] || '').replace(/\s+/g, ' ').trim().slice(0, 60), cents: /^[-+]?\d*\.?\d+$/.test(typed) ? Math.round(Number(typed) * 100) : 0, ...(CATEGORIES.includes(r[kind]) && { category: r[kind] }) };
  });
  const good = lines.filter((l) => l.date && l.cents && l.text && Math.abs(l.cents) <= 1e9);
  // Some banks write spending as -25.00 and others as 25.00. Most lines in a bank file are spending.
  const sign = good.filter((l) => l.cents < 0).length > good.length / 2 ? -1 : 1;
  const key = (e) => `${e.date}|${e.cents}|${e.text}`, before = new Map();
  for (const e of saved) before.set(key(e), (before.get(key(e)) || 0) + 1);
  const result = { added: [], repeated: 0, skipped: lines.length - good.length, order: dates.length ? (dayFirst ? 'day/month' : 'month/day') : '' };
  for (const line of good) {
    const e = { ...line, cents: line.cents * sign };
    if (e.cents <= 0) result.skipped++;
    else if (before.get(key(e))) { before.set(key(e), before.get(key(e)) - 1); result.repeated++; } // two equal purchases on one day are both kept
    else result.added.push(e);
  }
  return result;
}

/** Excel runs a cell that starts with one of these signs as a formula, so a ' goes in front. */
const cell = (value) => { const s = /^[=+@\t\r-]/.test(value) ? `'${value}` : String(value); return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
export const toCsv = (rows) => rows.map((r) => r.map(cell).join(',')).join('\r\n');

export function download(name, content, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  Object.assign(document.createElement('a'), { href: url, download: name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
