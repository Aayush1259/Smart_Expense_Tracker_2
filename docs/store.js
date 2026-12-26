// Saves everything on this device, and checks any data that comes from outside the app.
import { CURRENCIES } from './logic.js';

const KEY = 'expense-tracker';
export const CATEGORIES = ['Food', 'Transport', 'Housing', 'Utilities', 'Entertainment', 'Healthcare', 'Education', 'Shopping', 'Insurance', 'Other'];
export const newId = () => [...crypto.getRandomValues(new Uint8Array(8))].map((n) => 'abcdefghijkmnpqrstuvwxyz23456789'[n % 32]).join('');
export const emptyState = (currency = 'USD') => ({ v: 1, currency, pay: {}, expenses: [], groups: [], budgets: {}, bills: [], draft: null });

export function load() {
  const text = localStorage.getItem(KEY);
  try { return text ? checkState(JSON.parse(text)) : null; } catch (error) {
    localStorage.setItem(`${KEY}-damaged`, text);
    throw error;
  }
}
export const save = (state) => localStorage.setItem(KEY, JSON.stringify(state));
export const forget = () => localStorage.removeItem(KEY);

// Everything below rebuilds the data field by field, so nothing unexpected gets in.
const fail = () => { throw new Error('This data is damaged or did not come from this app.'); };
const list = (value, most) => (Array.isArray(value) && value.length <= most ? value : fail());
const text = (value, most) => (typeof value === 'string' && value.trim() && value.length <= most ? value : fail());
// test() alone also accepts a list with one text in it, and the screens can't show a list.
const fits = (value, shape) => typeof value === 'string' && shape.test(value);
const id = (value) => (fits(value, /^[a-z0-9]{8}$/) ? value : fail());
const day = (value) => (fits(value, /^\d{4}-\d{2}-\d{2}$/) && !Number.isNaN(Date.parse(value)) ? value : fail());
const whole = (value, least = 0) => (Number.isSafeInteger(value) && value >= least && value <= 1e10 ? value : fail());
const oneOf = (value, options) => (options.includes(value) ? value : fail());
const edited = (value) => Math.min(Number(value) || 0, Date.now());
const amounts = (value, people) => Object.fromEntries(Object.entries(value || {}).map(([p, n]) => [oneOf(p, people), whole(n)]));

const PAY = { venmo: /^[\w-]{4,30}$/, paypal: /^[A-Za-z0-9]{1,20}$/, upi: /^[\w.-]{2,60}@[A-Za-z0-9.-]{2,40}$/ };
export const validPay = (kind, name) => fits(name, PAY[kind]);
const checkPay = (pay) => Object.fromEntries(Object.entries(pay || {}).filter(([kind, name]) => Object.hasOwn(PAY, kind) && validPay(kind, name)));

export function checkGroup(raw) {
  if (!raw || typeof raw !== 'object') fail();
  const people = list(raw.people, 50).map((p) => ({ id: id(p.id), name: text(p.name, 40), pay: checkPay(p.pay), edited: edited(p.edited), ...(p.deleted && { deleted: true }) }));
  const ids = people.map((p) => p.id);
  if (!ids.length || new Set(ids).size !== ids.length) fail();
  const expenses = list(raw.expenses, 5000).map((e) => {
    if (e.deleted) return { id: id(e.id), edited: edited(e.edited), deleted: true };
    const shares = amounts(e.shares, ids), cents = whole(e.cents, 1);
    if (Object.values(shares).reduce((a, b) => a + b, 0) !== cents) fail();
    return { id: id(e.id), edited: edited(e.edited), date: day(e.date), text: text(e.text, 60), category: oneOf(e.category, CATEGORIES), cents,
      paidBy: oneOf(e.paidBy, ids), how: oneOf(e.how, ['equal', 'exact', 'percent', 'shares']), values: amounts(e.values, ids), shares };
  });
  const payments = list(raw.payments, 5000).map((p) => p.deleted ? { id: id(p.id), edited: edited(p.edited), deleted: true }
    : { id: id(p.id), edited: edited(p.edited), date: day(p.date), from: oneOf(p.from, ids), to: oneOf(p.to, ids), cents: whole(p.cents, 1) });
  const last = raw.last && { how: oneOf(raw.last.how, ['equal', 'percent', 'shares']), values: amounts(raw.last.values, ids) };
  return { id: id(raw.id), name: text(raw.name, 40), edited: edited(raw.edited), currency: oneOf(raw.currency, CURRENCIES), me: ids.includes(raw.me) ? raw.me : null, people, expenses, payments, ...(last && { last }) };
}

export function checkState(raw) {
  if (raw?.v !== 1) fail();
  const groups = list(raw.groups, 500).map(checkGroup);
  if (groups.some((g) => !g.me)) fail();
  const words = (from, keys) => Object.fromEntries(keys.filter((k) => typeof from?.[k] === 'string').map((k) => [k, from[k].slice(0, 60)]));
  const draft = raw.draft ? { ...words(raw.draft, ['what', 'amount', 'date', 'category', 'where', 'paid']), how: oneOf(raw.draft.how, ['equal', 'exact', 'percent', 'shares']), values: words(raw.draft.values, Object.keys(raw.draft.values || {})) } : null;
  return {
    v: 1, currency: oneOf(raw.currency, CURRENCIES), pay: checkPay(raw.pay), groups, draft,
    expenses: list(raw.expenses, 50000).map((e) => ({ id: id(e.id), date: day(e.date), text: text(e.text, 60), category: oneOf(e.category, CATEGORIES), cents: whole(e.cents, 1) })),
    budgets: Object.fromEntries(Object.entries(raw.budgets || {}).map(([c, n]) => [oneOf(c, CATEGORIES), whole(n, 1)])),
    bills: list(raw.bills, 200).map((b) => ({ id: id(b.id), name: text(b.name, 40), cents: whole(b.cents, 1), category: oneOf(b.category, CATEGORIES), day: Math.min(31, whole(b.day, 1)), paidMonth: String(b.paidMonth || '').slice(0, 7) })),
  };
}
