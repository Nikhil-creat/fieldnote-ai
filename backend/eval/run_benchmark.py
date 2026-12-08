"""python -m eval.run_benchmark [eval/dataset.jsonl]
Each line: {"question": "...", "source": "<ingested pdf stem>", "page": 112}. Measures Recall@5 and retrieval latency; exits 1 if p95 > 6s."""
import json, sys, time
from app import retrieval

def pct(a, p): a = sorted(a); return a[min(len(a) - 1, int(len(a) * p / 100))]

def main(path="eval/dataset.jsonl"):
    rows = [json.loads(l) for l in open(path) if l.strip()]
    hits, lat = 0, []
    for r in rows:
        t = time.time(); res = retrieval.retrieve(r["question"], None, 20, 5); lat.append((time.time() - t) * 1000)
        hits += any(h["payload"].get("source") == r["source"] and h["payload"].get("page") == r["page"] for h in res)
    p50, p95, p99 = (pct(lat, p) for p in (50, 95, 99))
    print(f"| Metric | Value |\n|---|---|\n| Questions | {len(rows)} |\n| Recall@5 | {hits / len(rows):.2f} |\n| Retrieval p50/p95/p99 ms | {p50:.0f} / {p95:.0f} / {p99:.0f} |")
    sys.exit(0 if p95 < 6000 else 1)

if __name__ == "__main__": main(*sys.argv[1:])
