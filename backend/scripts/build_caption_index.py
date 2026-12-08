"""Baseline for the ablation: caption every rasterized page with a VLM and index the captions as text.
Costs one VLM call per page. Run after ingesting PDFs:  python scripts/build_caption_index.py"""
import asyncio, base64, io, sys
sys.path.insert(0, ".")
from PIL import Image
from app import llm, retrieval
from app.config import S

PROMPT = "Describe this service manual page as plain text for search indexing. Include every heading, label, number and unit you can read."

async def main():
    for png in sorted(S.pages_dir.glob("*.png")):
        src, page = png.stem.rsplit("_", 1)
        im = Image.open(png).convert("RGB"); im.thumbnail((1600, 1600))
        b = io.BytesIO(); im.save(b, "JPEG", quality=80)
        out = await llm.complete(PROMPT, [("image/jpeg", base64.b64encode(b.getvalue()).decode())])
        retrieval.upsert("caption", retrieval.emb_text([out["text"]]),
                         [{"modality": "page_caption", "source": src, "page": int(page), "text": out["text"]}])
        print("captioned", png.name); await asyncio.sleep(1)

if __name__ == "__main__": asyncio.run(main())
