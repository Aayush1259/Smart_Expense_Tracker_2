// Made-up spending for the sample. It is always the same, but its dates move with today.
import { split } from './logic.js';
import { emptyState } from './store.js';

const pad = (n) => String(n).padStart(2, '0');
export const iso = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

export function sampleState() {
  const today = new Date(), state = { ...emptyState('USD'), sample: true };
  let count = 0;
  const id = () => 'sample' + (count++).toString(36).padStart(2, '0').slice(-2);
  const daysAgo = (n) => iso(new Date(today.getFullYear(), today.getMonth(), today.getDate() - n));
  const usual = [['Lunch', 'Food', 1650], ['Groceries', 'Food', 2900], ['Bus ticket', 'Transport', 550], ['Coffee', 'Food', 900], ['Cinema', 'Entertainment', 1600], ['Clothes', 'Shopping', 4200], ['Dinner', 'Food', 2400], ['Taxi', 'Transport', 1450]];
  for (let back = 8; back >= 0; back--) {
    const first = new Date(today.getFullYear(), today.getMonth() - back, 1), days = new Date(first.getFullYear(), first.getMonth() + 1, 0).getDate();
    for (let day = 1, i = back; day <= days && !(back === 0 && day > today.getDate()); day += 2, i++) {
      const date = iso(new Date(first.getFullYear(), first.getMonth(), day));
      const [text, category, cents] = usual[(i * 3 + day) % usual.length];
      state.expenses.push({ id: id(), date, text, category, cents: Math.round(cents * (0.8 + ((i * 7 + day * 5) % 11) / 20) * (1.18 - back * 0.02)) });
      if (day === 1) state.expenses.push({ id: id(), date, text: 'Rent', category: 'Housing', cents: 62000 });
    }
  }
  const group = (code, name, names, rows) => {
    const people = names.map((n, i) => ({ id: `${code}person`.slice(0, 7) + i, name: n, pay: {}, edited: 1 })), ids = people.map((p) => p.id);
    const expenses = rows.map(([ago, text, category, cents, payer, who]) => {
      const values = Object.fromEntries(ids.map((p, i) => [p, who.includes(i) ? 1 : 0]));
      return { id: id(), edited: 1, date: daysAgo(ago), text, category, cents, paidBy: ids[payer], how: 'equal', values, shares: split(cents, 'equal', values) };
    });
    state.groups.push({ id: `${code}groups`.slice(0, 8), name, edited: 1, currency: 'USD', me: ids[0], people, expenses, payments: [] });
  };
  group('la', 'Lake trip', ['Alex', 'Mia', 'Leo', 'Ana'], [
    [6, 'Cabin, two nights', 'Housing', 36000, 1, [0, 1, 2, 3]], [5, 'Fuel', 'Transport', 5240, 0, [0, 1, 2, 3]],
    [5, 'Food for the grill', 'Food', 8815, 2, [0, 1, 2, 3]], [4, 'Boat', 'Entertainment', 9000, 0, [0, 2, 3]]]);
  group('ho', 'Apartment', ['Alex', 'Sam'], [[9, 'Internet', 'Utilities', 6000, 0, [0, 1]]]);
  state.budgets = { Food: 32000, Transport: 9000, Entertainment: 6000, Shopping: 12000 };
  const bill = (name, cents, category, days) => {
    const next = new Date(today.getFullYear(), today.getMonth(), today.getDate() + days);
    return { id: id(), name, cents, category, day: next.getDate(), paidMonth: next.getMonth() === today.getMonth() ? '' : iso(today).slice(0, 7) };
  };
  state.bills = [bill('Phone', 3500, 'Utilities', 3), bill('Music app', 1099, 'Entertainment', 8)];
  return state;
}
