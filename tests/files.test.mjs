import assert from 'node:assert/strict';
import test from 'node:test';
import { parseCsv, readBankFile, toCsv } from '../docs/files.js';

test('reads a bank file and never adds a line twice', () => {
  const file = 'Date,Description,Amount\n12/01/2026,"CAFE, MAIN ST",-4.50\n12/01/2026,"CAFE, MAIN ST",-4.50\n2026-12-02,PAYROLL,900.00\nbad,LINE,-1.00\n12/03/2026,TAXI,"-1,020.00"';
  const first = readBankFile(file, []);
  assert.deepEqual(first.added.map((e) => e.cents), [450, 450, 102000]);
  assert.equal(first.skipped, 2);
  assert.deepEqual([readBankFile(file, first.added).added.length, readBankFile(file, first.added).repeated], [0, 3]);
});

test('knows both ways banks write spending, and asks for the right columns', () => {
  assert.equal(readBankFile('Transaction Date,Merchant,Debit\n12/01/2026,SHOP,25.00\n12/02/2026,REFUND,-5.00', []).added[0].cents, 2500);
  assert.throws(() => readBankFile('a,b\n1,2', []));
});

test('reads 05/12 the way the rest of the file is written', () => {
  const dates = (lines, prefer) => readBankFile(`Date,Description,Amount\n${lines.map((d) => `${d},SHOP,5`).join('\n')}`, [], prefer).added.map((e) => e.date);
  assert.deepEqual(dates(['05/12/2026', '25/12/2026']), ['2026-12-05', '2026-12-25']);
  assert.deepEqual(dates(['05/12/2026', '12/25/2026'], true), ['2026-05-12', '2026-12-25']);
  assert.deepEqual([dates(['05-12-2026']), dates(['05-12-2026'], true)], [['2026-05-12'], ['2026-12-05']]);
  assert.deepEqual(dates(['1 Dec 2026', '02-Dec-26', '31 Feb 2026', '5 Xyz 2026']), ['2026-12-01', '2026-12-02']);
});

test('reads a file from the desktop app, and leaves out impossible amounts', () => {
  const file = 'ID,Date,Amount (₹),Category,Description\n1,2026-12-01,"₹1,234.50",Housing,Lunch\n2,2026-12-01,999999999999,Food,X';
  const { added, skipped } = readBankFile(file, []);
  assert.deepEqual([added, skipped], [[{ date: '2026-12-01', text: 'Lunch', cents: 123450, category: 'Housing' }], 1]);
});

test('a saved file reads back the same, and a formula stays text', () => {
  const rows = [['Date', 'Text'], ['2026-12-01', 'Tea, "hot"\nand big']];
  assert.deepEqual(parseCsv(toCsv(rows)), rows);
  assert.equal(toCsv([['=1+1']]), "'=1+1");
});
