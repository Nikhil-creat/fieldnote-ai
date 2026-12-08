import test from 'node:test';
import assert from 'node:assert/strict';
import { onRequestPost, satTemp } from '../functions/api/bms.js';
test('satTemp interpolates', () => assert.equal(Math.round(satTemp(118)), 40));
test('superheat and subcooling', async () => {
  const req = new Request('http://x/api/bms', { method: 'POST', body: JSON.stringify({ rows: [{ suction_psig: 118, suction_temp_f: 50, discharge_psig: 317, liquid_temp_f: 90 }] }) });
  const j = await (await onRequestPost({ request: req })).json();
  assert.equal(Math.round(j.superheat.avg), 10);
  assert.equal(Math.round(j.subcooling.avg), 10);
});
