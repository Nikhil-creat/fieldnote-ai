# FieldNote AI: project description and keywords

**GitHub description (under 350 characters)**
Offline-capable multimodal diagnostic copilot for commercial HVAC: late-fusion RAG over manuals, job-site photos, support calls and BMS logs, with a defect CNN, LangGraph agents and Gemini/Groq/Claude routing.

**GitHub topics**
hvac, multimodal-ai, rag, retrieval-augmented-generation, langgraph, fastapi, qdrant, computer-vision, cnn, grad-cam, cloudflare-pages, pwa, gemini, groq, anthropic, mcp, ai-agents, field-service, predictive-maintenance, offline-first

**Short pitch**
Rooftop engineers photograph a fault, ask by voice and get a cited answer: the manual page, the similar past photo, the support-call timestamp, plus superheat and subcooling from the sensor log. Lockout-tagout steps come first on every answer.

**Long description**
FieldNote AI keeps manuals, photos, call audio and sensor logs in their own vector spaces instead of flattening them into captions. A LangGraph pipeline triages the question, runs a defect CNN with Grad-CAM, analyses BMS data, retrieves across modalities with Reciprocal Rank Fusion, has a vision-language model read the retrieved page, audits the numbers, retries when confidence is low, and drafts a work order. A Cloudflare Pages front end with an offline queue works on its own, and a FastAPI backend adds the knowledge base, roles, metrics and an MCP server.

**Resume bullets (edit to match what you have measured)**
- Built a multimodal RAG diagnostic assistant for HVAC with per-modality embeddings, RRF fusion and cross-encoder reranking, deployed on Cloudflare Pages with a FastAPI and Qdrant backend.
- Designed a 7-node LangGraph agent graph with a confidence-gated retry loop, numeric evidence audit and automatic safety-protocol injection.
- Added a provider router with automatic fallback across Gemini, Groq, Cloudflare Workers AI and Claude, an MCP server, JWT role-based access and an offline-first PWA.
