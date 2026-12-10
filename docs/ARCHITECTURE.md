# Architecture

```mermaid
flowchart LR
  U[Technician: voice, photo, BMS CSV] --> W[Cloudflare Pages site and PWA]
  W -->|/api/diagnose| F[Pages Functions]
  F --> P{Provider router}
  P --> G[Gemini] & Q[Groq] & C[Workers AI] & A[Claude]
  W -->|/api/rag/*| X[Proxy with service key]
  X --> B[FastAPI backend]
  B --> L[LangGraph: triage, CNN, BMS, retrieve, ground, reflect, safety, work order]
  L --> V[(Qdrant: text, image, caption)]
  L --> M[Vision-language model]
  B --> S[(SQLite: audit, feedback)]
  B --> O[Prometheus, Grafana, OpenTelemetry]
```

## Data flow
1. Ingest: PDFs become 150 DPI page images (CLIP vectors, chart boxes, OCR text) plus text chunks; photos are classified by the CNN and embedded; calls are transcribed, redacted and chunked.
2. Ask: parallel search per modality, Reciprocal Rank Fusion, cross-encoder rerank of text hits, then a vision-language model reads the top page images.
3. Check: numbers in the answer are compared with the evidence, low confidence triggers up to two query rewrites, and lockout-tagout text is always prepended.

## Threat model (short)
- Provider keys live only in Cloudflare and backend secrets; the browser never sees them.
- Cross-origin POSTs to the Functions are rejected; the backend uses JWT roles, a service key for the proxy, and per-IP rate limits.
- Retrieved text, photo text and logs are treated as untrusted data in every prompt.
- Residual risks: public media URLs for ingested pages, regex-only PII redaction (names are not removed), and approximate R-410A tables.
