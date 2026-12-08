"""Nameplate and wiring-diagram reader: RapidOCR for labels, OpenCV Hough lines for wires, union-find for connectivity."""
import math, re

def connect(labels, segments, tol=12):
    """labels [{"text","box":[x0,y0,x1,y1]}], segments [(x1,y1,x2,y2)] -> sorted label pairs joined by a wire path.
    Limitation: a wire ending in the middle of another wire (T-junction) is not merged."""
    n = len(segments); parent = list(range(n))
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    ends = [((s[0], s[1]), (s[2], s[3])) for s in segments]
    near = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1]) <= tol
    for i in range(n):
        for j in range(i + 1, n):
            if any(near(a, b) for a in ends[i] for b in ends[j]): parent[find(i)] = find(j)
    touches = lambda box, pt: box[0] - tol <= pt[0] <= box[2] + tol and box[1] - tol <= pt[1] <= box[3] + tol
    comp = {}
    for i, e in enumerate(ends):
        for l in labels:
            if any(touches(l["box"], pt) for pt in e): comp.setdefault(find(i), set()).add(l["text"])
    pairs = set()
    for names in comp.values():
        ns = sorted(names)
        pairs.update((ns[a], ns[b]) for a in range(len(ns)) for b in range(a + 1, len(ns)))
    return sorted(pairs)

def extract(data: bytes):
    import cv2, numpy as np
    from rapidocr_onnxruntime import RapidOCR
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    res, _ = RapidOCR()(img)
    labels = []
    for box, text, _score in res or []:
        xs, ys = [p[0] for p in box], [p[1] for p in box]
        labels.append({"text": text.strip(), "box": [min(xs), min(ys), max(xs), max(ys)]})
    edges = cv2.Canny(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 50, 150)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=60, minLineLength=40, maxLineGap=6)
    segs = [tuple(int(v) for v in l[0]) for l in (lines if lines is not None else [])]
    plate = [l["text"] for l in labels if re.search(r"model|serial|mod\.|s/n|m/n|volt|hz", l["text"], re.I)]
    return {"labels": labels, "connections": connect(labels, segs), "nameplate_lines": plate}
