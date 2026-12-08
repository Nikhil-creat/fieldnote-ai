"""python -m eval.run_benchmark [eval/dataset.jsonl]
Each line: {"question", "source" (ingested pdf stem), "page", "visual_only"?}. Reports Recall@5 (overall and visual-only) and latency; exits 1 if p95 > 6s."""
import json, sys, time
from app import retrieval

def pct(a, p): a = sorted(a); return a[min(len(a) - 1, int(len(a) * p / 100))]

def main(path="eval/dataset.jsonl"):
    rows = [json.loads(l) for l in open(path) if l.strip()]
    res_all, res_vis, lat = [], [], []
    for r in rows:
        t = time.time(); res = retrieval.retrieve(r["question"], None, 20, 5); lat.append((time.time() - t) * 1000)
        ok = any(h["payload"].get("source") == r["source"] and h["payload"].get("page") == r["page"] for h in res)
        res_all.append(ok)
        if r.get("visual_only"): res_vis.append(ok)
    rec = lambda a: f"{sum(a) / len(a):.2f} ({len(a)} q)" if a else "n/a"
    p50, p95, p99 = (pct(lat, p) for p in (50, 95, 99))
    print(f"| Metric | Value |\n|---|---|\n| Recall@5 all | {rec(res_all)} |\n| Recall@5 visual-only | {rec(res_vis)} |\n| Retrieval p50/p95/p99 ms | {p50:.0f} / {p95:.0f} / {p99:.0f} |")
    sys.exit(0 if p95 < 6000 else 1)

if __name__ == "__main__": main(*sys.argv[1:])
