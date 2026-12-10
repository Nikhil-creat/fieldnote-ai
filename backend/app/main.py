import asyncio, json, re, time, uuid
from pathlib import Path
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, Histogram, generate_latest
from pydantic import BaseModel, Field
from . import agents, bms as bmsmod, guard, ingestion, llm, schematic, security, store, telemetry, util
from .config import S

for d in (S.pages_dir, S.audio_dir, S.photos_dir, S.uploads_dir): d.mkdir(parents=True, exist_ok=True)
app = FastAPI(title="FieldNote AI", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=S.cors, allow_methods=["*"], allow_headers=["*"])
for route, d in (("pages", S.pages_dir), ("audio", S.audio_dir), ("photos", S.photos_dir)):
    app.mount(f"/media/{route}", StaticFiles(directory=d), name=route)   # audio supports HTTP range requests
telemetry.setup(app)
GRAPH = agents.build()
LAT = Histogram("fieldnote_ask_seconds", "End-to-end /api/ask latency")
field = security.require("field_tech", "lead_engineer")
lead = security.require("lead_engineer")

class Ask(BaseModel):
    query: str = Field(min_length=1, max_length=6000)
    provider: str = "auto"
    language: str = "en"
    image: str | None = None
    bms_rows: list[dict] | None = Field(default=None, max_length=5000)

class Login(BaseModel):
    username: str
    password: str

def _init(a):
    img = None
    if a.image:
        if len(a.image) > 4_000_000: raise HTTPException(413, "Image too large")
        img = util.parse_data_url(a.image)
        if not img: raise HTTPException(400, "Unsupported image")
    return {"query": a.query.strip(), "provider": a.provider, "language": a.language, "image": img, "bms_rows": a.bms_rows, "trace": []}

def _out(s, ms):
    return {"answer": s.get("answer", ""), "provider": s.get("provider_used"), "model": s.get("model_used"), "ms": ms,
            "confidence": s.get("confidence"), "citations": s.get("citations", []), "unverified": s.get("unverified", []), "followups": s.get("followups", []),
            "evidence": [agents.view(e) for e in s.get("evidence", [])], "cnn": s.get("cnn"), "bms": s.get("bms"),
            "workorder": s.get("workorder"), "trace": s.get("trace", [])}

@app.get("/health")
def health(): return {"ok": True, "providers": llm.configured(), "cnn_weights": (S.data_dir / "hvac_cnn.pt").exists()}

@app.get("/metrics")
def metrics(_=Depends(security.metrics_auth)): return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.post("/auth/login", dependencies=[Depends(security.rate_limit)])
def login(b: Login):
    role = security.check_login(b.username, b.password)
    if not role: raise HTTPException(401, "Bad credentials")
    return {"token": security.make_token(b.username, role), "role": role}

@app.post("/api/ask", dependencies=[Depends(security.rate_limit)])
async def ask(a: Ask, user=Depends(field)):
    if guard.blocked(a.query): return guard.response()
    t = time.time()
    try: s = await GRAPH.ainvoke(_init(a))
    except RuntimeError as e: raise HTTPException(502, str(e))
    ms = int((time.time() - t) * 1000); LAT.observe(ms / 1000)
    out = _out(s, ms)
    store.log_audit(user.get('sub', '?'), 'ask', out['provider'], ms, out['confidence'])
    return out

@app.post("/api/ask/stream", dependencies=[Depends(security.rate_limit)])
async def ask_stream(a: Ask, _=Depends(field)):
    if guard.blocked(a.query):
        async def blocked_gen():
            yield f"data: {json.dumps({'done': True, 'result': guard.response()})}\n\n"
        return StreamingResponse(blocked_gen(), media_type="text/event-stream")
    init = _init(a)
    async def gen():
        t, final = time.time(), dict(init)
        try:
            async for upd in GRAPH.astream(init, stream_mode="updates"):
                for node, val in upd.items():
                    final.update({k: v for k, v in val.items() if k != "trace"}); final["trace"] = final.get("trace", []) + val.get("trace", [])
                    yield f"data: {json.dumps({'node': node, 'ms': int((time.time() - t) * 1000), 'trace': val.get('trace', [])})}\n\n"
            yield f"data: {json.dumps({'done': True, 'result': _out(final, int((time.time() - t) * 1000))})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)[:200]})}\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")

@app.post("/api/bms", dependencies=[Depends(security.rate_limit)])
def bms_route(body: dict, _=Depends(field)):
    rows = body.get("rows")
    if not isinstance(rows, list) or not 0 < len(rows) <= 5000: raise HTTPException(400, "rows must be 1-5000 items")
    return bmsmod.analyze(rows)

async def _save(f: UploadFile, d: Path, exts):
    stem = re.sub(r"[^\w.-]", "_", Path(f.filename or "file").stem)[:40]
    ext = Path(f.filename or "").suffix.lower()
    if ext not in exts: raise HTTPException(400, f"Allowed types: {', '.join(sorted(exts))}")
    data = await f.read()
    if len(data) > 60_000_000: raise HTTPException(413, "File too large")
    p = d / f"{stem}{ext}" if d != S.uploads_dir else d / f"{uuid.uuid4().hex[:6]}_{stem}{ext}"
    p.write_bytes(data)
    return p, stem

@app.post("/ingest/pdf")
async def ingest_pdf(f: UploadFile = File(...), _=Depends(lead)):
    p, stem = await _save(f, S.uploads_dir, {".pdf"})
    return await asyncio.to_thread(ingestion.ingest_pdf, str(p), stem)

@app.post("/ingest/photo")
async def ingest_photo(f: UploadFile = File(...), _=Depends(lead)):
    p, _s = await _save(f, S.photos_dir, {".jpg", ".jpeg", ".png", ".webp"})
    return await asyncio.to_thread(ingestion.ingest_photo, str(p))

@app.post("/ingest/audio")
async def ingest_audio(f: UploadFile = File(...), _=Depends(lead)):
    p, _s = await _save(f, S.audio_dir, {".wav", ".mp3", ".m4a"})
    return await asyncio.to_thread(ingestion.ingest_audio, str(p))

class Feedback(BaseModel):
    rating: int = Field(ge=-1, le=1)
    query: str = Field(max_length=6000)
    answer: str = Field(max_length=12000)
    provider: str = ""
    note: str = Field("", max_length=500)

@app.post("/api/feedback", dependencies=[Depends(security.rate_limit)])
def feedback(b: Feedback, user=Depends(field)):
    store.add_feedback(user.get("sub", "?"), b.rating, b.query, b.answer, b.provider, b.note)
    return {"ok": True}

@app.get("/api/stats")
def stats(_=Depends(lead)): return store.stats()

@app.get("/api/feedback/export")
def feedback_export(_=Depends(lead)): return store.export_feedback()   # rating pairs for later fine-tuning or eval

@app.post("/api/schematic", dependencies=[Depends(security.rate_limit)])
async def schematic_route(f: UploadFile = File(...), _=Depends(field)):
    """OCR a nameplate or wiring diagram photo and return labels and wire connections."""
    data = await f.read()
    if len(data) > 8_000_000: raise HTTPException(413, "Image too large")
    return await asyncio.to_thread(schematic.extract, data)
