"""LangGraph diagnostic graph: triage -> cnn -> bms -> retrieve -> ground -> reflect (loop) -> safety -> work order."""
import asyncio, base64, io, operator, re, time
from typing import Annotated, TypedDict
from langgraph.graph import END, StateGraph
from . import bms as bmsmod, llm, retrieval, vision
from .config import S
from .util import fmt_ts

LANGS = {"en": "English", "te": "Telugu", "hi": "Hindi", "es": "Spanish"}
BRANDS = ["Carrier", "Trane", "Lennox", "York", "Daikin", "Rheem", "Goodman", "Mitsubishi", "Bard", "AAON"]
SAFETY = ("SAFETY FIRST: de-energize and apply lockout-tagout (OSHA 1910.147, NFPA 70E) before opening any panel. "
          "Discharge capacitors, verify zero voltage with a meter, and recover refrigerant per EPA 608 before opening the circuit.")
NUM = re.compile(r"(\d+(?:\.\d+)?)\s?(?:psig|psi|°\s?F|degF|F\b|VAC|V\b|µF|uF|ohms?|Ω|A\b|amps?)", re.I)

class State(TypedDict, total=False):
    query: str; provider: str; language: str; image: tuple; bms_rows: list
    meta: dict; cnn: dict; bms: dict; evidence: list; search_query: str
    answer: str; followups: list; confidence: float; unverified: list; retries: int; retry: bool
    provider_used: str; model_used: str; citations: list; workorder: dict
    trace: Annotated[list, operator.add]

def cite(e):
    p = e["payload"]
    if p["modality"] == "support_audio": return f"[Call {p['source']} @ {fmt_ts(p.get('t0', 0))}]"
    if p["modality"] == "job_photo": return f"[Site Photo {p['source']}]"
    return f"[{p['source']} p.{p.get('page')}]"

def view(e):
    p = e["payload"]; d = {"cite": cite(e), "modality": p["modality"], "score": round(e["score"], 4)}
    if p["modality"] == "page_image": d.update(image_url=f"/media/pages/{p['image_path']}", regions=p.get("regions", []))
    if p["modality"] == "job_photo": d["image_url"] = f"/media/photos/{p['image_path']}"
    if p["modality"] == "support_audio": d.update(audio_url=f"/media/audio/{p['source']}", t0=p.get("t0"))
    return d

def _page_img(path):
    from PIL import Image
    im = Image.open(S.pages_dir / path).convert("RGB"); im.thumbnail((1600, 1600))
    b = io.BytesIO(); im.save(b, "JPEG", quality=80)
    return ("image/jpeg", base64.b64encode(b.getvalue()).decode())

async def triage_agent(s):
    q = s["query"]
    r = re.search(r"R-?\s?(410A|454B|32|22|407C|134A)", q, re.I)
    t = re.search(r"(\d+(?:\.\d+)?)[\s-]?ton", q, re.I)
    meta = {"brand": next((b for b in BRANDS if b.lower() in q.lower()), None),
            "refrigerant": f"R-{r.group(1).upper()}" if r else None, "tonnage": float(t.group(1)) if t else None}
    return {"meta": meta, "search_query": q, "retries": 0, "retry": False, "trace": ["triage"]}

async def cnn_agent(s):
    if not s.get("image"): return {"trace": ["cnn: skipped (no photo)"]}
    res = await asyncio.to_thread(vision.classify, s["image"][2])
    if res is None: return {"trace": ["cnn: unavailable (no weights or torch)"]}
    return {"cnn": res, "trace": [f"cnn: {res['defect_class']} {res['confidence']}"]}

async def bms_agent(s):
    if not s.get("bms_rows"): return {"trace": ["bms: skipped (no log)"]}
    res = bmsmod.analyze(s["bms_rows"])
    return {"bms": res, "trace": [f"bms: {len(res['flags'])} flags"]}

async def retrieve_agent(s):
    img = s["image"][2] if s.get("image") else None
    try:
        ev = await asyncio.to_thread(retrieval.retrieve, s["search_query"], img, 20, 5)
        return {"evidence": ev, "trace": [f"retrieve: {len(ev)} items"]}
    except Exception as e:
        return {"evidence": [], "trace": [f"retrieve: error {type(e).__name__}"]}

