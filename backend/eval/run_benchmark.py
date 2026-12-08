"""python -m eval.run_benchmark [dataset.jsonl] [../public/benchmark.json]
Compares FieldNote late fusion with the caption-only baseline (run scripts/build_caption_index.py first, otherwise the baseline is skipped).
Dataset lines: {"question", "source", "page", "visual_only"?}. Writes the JSON that /benchmark.html reads. Exits 1 if fusion p95 > 6s."""
import json, sys, time
from app import retrieval

def pct(a, p): a = sorted(a); return a[min(len(a) - 1, int(len(a) * p / 100))]

def run(rows, fn):
    allr, vis, lat = [], [], []
    for r in rows:
        t = time.time(); res = fn(r["question"]); lat.append((time.time() - t) * 1000)
        ok = any(h["payload"].get("source") == r["source"] and h["payload"].get("page") == r["page"] for h in res)
        allr.append(ok)
        if r.get("visual_only"): vis.append(ok)
    rec = lambda a: round(sum(a) / len(a), 3) if a else None
    return {"recall_all": rec(allr), "recall_visual": rec(vis), "p50": round(pct(lat, 50)), "p95": round(pct(lat, 95)), "p99": round(pct(lat, 99))}

def main(path="eval/dataset.jsonl", out="../public/benchmark.json"):
    rows = [json.loads(l) for l in open(path) if l.strip()]
    fusion = run(rows, lambda q: retrieval.retrieve(q, None, 20, 5))
    try:
        base = run(rows, lambda q: retrieval.retrieve_caption(q, 5))
        if base["recall_all"] is None: base = None
    except Exception:
        base = None
    doc = {"generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "questions": len(rows), "visual_questions": sum(bool(r.get("visual_only")) for r in rows), "fusion": fusion, "caption": base}
    json.dump(doc, open(out, "w"), indent=1)
    print(json.dumps(doc, indent=1))
    sys.exit(0 if fusion["p95"] < 6000 else 1)

if __name__ == "__main__": main(*sys.argv[1:])
