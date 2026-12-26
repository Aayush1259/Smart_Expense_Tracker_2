import assert from 'node:assert/strict';
import test from 'node:test';
import { APPS, appsFor, cleanName } from '../docs/pay.js';
import { validPay } from '../docs/store.js';

test('makes the payment links', () => {
  assert.equal(APPS.venmo.link('mia-b', 1274, 'USD', 'Lake & trip'), 'https://venmo.com/mia-b?txn=pay&amount=12.74&note=Lake%20%26%20trip');
  assert.equal(APPS.paypal.link('mia', 1200, 'EUR', ''), 'https://paypal.me/mia/12.00EUR');
  assert.equal(APPS.upi.link('mia@bank', 50000, 'INR', 'Trip', 'Mia B'), 'upi://pay?pa=mia@bank&pn=Mia%20B&am=500.00&cu=INR&tn=Trip');
});

test('offers only apps that use the currency of the group', () => {
  assert.deepEqual([appsFor('USD'), appsFor('INR'), appsFor('EUR')], [['venmo', 'paypal'], ['upi'], ['paypal']]);
});

test('keeps only the name, and refuses anything else', () => {
  assert.equal(cleanName('venmo', ' @mia-b '), 'mia-b');
  assert.equal(cleanName('venmo', 'https://venmo.com/u/mia-b'), 'mia-b');
  assert.equal(cleanName('paypal', 'paypal.me/mia/25'), 'mia');
  assert.equal(validPay('upi', 'mia@bank'), true);
  for (const bad of ['a b', 'x"onclick="', '../evil', '']) assert.equal(validPay('venmo', bad), false);
});