async def ground_agent(s):
    ev = s.get("evidence", [])
    blocks = [f"{cite(e)} {e['payload']['text']}" for e in ev if e["payload"].get("text")]
    ctx = [f"Equipment: {s['meta']}"]
    if s.get("cnn"): ctx.append(f"CNN result: {s['cnn']['defect_class']} (conf {s['cnn']['confidence']}, severity {s['cnn']['severity']})")
    if s.get("bms"): ctx.append(f"BMS analysis: {s['bms']['summary']}")
    prompt = (f"Question: {s['query']}\n\n" + "\n".join(ctx) + "\n\nEvidence:\n" + ("\n".join(blocks) or "(none retrieved)") +
              "\n\nCite sources exactly as written. End with a final line: CONFIDENCE: <0.00-1.00>.")
    imgs = [_page_img(e["payload"]["image_path"]) for e in ev if e["payload"]["modality"] == "page_image"][:2]
    if s.get("image"): imgs.insert(0, (s["image"][0], s["image"][1]))
    lang = LANGS.get(s.get("language", "en"), "English")
    system = llm.SYSTEM if lang == "English" else f"{llm.SYSTEM}\nWrite the answer in {lang}. Keep units, part names and numbers in standard Latin notation."
    out = await llm.complete(prompt, imgs, s.get("provider", "auto"), system)
    m = re.search(r"CONFIDENCE:\s*([01](?:\.\d+)?)", out["text"], re.I)
    text = re.sub(r"\n?CONFIDENCE:.*$", "", out["text"], flags=re.I | re.M).strip()
    fm = re.search(r"\n?\s*FOLLOWUPS:\s*(.+)$", text, re.I | re.S)
    followups = [x.strip() for x in fm.group(1).split("|") if x.strip()][:3] if fm else []
    if fm: text = text[:fm.start()].strip()
    return {"answer": text, "followups": followups, "confidence": float(m.group(1)) if m else 0.5, "provider_used": out["provider"],
            "model_used": out["model"], "citations": [cite(e) for e in ev], "trace": [f"ground: {out['provider']} {out['ms']}ms"]}

async def reflect_agent(s):
    hay = s["query"] + " " + (s.get("bms") or {}).get("summary", "") + " " + " ".join(e["payload"].get("text", "") for e in s.get("evidence", []))
    unv = sorted({m.group(1) for m in NUM.finditer(s["answer"]) if m.group(1) not in hay})
    conf = max(0.0, s["confidence"] - 0.1 * min(len(unv), 3))
    retry = conf < 0.75 and s["retries"] < 2
    upd = {"confidence": round(conf, 2), "unverified": unv, "retry": retry, "trace": [f"reflect: conf {conf:.2f}, {len(unv)} unverified numbers" + (", retrying" if retry else "")]}
    if retry:
        upd["retries"] = s["retries"] + 1
        upd["search_query"] = (s["query"] + " " + " ".join(unv) + " specification table").strip()
    return upd

async def safety_agent(s):
    return {"answer": f"{SAFETY}\n\n{s['answer']}", "trace": ["safety: LOTO injected"]}

async def workorder_agent(s):
    wo = {"created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "equipment": s.get("meta"), "summary": s["answer"],
          "defect": {k: s["cnn"][k] for k in ("defect_class", "confidence", "severity")} if s.get("cnn") else None,
          "bms_flags": (s.get("bms") or {}).get("flags", []), "citations": s.get("citations", []),
          "confidence": s.get("confidence"), "unverified_numbers": s.get("unverified", []),
          "checklist": ["Lockout-tagout applied and verified", "Capacitors discharged", "Refrigerant recovered per EPA 608", "Readings recorded before and after repair"],
          "parts": [], "note": "Parts must be confirmed against the OEM parts list; none are inferred."}
    return {"workorder": wo, "trace": ["workorder: drafted"]}

def build():
    g = StateGraph(State)
    nodes = [("triage_agent", triage_agent), ("cnn_agent", cnn_agent), ("bms_agent", bms_agent), ("retrieve_agent", retrieve_agent),
             ("ground_agent", ground_agent), ("reflect_agent", reflect_agent), ("safety_agent", safety_agent), ("workorder_agent", workorder_agent)]
    for n, f in nodes: g.add_node(n, f)
    g.set_entry_point("triage_agent")
    for a, b in zip([n for n, _ in nodes[:6]], [n for n, _ in nodes[1:6]]): g.add_edge(a, b)
    g.add_conditional_edges("reflect_agent", lambda s: "retry" if s.get("retry") else "done", {"retry": "retrieve_agent", "done": "safety_agent"})
    g.add_edge("safety_agent", "workorder_agent"); g.add_edge("workorder_agent", END)
    return g.compile()
