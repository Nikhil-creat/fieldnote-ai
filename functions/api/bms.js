// POST /api/bms { rows:[{suction_psig, suction_temp_f, discharge_psig, liquid_temp_f}], refrigerant?:'R-410A' }
// Approximate R-410A pressure-temperature points (psig -> degF). Always confirm with the OEM PT chart.
const PT = [[48, 0], [78, 20], [101.6, 32], [118, 40], [142, 50], [170, 60], [214, 80], [263, 90], [317, 100], [365, 110], [418, 120], [475, 130]];
export function satTemp(psig) {
  let i = 1;
  while (i < PT.length - 1 && psig > PT[i][0]) i++;
  const [p0, t0] = PT[i - 1], [p1, t1] = PT[i];
  return t0 + ((psig - p0) * (t1 - t0)) / (p1 - p0);
}
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { 'content-type': 'application/json' } });
const stat = (a) => (a.length ? { avg: +(a.reduce((x, y) => x + y, 0) / a.length).toFixed(1), min: +Math.min(...a).toFixed(1), max: +Math.max(...a).toFixed(1) } : null);

export async function onRequestPost({ request }) {
  let b;
  try { b = await request.json(); } catch { return json({ error: 'Invalid JSON' }, 400); }
  if ((b.refrigerant || 'R-410A') !== 'R-410A') return json({ error: 'Only R-410A is supported in this build' }, 400);
  if (!Array.isArray(b.rows) || !b.rows.length || b.rows.length > 5000) return json({ error: 'rows must be 1-5000 items' }, 400);
  const sh = [], sc = [];
  for (const r of b.rows) {
    if (Number.isFinite(r.suction_psig) && Number.isFinite(r.suction_temp_f)) sh.push(r.suction_temp_f - satTemp(r.suction_psig));
    if (Number.isFinite(r.discharge_psig) && Number.isFinite(r.liquid_temp_f)) sc.push(satTemp(r.discharge_psig) - r.liquid_temp_f);
  }
  const S = stat(sh), C = stat(sc), flags = [];
  if (S && S.min < 5) flags.push('low superheat (flooding or icing risk)');
  if (S && S.max > 25) flags.push('high superheat (starved evaporator)');
  if (C && C.min < 4) flags.push('low subcooling (possible undercharge)');
  if (C && C.max > 20) flags.push('high subcooling (possible overcharge or restriction)');
  const fmt = (n, s) => (s ? `${n} avg ${s.avg}F (${s.min} to ${s.max})` : `${n} n/a`);
  const summary = `${b.rows.length} rows; ${fmt('superheat', S)}; ${fmt('subcooling', C)}; flags: ${flags.join(', ') || 'none'}. R-410A values are approximate.`;
  return json({ superheat: S, subcooling: C, flags, summary });
}
