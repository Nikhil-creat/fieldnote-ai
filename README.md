# FieldNote AI (master)

| Part | Where | Hosting |
|---|---|---|
| Site, PWA, offline queue | `public/` | Cloudflare Pages (free) |
| Instant AI diagnosis (Gemini, Groq, Anthropic, vision, fallback) and BMS analysis | `functions/api/` | Cloudflare Pages Functions (free) |
| Knowledge-base diagnosis: Qdrant retrieval, RRF, reranker, LangGraph agents, CNN + Grad-CAM, audio ingestion, JWT roles, SSE, metrics, eval | `backend/` | Hugging Face Docker Space, VPS, or your PC |

The site works with the Functions alone. Tick "Search my ingested manuals" once the backend is connected.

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
Benchmark: `python -m eval.run_benchmark` after editing `eval/dataset.jsonl`.

## Known limits
CLIP ViT-B/32 cannot read dense charts; retrieval relies on page text plus the VLM reading the retrieved page image. Upgrade path: SigLIP or ColPali embeddings. Numeric audit checks numbers against text evidence only. Severity is 1 minus P(nominal). Backend model code is not run in CI; only pure logic is tested. Page images are served from `/media/pages`, so do not expose confidential manuals publicly.
