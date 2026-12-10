# FieldNote AI (master)

| Part | Where | Hosting |
|---|---|---|
| Site, PWA, offline queue | `public/` | Cloudflare Pages (free) |
| Instant AI diagnosis (Gemini, Groq, Anthropic, vision, fallback) and BMS analysis | `functions/api/` | Cloudflare Pages Functions (free) |
| Knowledge-base diagnosis: Qdrant retrieval, RRF, reranker, LangGraph agents, CNN + Grad-CAM, audio ingestion, JWT roles, SSE, metrics, eval | `backend/` | Hugging Face Docker Space, VPS, or your PC |

The site works with the Functions alone. Tick "Search my ingested manuals" once the backend is connected.

## Add-ons in this version
Voice input, read-aloud, sunlight mode, work-order download and print, Grad-CAM and citation display, helpful / not helpful feedback, SEO tags, `llms.txt`, Cloudflare Workers AI as a free extra provider (add a Workers AI binding named `AI` under Pages Settings, Bindings), feedback and audit database with `/api/stats`, an MCP server (`backend/mcp_server.py`), a synthetic demo manual generator, repo hygiene files, and Dependabot.
Project description, topics and resume bullets are in `docs/PROJECT.md`.

## Round 3 additions
Nameplate and wiring-diagram reader (`/api/schematic`, RapidOCR + OpenCV), chart-region detection at ingestion, caption-only baseline (`scripts/build_caption_index.py`) and a benchmark that writes `public/benchmark.json` for `/benchmark.html`, an admin console at `/admin.html` (login, stats, feedback export, file ingestion), Prometheus + Grafana (`docker compose --profile obs up`, see `ops/`), and optional OpenTelemetry (`requirements-obs.txt`, set `OTEL_EXPORTER_OTLP_ENDPOINT`).
Benchmark flow: ingest PDFs, `python scripts/build_caption_index.py`, `python -m eval.run_benchmark`, commit `public/benchmark.json`, push.
Admin console needs the backend URL in `CORS_ORIGINS`.

## Round 4 additions
Evidence viewer on the site (manual pages with highlighted chart regions, job photos, call audio that starts at the cited time) served through `/api/rag/media/*`, OCR of printed text inside page images so chart numbers become searchable (`OCR_PAGES=1`, default; use `OCR_PAGES=0` for the pure-vision benchmark), and an auto-deploy workflow for the backend (`deploy-backend.yml`).
Backend auto-deploy: create a Hugging Face Space (Docker, blank), add a write token as GitHub secret `HF_TOKEN` and the Space name as GitHub variable `HF_SPACE` (Settings, Secrets and variables, Actions). Every push that changes `backend/` redeploys it.

## Optional: deploy to Cloudflare from GitHub Actions
`deploy-cloudflare.yml` deploys `public/` and `functions/` with Wrangler. Create an API token (Cloudflare dashboard, My Profile, API Tokens, template "Edit Cloudflare Workers" or a custom token with Cloudflare Pages: Edit) and add GitHub secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`. Run it from the Actions tab, or set variable `CF_DEPLOY=1` to deploy on every push. API keys for the AI providers still go in Cloudflare Pages, Settings, Variables and Secrets. Skip this if you connected the repo in the Cloudflare dashboard.

## Round 5 additions
Safety-bypass guardrail (refuses requests to jumper or disable safety controls before any model is called, in both the Functions and the backend), follow-up question chips, and an offline superheat and subcooling calculator (`public/tools.js`, section "Quick tools"). The guardrail is a keyword rule, so treat it as a first line of defence, not a guarantee.

## Step A: keys (free where noted)
Gemini (free): aistudio.google.com/apikey. Groq (free): console.groq.com/keys. Anthropic: console.anthropic.com (paid credits). One key is enough. Free-tier limits change.

## Step B: GitHub from Termux
```bash
pkg update -y && pkg install -y git openssh unzip gh
termux-setup-storage                       # allow storage access once
cd ~ && unzip ~/storage/downloads/fieldnote-ai-master.zip && cd fieldnote-ai
git config --global user.name "Nikhil Chary Sriramoju"
git config --global user.email "sriramojunikhil66@gmail.com"
gh auth login                              # GitHub.com, HTTPS, "Login with a web browser" or paste a token
git init -b main && git add . && git commit -m "FieldNote AI master"
gh repo create fieldnote-ai --public --source=. --push
```
If `gh` fails, create an empty repo on github.com, make a classic token with `repo` scope, then:
`git remote add origin https://github.com/Nikhil-creat/fieldnote-ai.git && git push -u origin main` (username, then token as password).

## Step C: Cloudflare Pages (front end + instant AI)
Workers & Pages, Create, Pages, Connect to Git, select the repo. Framework: None. Build command: empty. Output directory: `public`. Then Settings, Variables and Secrets: add `GEMINI_API_KEY`, `GROQ_API_KEY`, `ANTHROPIC_API_KEY` as secrets. Redeploy and open `/api/health`.

## Step D: backend (optional, enables manuals, photos, calls)
Hugging Face Space: new Space, SDK Docker, push the contents of `backend/` (its README front matter sets the port). In Space Settings add secrets from `backend/.env.example`. In Cloudflare add `BACKEND_URL` (the Space URL) and `BACKEND_API_KEY` (same value as `SERVICE_API_KEY`). Free Space disks are ephemeral, so use Qdrant Cloud free (`QDRANT_URL`, `QDRANT_API_KEY`) for vectors, and re-ingest after restarts, or use a VPS with a volume.
Local: `cd backend && docker compose up --build` (set `INSTALL_ML: "1"` for CNN and Whisper).
Ingest: `curl -H "Authorization: Bearer $TOKEN" -F f=@manual.pdf $URL/ingest/pdf` (get `$TOKEN` from `/auth/login`).
CNN: `python scripts/train_cnn.py ./dataset 5` (folders named as in `app/vision.py`), then place `hvac_cnn.pt` in `DATA_DIR`.
Demo corpus: `pip install pymupdf pillow && python scripts/generate_synthetic_corpus.py`, then `python -m app.cli pdf synthetic/synthetic_manual.pdf` and `python -m eval.run_benchmark`. Pages 76 and 112 only hold their numbers inside images, so expect low visual-only recall until you upgrade to SigLIP or ColPali embeddings. That gap is what the benchmark is meant to show.
MCP: add `{"mcpServers":{"fieldnote":{"command":"python","args":["mcp_server.py"],"cwd":"/path/to/backend"}}}` to your MCP client config.

## Known limits
CLIP ViT-B/32 cannot read dense charts; retrieval relies on page text plus the VLM reading the retrieved page image. Upgrade path: SigLIP or ColPali embeddings. Numeric audit checks numbers against text evidence only. Severity is 1 minus P(nominal). Backend model code is not run in CI; only pure logic is tested. Page images are served from `/media/pages`, so do not expose confidential manuals publicly.
