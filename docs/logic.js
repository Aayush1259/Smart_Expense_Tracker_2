// The app's rules in the browser. These follow splitting.py, ml.py and categories.py in src/expense_tracker,
// and tests/site.test.mjs checks both against the same cases.

/** People type 1,000 and also 12,50. A comma before the last one or two digits is a decimal sign. */
const noCommas = (text) => text.replace(/\d[\d.,]*/g, (n) => (/^\d{1,3}(,\d{2,3})*,\d{3}(\.\d*)?$/.test(n) ? n.replace(/,/g, '') : n.replace(/^(\d+),(\d{1,2})$/, '$1.$2')));

export function toCents(text) {
  const clean = noCommas(String(text).trim());
  if (!/^\d+(\.\d{1,2})?$/.test(clean)) throw new Error('Enter an amount such as 25 or 25.50.');
  return Math.round(Number(clean) * 100);
}

const SIGNS = { USD: '$', INR: '₹', EUR: '€', GBP: '£', CAD: 'CA$' };
export const CURRENCIES = Object.keys(SIGNS);
export const plain = (cents) => (cents / 100).toFixed(2);
export const money = (cents, currency = 'USD') =>
  (cents < 0 ? '-' : '') + SIGNS[currency] + (Math.abs(cents) / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

/** Works out text such as 12.50+8*2 or 48+20% without running it as code. Returns cents. */
export function calculate(text) {
  const parts = noCommas(text).replace(/×/g, '*').replace(/÷/g, '/').replace(/−/g, '-').match(/\d+(\.\d+)?|\.\d+|[-+*/()%]|\S/g) || [];
  let at = 0;
  const wrong = () => { throw new Error('Check the calculation.'); };
  function number() {
    const part = parts[at++];
    if (part === '(') {
      const inside = addition();
      if (parts[at++] !== ')') wrong();
      return inside;
    }
    if (part === '-') return -number();
    return /^[\d.]/.test(part) ? Number(part) : wrong();
  }
  /** times and divide come before plus and minus, so they are read one level deeper */
  function product() {
    let value = number(), onlyPercent = false;
    if (parts[at] === '%') { at++; value /= 100; onlyPercent = true; }
    while (parts[at] === '*' || parts[at] === '/') {
      const times = parts[at++] === '*';
      let next = number();
      if (parts[at] === '%') { at++; next /= 100; }
      if (!times && next === 0) throw new Error('You can’t divide by zero.');
      value = times ? value * next : value / next;
      onlyPercent = false;
    }
    return [value, onlyPercent];
  }
  function addition() {
    let [value] = product();
    while (parts[at] === '+' || parts[at] === '-') {
      const sign = parts[at++] === '+' ? 1 : -1, [next, onlyPercent] = product();
      value += sign * (onlyPercent ? value * next : next); // 48+20% adds 20% of 48
    }
    return value;
  }
  const answer = addition();
  if (at !== parts.length) wrong();
  return Math.round(Number((answer * 100).toFixed(6)));
}

/** The typed amount in cents. */
export function readAmount(text) {
  const typed = String(text).trim();
  const cents = /^[\d.]*$/.test(typed) ? toCents(typed) : calculate(typed);
  if (cents <= 0) throw new Error('The amount must be more than zero.');
  if (cents > 1e9) throw new Error('That amount is too high.');
  return cents;
}

const sum = (numbers) => numbers.reduce((a, b) => a + b, 0);

export function split(total, how, values) {
  const names = Object.keys(values);
  const all = sum(Object.values(values));
  if (total <= 0) throw new Error('The amount must be more than zero.');
  if (names.some((n) => values[n] < 0)) throw new Error('Amounts must not be negative.');
  if (how === 'exact') {
    if (all !== total) throw new Error('The amounts must add up to the total.');
    return { ...values };
  }
  if (how === 'percent' && all !== 10000) throw new Error('The percentages must add up to 100.');
  if (all <= 0) throw new Error('Choose at least one person to split with.');
  const shares = {};
  for (const n of names) shares[n] = Math.floor((total * values[n]) / all);
  const left = total - sum(Object.values(shares));
  const rest = (n) => (total * values[n]) % all;
  [...names].sort((a, b) => rest(b) - rest(a)).slice(0, left).forEach((n) => (shares[n] += 1));
  return shares;
}

export function balances(people, expenses, payments = []) {
  const result = Object.fromEntries(people.map((p) => [p, 0]));
  for (const { paidBy, shares } of expenses) {
    for (const [person, cents] of Object.entries(shares)) {
      result[paidBy] += cents;
      result[person] -= cents;
    }
  }
  for (const [payer, receiver, cents] of payments) {
    result[payer] += cents;
    result[receiver] -= cents;
  }
  return result;
}

export function settleUp(balance) {
  const owed = Object.entries(balance).filter(([, b]) => b > 0);
  const owes = Object.entries(balance).filter(([, b]) => b < 0).map(([p, b]) => [p, -b]);
  const most = (list) => list.reduce((a, b) => (b[1] > a[1] ? b : a));
  const payments = [];
  while (owed.length && owes.length) {
    const from = most(owes), to = most(owed), cents = Math.min(from[1], to[1]);
    payments.push([from[0], to[0], cents]);
    from[1] -= cents;
    to[1] -= cents;
    if (!from[1]) owes.splice(owes.indexOf(from), 1);
    if (!to[1]) owed.splice(owed.indexOf(to), 1);
  }
  return payments;
}

const median = (numbers) => {
  const s = [...numbers].sort((a, b) => a - b), m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};

export function usualAmount(past) {
  return Math.exp(median(past.map(Math.log)));
}

export function isUnusuallyHigh(amount, past) {
  if (past.length < 10) return false;
  const logs = past.map(Math.log), middle = median(logs);
  const spread = Math.max(1.4826 * median(logs.map((x) => Math.abs(x - middle))), 0.1);
  return Math.log(amount) - middle > 2.5 * spread;
}

function trend(values) {
  const n = values.length, mx = (n - 1) / 2, my = sum(values) / n;
  const slope = sum(values.map((y, x) => (x - mx) * (y - my))) / sum(values.map((_, x) => (x - mx) ** 2));
  return Math.max(0, my + slope * (n - mx));
}

export function forecast(values) {
  if (values.length < 6) return null;
  const errors = { trend: [], last: [] };
  for (let i = 3; i < values.length; i++) {
    errors.trend.push(Math.abs(trend(values.slice(0, i)) - values[i]));
    errors.last.push(Math.abs(values[i - 1] - values[i]));
  }
  const trendError = sum(errors.trend) / errors.trend.length, lastError = sum(errors.last) / errors.last.length;
  const useTrend = trendError <= lastError;
  return { amount: useTrend ? trend(values) : values.at(-1), method: useTrend ? 'trend' : 'last', trendError, lastError };
}

function pieces(text) {
  const clean = text.toLowerCase();
  const letters = [];
  for (const word of clean.split(/\s+/).filter(Boolean)) {
    const w = ` ${word} `;
    for (const n of [3, 4]) {
      letters.push(w.slice(0, n));
      for (let i = 1; i + n <= w.length; i++) letters.push(w.slice(i, i + n));
      if (w.length <= n) break;
    }
  }
  return { words: clean.match(/[\p{L}\p{N}_]{2,}/gu) || [], letters };
}

/** Every category with its chance, most likely first. */
export function categoryChances(model, text) {
  const scores = [...model.intercept];
  const found = pieces(text);
  for (const part of ['words', 'letters']) {
    const counts = new Map();
    for (const term of found[part]) if (Object.hasOwn(model[part], term)) counts.set(term, (counts.get(term) || 0) + 1);
    const values = [...counts].map(([term, n]) => [term, (1 + Math.log(n)) * model[part][term][0]]);
    const length = Math.hypot(...values.map(([, v]) => v)) || 1;
    for (const [term, v] of values) for (let i = 0; i < scores.length; i++) scores[i] += (v / length) * model[part][term][i + 1];
  }
  const top = Math.max(...scores), powers = scores.map((s) => Math.exp(s - top)), all = sum(powers);
  return model.classes.map((name, i) => ({ name, chance: powers[i] / all })).sort((a, b) => b.chance - a.chance);
}

export function suggestCategory(model, text) {
  if (!text.trim()) return null;
  const [best] = categoryChances(model, text);
  return best.chance >= model.minConfidence ? best.name : null;
}
