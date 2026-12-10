import test from 'node:test';
import assert from 'node:assert/strict';
import { satTemp as a, calc } from '../public/tools.js';
import { satTemp as b } from '../functions/api/bms.js';
test('client and server pressure tables agree', () => { for (const p of [30, 48, 100, 118, 200, 317, 475, 520]) assert.equal(a(p), b(p)); });
test('calculator', () => {
  const r = calc({ sp: 118, st: 50, dp: 317, lt: 90 });
  assert.equal(Math.round(r.superheat), 10); assert.equal(Math.round(r.subcooling), 10); assert.deepEqual(r.flags, []);
  assert.ok(calc({ sp: 118, st: 42, dp: NaN, lt: NaN }).flags.some((f) => f.includes('low superheat')));
});
