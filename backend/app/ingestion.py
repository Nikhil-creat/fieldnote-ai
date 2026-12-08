import shutil
from pathlib import Path
from .config import S
from . import retrieval, vision, audio
from .chunking import chunks, chunk_segments
from .pii import redact

def ingest_pdf(path, source=None):
    import fitz
    from PIL import Image
    src = source or Path(path).stem
    S.pages_dir.mkdir(parents=True, exist_ok=True)
    img_pl, txt, txt_pl, imgs = [], [], [], []
    for n, page in enumerate(fitz.open(path), 1):
        fn = f"{src}_{n}.png"
        page.get_pixmap(dpi=S.pdf_dpi).save(str(S.pages_dir / fn))
        imgs.append(Image.open(S.pages_dir / fn).convert("RGB"))
        try:
            from .regions import chart_regions
            rg = chart_regions((S.pages_dir / fn).read_bytes())
        except Exception:
            rg = []
        img_pl.append({"modality": "page_image", "source": src, "page": n, "image_path": fn, "regions": rg})
        if S.ocr_pages:
            try:
                from .schematic import ocr_text
                for j, ch in enumerate(chunks(ocr_text((S.pages_dir / fn).read_bytes()))):
                    txt.append(ch); txt_pl.append({"modality": "manual_text", "source": src, "page": n, "chunk": 1000 + j, "text": ch, "ocr": True})
            except Exception:
                pass
        for j, ch in enumerate(chunks(page.get_text())):
            txt.append(ch); txt_pl.append({"modality": "manual_text", "source": src, "page": n, "chunk": j, "text": ch})
    retrieval.upsert("image", retrieval.emb_img(imgs), img_pl)
    for i in range(0, len(txt), 64):
        retrieval.upsert("text", retrieval.emb_text(txt[i:i + 64]), txt_pl[i:i + 64])
    return {"source": src, "pages": len(imgs), "text_chunks": len(txt)}

def ingest_photo(path):
    from PIL import Image
    p = Path(path); data = p.read_bytes()
    cnn = vision.classify(data)
    pl = {"modality": "job_photo", "source": p.name, "image_path": p.name}
    if cnn: pl.update(defect_class=cnn["defect_class"], severity=cnn["severity"])
    retrieval.upsert("image", retrieval.emb_img([Image.open(p).convert("RGB")]), [pl])
    return {"source": p.name, "defect_class": pl.get("defect_class")}

def ingest_audio(path):
    p = Path(path)
    cs = chunk_segments(audio.transcribe(str(p)))
    pls = [{"modality": "support_audio", "source": p.name, "chunk": i, "t0": c["t0"], "t1": c["t1"], "text": redact(c["text"])} for i, c in enumerate(cs)]
    if pls: retrieval.upsert("text", retrieval.emb_text([x["text"] for x in pls]), pls)
    return {"source": p.name, "segments": len(pls)}
