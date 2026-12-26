import assert from 'node:assert/strict';
import test from 'node:test';
import { readAmount } from '../docs/logic.js';

test('works out what is typed in the amount', () => {
  const cases = { '25': 2500, '25.5': 2550, '12.50+8*2': 2850, '(12+9)/2': 1050, '48+20%': 5760, '50-10%': 4500, '200*15%': 3000, '12.50×3+20%': 4500, '10÷4': 250, '.5+.5': 100, '1.005*1': 101, '-5+10': 500, '2*(3+(4-1))': 1200, '0.1+0.2': 30, '1,000': 100000, '1,00,000.50': 10000050, '12,50': 1250, '1,200+12,5': 121250 };
  for (const [text, cents] of Object.entries(cases)) assert.equal(readAmount(text), cents, text);
});

test('refuses anything that is not a positive amount', () => {
  for (const text of ['', '0', '1.999', '5+', '+', '(5', '5)', '5//2', '5/0', '2-3', 'alert(1)', '5 6', '1..2', '9999999999', '%', '5%%'.repeat(2), '1,2,3', '1.234,50']) assert.throws(() => readAmount(text), undefined, text);
});
