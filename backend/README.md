---
title: FieldNote AI Backend
sdk: docker
app_port: 7860
---
# FieldNote AI backend (FastAPI)

Endpoints: `/health`, `/auth/login`, `/api/ask`, `/api/ask/stream` (SSE), `/api/bms`, `/ingest/{pdf,photo,audio}`, `/metrics`, `/media/*`.
Run locally: `pip install -r requirements.txt && AUTH_DISABLED=1 uvicorn app.main:app --port 7860`.
Tests: `python -m unittest discover -s tests`.
The front matter above lets this folder deploy as a Hugging Face Docker Space.
