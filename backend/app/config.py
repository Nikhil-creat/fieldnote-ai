import os, secrets
from pathlib import Path

def _e(k, d=""): return os.environ.get(k, d)

def _users():
    out = {}
    for item in _e("AUTH_USERS").split(","):  # "name:password:role,name2:pw:role"
        p = item.strip().split(":")
        if len(p) == 3 and p[2] in ("field_tech", "lead_engineer", "admin"): out[p[0]] = (p[1], p[2])
    return out

class _S:
    data_dir = Path(_e("DATA_DIR", "./data"))
    pages_dir = data_dir / "pages"
    audio_dir = data_dir / "audio"
    photos_dir = data_dir / "photos"
    uploads_dir = data_dir / "uploads"
    jwt_secret = _e("JWT_SECRET") or secrets.token_hex(32)
    metrics_token = _e("METRICS_TOKEN")           # lets Prometheus scrape /metrics
    service_key = _e("SERVICE_API_KEY")          # used by the Cloudflare proxy
    auth_disabled = _e("AUTH_DISABLED") == "1"   # local development only
    users = _users()
    keys = {"gemini": _e("GEMINI_API_KEY"), "groq": _e("GROQ_API_KEY"), "anthropic": _e("ANTHROPIC_API_KEY")}
    models = {"gemini": _e("GEMINI_MODEL", "gemini-2.5-flash"), "groq": _e("GROQ_MODEL", "llama-3.3-70b-versatile"),
              "groq_vision": _e("GROQ_VISION_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct"),
              "anthropic": _e("ANTHROPIC_MODEL", "claude-sonnet-5-5")}
    qdrant_url = _e("QDRANT_URL"); qdrant_key = _e("QDRANT_API_KEY")
    pdf_dpi = int(_e("PDF_DPI", "150"))
    rerank = _e("RERANK", "1") == "1"
    ocr_pages = _e("OCR_PAGES", "1") == "1"      # index printed text found inside page images (set 0 for the pure-vision ablation)
    cnn_arch = _e("CNN_ARCH", "resnet18")
    whisper_model = _e("WHISPER_MODEL", "base.en")
    rate_per_min = int(_e("RATE_PER_MIN", "20"))
    cors = [o for o in _e("CORS_ORIGINS", "*").split(",") if o]

S = _S()
