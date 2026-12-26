import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const file = (name) => readFileSync(new URL(`../docs/${name}`, import.meta.url));
const manifest = JSON.parse(file('app.webmanifest'));

test('every picture for installing exists and has the size it says', () => {
  for (const { src, sizes } of [...manifest.icons, ...manifest.screenshots].filter((p) => p.src.endsWith('.png'))) {
    const png = file(src);
    assert.equal(`${png.readUInt32BE(16)}x${png.readUInt32BE(20)}`, sizes, src);
  }
});

test('every file the app needs is kept for use without internet', () => {
  const kept = file('offline.js').toString().match(/FILES = \[(.*?)\]/s)[1], seen = new Set();
  const follow = (name) => {
    if (seen.has(name)) return;
    seen.add(name);
    assert.ok(kept.includes(`'${name}'`), name);
    for (const [, next] of file(name).toString().matchAll(/from '\.\/([^']+)'/g)) follow(next);
  };
  follow('app.js');
  assert.ok(seen.size > 8);
});
