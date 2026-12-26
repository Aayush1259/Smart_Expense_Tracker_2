import assert from 'node:assert/strict';
import test from 'node:test';
import { readReceipt } from '../docs/receipt.js';

const today = '2026-12-25';

test('finds the shop, date and total', () => {
  const text = 'GREEN TABLE CAFE\n12/20/2026 18:04\nNoodle bowl 14.50\nSubtotal 39.00\nTax 3.90\nTOTAL $42.90\nCash 50.00\nChange 7.10';
  assert.deepEqual(readReceipt(text, { today }), { store: 'GREEN TABLE CAFE', date: '2026-12-20', cents: 4290, sure: true });
});

test('is not fooled by other totals', () => {
  assert.equal(readReceipt('Shop\nTotal items 12.00\nSub-total 8.00\nTotal 9.10\nTotal tax 1.10', { today }).cents, 910);
  assert.equal(readReceipt('Shop\nTOTAL\n1,234.50\nThank you', { today }).cents, 123450);
  assert.equal(readReceipt('Shop\nTotal 60.00\nDiscount 5.00\nAmount due 55.00', { today }).cents, 5500);
});

test('says when it is guessing', () => {
  assert.deepEqual(readReceipt('Corner Store\nMilk 3.20\nBread 4.10', { today }), { store: 'Corner Store', date: null, cents: 410, sure: false });
  assert.equal(readReceipt('', { today }).cents, 0);
});

test('reads dates in both orders and never in the future', () => {
  const date = (text, dayFirst) => readReceipt(text, { dayFirst, today }).date;
  assert.equal(date('03/04/2026', false), '2026-03-04');
  assert.equal(date('03/04/2026', true), '2026-04-03');
  assert.equal(date('25/12/2025', false), '2025-12-25');
  assert.equal(date('05 MAR 2026', true), '2026-03-05');
  assert.equal(date('Mar 5, 2026', false), '2026-03-05');
  assert.equal(date('2027-01-01', false), null);
  assert.equal(date('31/02/2026', true), null);
});
