"""python scripts/generate_synthetic_corpus.py
Creates synthetic/synthetic_manual.pdf (120 pages) and rewrites eval/dataset.jsonl to match.
Pages 76 and 112 hold their key numbers only inside chart images, so text extraction cannot answer them."""
import io, json
from pathlib import Path
import fitz
from PIL import Image, ImageDraw, ImageFont

def chart(title, lines):
    im = Image.new("RGB", (900, 520), "white"); d = ImageDraw.Draw(im); f = ImageFont.load_default(size=28)
    d.text((20, 16), title, fill="black", font=f)
    d.line([(80, 460), (860, 460)], fill="black", width=3); d.line([(80, 460), (80, 70)], fill="black", width=3)
    d.line([(80, 430), (250, 380), (420, 300), (600, 190), (840, 90)], fill=(200, 30, 30), width=5)
    for i, t in enumerate(lines): d.text((120, 90 + i * 42), t, fill=(20, 20, 160), font=f)
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()

TEXT_PAGES = {58: "Contactor wiring: the coil terminals A1 and A2 take 24 VAC from the control transformer.",
              97: "Superheat target: 8 to 12 F at design load. Below 5 F risks liquid flood-back."}
IMAGE_PAGES = {76: ("Figure 76 fan capacitor", ["Run capacitor: 45 uF", "Rated 440 VAC"]),
               112: ("Figure 112 high-pressure cutout", ["Cutout opens at 610 psig", "Resets at 420 psig"])}

def main():
    out = Path("synthetic"); out.mkdir(exist_ok=True)
    doc = fitz.open()
    for n in range(1, 121):
        page = doc.new_page(); page.insert_text((60, 60), f"Commercial RTU Service Manual, page {n}", fontsize=16)
        body = TEXT_PAGES.get(n, f"Section {n}: general maintenance notes. Inspect coils, fasteners and drain pans at each visit and record readings in the service log.")
        page.insert_textbox(fitz.Rect(60, 100, 540, 330), body, fontsize=11)
        if n in IMAGE_PAGES: page.insert_image(fitz.Rect(60, 340, 540, 620), stream=chart(*IMAGE_PAGES[n]))
    doc.save(out / "synthetic_manual.pdf")
    rows = [("Which terminals does the contactor coil use?", 58, False), ("What superheat target applies at design load?", 97, False),
            ("What is the high-pressure cutout opening pressure?", 112, True), ("What is the run capacitor rating on the condenser fan?", 76, True)]
    Path("eval").mkdir(exist_ok=True)
    with open("eval/dataset.jsonl", "w") as f:
        for q, p, v in rows: f.write(json.dumps({"question": q, "source": "synthetic_manual", "page": p, "visual_only": v}) + "\n")
    print("wrote", out / "synthetic_manual.pdf", "and eval/dataset.jsonl")

if __name__ == "__main__": main()
