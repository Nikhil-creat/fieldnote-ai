import io, uuid
from functools import lru_cache
from qdrant_client import QdrantClient, models
from .config import S
from .fusion import rrf

DIMS = {"text": 384, "image": 512, "caption": 384}   # bge-small-en-v1.5 and CLIP ViT-B/32

@lru_cache
def client():
    if S.qdrant_url:
        c = QdrantClient(url=S.qdrant_url, api_key=S.qdrant_key or None)
    else:
        S.data_dir.mkdir(parents=True, exist_ok=True)
        c = QdrantClient(path=str(S.data_dir / "qdrant"))
    for name, dim in DIMS.items():
        if not c.collection_exists(name):
            c.create_collection(name, vectors_config=models.VectorParams(size=dim, distance=models.Distance.COSINE))
            if S.qdrant_url:
                c.create_payload_index(name, "modality", models.PayloadSchemaType.KEYWORD)
    return c

@lru_cache
def _txt():
    from fastembed import TextEmbedding
    return TextEmbedding("BAAI/bge-small-en-v1.5")
@lru_cache
def _clip_t():
    from fastembed import TextEmbedding
    return TextEmbedding("Qdrant/clip-ViT-B-32-text")
@lru_cache
def _clip_i():
    from fastembed import ImageEmbedding
    return ImageEmbedding("Qdrant/clip-ViT-B-32-vision")
@lru_cache
def _ce():
    from fastembed.rerank.cross_encoder import TextCrossEncoder
    return TextCrossEncoder("Xenova/ms-marco-MiniLM-L-6-v2")

def emb_text(ts): return [v.tolist() for v in _txt().embed(ts)]
def emb_clip_text(ts): return [v.tolist() for v in _clip_t().embed(ts)]
def emb_img(pils): return [v.tolist() for v in _clip_i().embed(pils)]

def upsert(coll, vecs, payloads):
    pts = [models.PointStruct(
        id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{coll}:{p['modality']}:{p['source']}:{p.get('page', 0)}:{p.get('chunk', 0)}")),
        vector=v, payload=p) for v, p in zip(vecs, payloads)]
    if pts: client().upsert(coll, points=pts)

def search(coll, vec, k, modality):
    f = models.Filter(must=[models.FieldCondition(key="modality", match=models.MatchValue(value=modality))])
    pts = client().query_points(coll, query=vec, limit=k, query_filter=f).points
    return [{"id": str(p.id), "score": p.score, "payload": p.payload} for p in pts]

def _rerank(q, c):
    idx = [i for i, h in enumerate(c) if h["payload"].get("text")]
    if len(idx) < 2: return c
    scores = list(_ce().rerank(q, [c[i]["payload"]["text"] for i in idx]))
    order = [i for _, i in sorted(zip(scores, idx), reverse=True)]
    out = list(c)
    for slot, i in zip(idx, order): out[slot] = c[i]   # text hits reorder among their own slots
    return out

def retrieve(query, image_bytes=None, k=20, final=5):
    """Parallel per-modality search, RRF fusion, optional cross-encoder rerank of text hits."""
    branches = []
    tv = emb_text([query])[0]
    branches.append(search("text", tv, k, "manual_text"))
    branches.append(search("text", tv, k, "support_audio"))
    branches.append(search("image", emb_clip_text([query])[0], k, "page_image"))
    if image_bytes:
        from PIL import Image
        iv = emb_img([Image.open(io.BytesIO(image_bytes)).convert("RGB")])[0]
        branches.append(search("image", iv, k, "job_photo"))
    by, ranks = {}, []
    for b in branches:
        ranks.append([h["id"] for h in b])
        for h in b: by[h["id"]] = h
    cands = [by[i] for i, _ in rrf(ranks)[:max(final * 2, 10)]]
    if S.rerank: cands = _rerank(query, cands)
    return cands[:final]

def retrieve_caption(query, final=5):
    """Baseline for the ablation: search only VLM-written page captions (the 'captioning trap')."""
    return search("caption", emb_text([query])[0], final, "page_caption")
