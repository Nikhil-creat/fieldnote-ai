# Approximate R-410A pressure-temperature points (psig -> degF). Confirm with the OEM PT chart.
PT = [(48, 0), (78, 20), (101.6, 32), (118, 40), (142, 50), (170, 60), (214, 80), (263, 90), (317, 100), (365, 110), (418, 120), (475, 130)]

def sat_temp(psig):
    i = 1
    while i < len(PT) - 1 and psig > PT[i][0]: i += 1
    (p0, t0), (p1, t1) = PT[i - 1], PT[i]
    return t0 + (psig - p0) * (t1 - t0) / (p1 - p0)

def _stat(a):
    return {"avg": round(sum(a) / len(a), 1), "min": round(min(a), 1), "max": round(max(a), 1)} if a else None

def _num(v):
    return isinstance(v, (int, float)) and v == v

def analyze(rows):
    sh, sc = [], []
    for r in rows:
        if _num(r.get("suction_psig")) and _num(r.get("suction_temp_f")): sh.append(r["suction_temp_f"] - sat_temp(r["suction_psig"]))
        if _num(r.get("discharge_psig")) and _num(r.get("liquid_temp_f")): sc.append(sat_temp(r["discharge_psig"]) - r["liquid_temp_f"])
    S, C, flags = _stat(sh), _stat(sc), []
    if S and S["min"] < 5: flags.append("low superheat (flooding or icing risk)")
    if S and S["max"] > 25: flags.append("high superheat (starved evaporator)")
    if C and C["min"] < 4: flags.append("low subcooling (possible undercharge)")
    if C and C["max"] > 20: flags.append("high subcooling (possible overcharge or restriction)")
    f = lambda n, s: f"{n} avg {s['avg']}F ({s['min']} to {s['max']})" if s else f"{n} n/a"
    return {"superheat": S, "subcooling": C, "flags": flags,
            "summary": f"{len(rows)} rows; {f('superheat', S)}; {f('subcooling', C)}; flags: {', '.join(flags) or 'none'}. R-410A values are approximate."}
