// Run: node --test tests/*.test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { balances, categoryChances, forecast, isUnusuallyHigh, settleUp, split, suggestCategory, toCents } from '../docs/logic.js';

const read = (path) => JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
const cases = read('split_cases.json');
const model = read('../docs/model.json');

test('splits and settles exactly like the Python app', () => {
  for (const c of cases.split) assert.deepEqual(split(c.total, c.how, c.values), c.shares);
  for (const c of cases.refused) assert.throws(() => split(c.total, c.how, c.values));
  for (const c of cases.settle) assert.deepEqual(settleUp(c.balances), c.payments);
});

test('suggests the same categories as the Python model', () => {
  for (const c of read('model_cases.json')) {
    const [best] = categoryChances(model, c.text);
    assert.ok(Math.abs(best.chance - c.chance) < 0.03, `${c.text}: ${best.chance} and ${c.chance}`);
    if (c.chance > 0.55) assert.equal(best.name, c.category, c.text);
  }
  assert.equal(suggestCategory(model, 'zzqx'), null);
});

test('payments clear every balance', () => {
  const people = ['You', 'Mia', 'Leo'];
  const expenses = [{ paidBy: 'You', shares: split(10000, 'equal', { You: 1, Mia: 1, Leo: 1 }) }, { paidBy: 'Leo', shares: { Mia: 777 } }];
  const payments = settleUp(balances(people, expenses));
  assert.deepEqual(Object.values(balances(people, expenses, payments)), [0, 0, 0]);
});

test('warnings, forecast and amounts', () => {
  const past = [18, 20, 22, 15, 30, 12, 25, 19, 21, 17, 16, 24];
  assert.equal(isUnusuallyHigh(200, past), true);
  assert.equal(isUnusuallyHigh(1, past), false);
  assert.equal(isUnusuallyHigh(200, past.slice(0, 9)), false);
  assert.equal(forecast([1, 2, 3]), null);
  assert.ok(Math.abs(forecast([100, 110, 120, 130, 140, 150, 160]).amount - 170) < 1e-6);
  assert.equal(toCents('19.99'), 1999);
  for (const bad of ['', 'abc', '-5', '1.999', '1e3']) assert.throws(() => toCents(bad));
});
