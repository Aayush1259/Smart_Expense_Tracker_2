import assert from 'node:assert/strict';
import test from 'node:test';
import { balances, settleUp, split } from '../docs/logic.js';
import { changes, merge, pack, unpack } from '../docs/invite.js';
import { sampleState } from '../docs/sample.js';
import { checkGroup, checkState, newId } from '../docs/store.js';

const copy = (x) => structuredClone(x);
const trip = () => { const { me, ...g } = sampleState().groups[0]; return { ...g, me: null }; };
const expense = (g, cents, edited, id = newId()) => {
  const values = Object.fromEntries(g.people.map((p) => [p.id, 1]));
  return { id, edited, date: '2026-12-01', text: 'Tea', category: 'Food', cents, paidBy: g.people[cents % g.people.length].id, how: 'equal', values, shares: split(cents, 'equal', values) };
};
const owed = (g) => balances(g.people.map((p) => p.id), g.expenses.filter((e) => !e.deleted), g.payments.filter((p) => !p.deleted).map((p) => [p.from, p.to, p.cents]));

test('an invite link gives back the same group', async () => {
  const g = trip();
  g.people[0].pay = { venmo: 'sample-name' };
  assert.deepEqual(await unpack(await pack(g, true)), g);
  assert.deepEqual((await unpack(await pack(g, false))).people[0].pay, {});
});

test('two people edit their own copies, and both end up with the same group', () => {
  for (let round = 0; round < 300; round++) {
    const a = trip(), b = copy(a);
    for (const g of [a, b]) for (let i = 0; i < 1 + (Math.random() * 6); i++) {
      const when = 2 + Math.floor(Math.random() * 5), at = Math.floor(Math.random() * g.expenses.length), pick = Math.random();
      if (pick < 0.5) g.expenses.push(expense(g, 1 + Math.floor(Math.random() * 9999), when));
      else if (pick < 0.8) g.expenses[at] = expense(g, 1 + Math.floor(Math.random() * 9999), when, g.expenses[at].id);
      else g.expenses[at] = { id: g.expenses[at].id, edited: when, deleted: true };
    }
    const one = merge(a, b), two = merge(b, a);
    assert.deepEqual(one.expenses, two.expenses);
    assert.deepEqual(owed(one), owed(two));
    assert.deepEqual(merge(one, b).expenses, one.expenses); // opening the same link twice changes nothing
    assert.equal(Object.values(owed(one)).reduce((x, y) => x + y, 0), 0);
    assert.ok(settleUp(owed(one)).length <= one.people.length - 1);
    assert.deepEqual(changes(one, two), { added: 0, changed: 0, deleted: 0, joined: 0, pay: [] });
  }
});

test('a changed payment name reaches the other phone, with a warning', () => {
  const a = trip(), b = copy(a);
  a.people[1].pay = { venmo: 'old-name', upi: 'mia@bank' };
  Object.assign(b.people[1], { pay: { venmo: 'new-name' }, edited: a.people[1].edited + 1 });
  b.people.push({ id: newId(), name: 'Zoe', pay: {}, edited: 1 });
  assert.deepEqual(merge(a, b).people.find((p) => p.id === a.people[1].id).pay, { venmo: 'new-name', upi: 'mia@bank' });
  assert.deepEqual(merge(a, b), merge(b, a));
  assert.deepEqual(changes(a, b), { added: 0, changed: 0, deleted: 0, joined: 1, pay: [a.people[1].name] });
});

test('a deleted expense does not come back', () => {
  const a = trip(), b = copy(a), { id } = a.expenses[0];
  a.expenses[0] = { id, edited: 5, deleted: true };
  assert.equal(merge(a, b).expenses.find((e) => e.id === id).deleted, true);
  assert.equal(merge(b, a).expenses.find((e) => e.id === id).deleted, true);
  assert.equal(changes(b, a).deleted, 1);
});

test('refuses damaged or dangerous data', async () => {
  const broken = [(g) => { g.expenses[0].cents += 1; }, (g) => { g.expenses[0].cents = -5; }, (g) => { g.expenses[0].paidBy = 'nobody00'; }, (g) => { g.people[0].id = '"><script>'; }, (g) => { g.people = []; }, (g) => { g.people[1].id = g.people[0].id; },
    (g) => { g.currency = 'XXX'; }, (g) => { g.expenses[0].category = '<img>'; }, (g) => { g.name = 'x'.repeat(500); }, (g) => { g.expenses[0].date = '2026-99-99'; }, (g) => { g.expenses[0].text = { toString: 1 }; }, (g) => { g.expenses = 'x'; }];
  for (const breakIt of broken) { const g = trip(); breakIt(g); assert.throws(() => checkGroup(g), undefined, String(breakIt)); }
  const g = trip();
  g.people[1].pay = { venmo: 'javascript:alert(1)', other: 'x' };
  g.extra = 'x';
  g.expenses[0].edited = 9e15; // a time in the future would win every merge
  const clean = checkGroup(g);
  assert.deepEqual(clean.people[1].pay, {});
  assert.equal('extra' in clean, false);
  assert.ok(clean.expenses[0].edited <= Date.now());
  for (const code of ['', 'abc', '!!!', (await pack(trip(), true)).slice(0, -20)]) await assert.rejects(unpack(code));
});

test('a backup opens again', () => {
  const state = sampleState(), { sample, ...rest } = state;
  assert.deepEqual(checkState(JSON.parse(JSON.stringify(state))), rest);
  assert.throws(() => checkState({ v: 2 }));
  assert.throws(() => checkState([]));
});

test('an invite with a list in place of a text is refused', async () => {
  // Such a group could be joined, and then the app stayed blank every time it was opened.
  const g = trip(), e = g.expenses.find((x) => !x.deleted);
  for (const bad of [{ date: [e.date] }, { id: [e.id] }]) assert.throws(() => checkGroup({ ...g, expenses: [{ ...e, ...bad }] }));
  assert.throws(() => checkGroup({ ...g, id: [g.id] }));
  assert.deepEqual(checkGroup({ ...g, people: g.people.map((p) => ({ ...p, pay: { venmo: ['some-name'] } })) }).people[0].pay, {});
});
