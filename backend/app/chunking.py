def chunks(text, size=900, overlap=100):
    text = " ".join(text.split())
    out, i = [], 0
    while i < len(text):
        out.append(text[i:i + size])
        if i + size >= len(text): break
        i += size - overlap
    return out

def chunk_segments(segs, window=45.0, step=35.0):
    """Overlapping time windows (45s window, 10s overlap) over [{start,end,text}] segments."""
    if not segs: return []
    end = max(s["end"] for s in segs)
    out, t = [], 0.0
    while t < end:
        part = [s for s in segs if s["end"] > t and s["start"] < t + window]
        if part: out.append({"t0": round(t, 1), "t1": round(min(t + window, end), 1), "text": " ".join(s["text"] for s in part)})
        if t + window >= end: break
        t += step
    return out
