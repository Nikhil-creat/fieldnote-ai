// Offline rooftop calculators. R-410A pressure-temperature points are approximate; confirm with the OEM chart.
export const PT = [[48, 0], [78, 20], [101.6, 32], [118, 40], [142, 50], [170, 60], [214, 80], [263, 90], [317, 100], [365, 110], [418, 120], [475, 130]];
export function satTemp(psig) {
  let i = 1;
  while (i < PT.length - 1 && psig > PT[i][0]) i++;
  const [p0, t0] = PT[i - 1], [p1, t1] = PT[i];
  return t0 + ((psig - p0) * (t1 - t0)) / (p1 - p0);
}
export function calc(v) {
  const out = { flags: [] };
  if ([v.sp, v.st].every(Number.isFinite)) out.superheat = +(v.st - satTemp(v.sp)).toFixed(1);
  if ([v.dp, v.lt].every(Number.isFinite)) out.subcooling = +(satTemp(v.dp) - v.lt).toFixed(1);
  if (out.superheat < 5) out.flags.push('low superheat: flooding or icing risk');
  if (out.superheat > 25) out.flags.push('high superheat: starved evaporator');
  if (out.subcooling < 4) out.flags.push('low subcooling: possible undercharge');
  if (out.subcooling > 20) out.flags.push('high subcooling: possible overcharge or restriction');
  return out;
}
if (typeof document !== 'undefined') {
  const $ = (i) => document.getElementById(i);
  const n = (i) => parseFloat($(i)?.value);
  $('tcalc')?.addEventListener('click', () => {
    const r = calc({ sp: n('t-sp'), st: n('t-st'), dp: n('t-dp'), lt: n('t-lt') });
    const lines = [];
    if (r.superheat !== undefined) lines.push(`Superheat: ${r.superheat} F`);
    if (r.subcooling !== undefined) lines.push(`Subcooling: ${r.subcooling} F`);
    if (Number.isFinite(n('t-pt'))) lines.push(`Saturation at ${n('t-pt')} psig: ${satTemp(n('t-pt')).toFixed(1)} F`);
    lines.push(...r.flags.map((f) => 'Flag: ' + f));
    $('tout').textContent = (lines.length ? lines.join('\n') : 'Enter at least one pair of readings.') + '\nR-410A only. Values are approximate; confirm with the OEM chart.';
  });
}
