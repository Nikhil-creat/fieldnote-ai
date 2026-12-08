"""Chart and diagram region detection for rasterized manual pages (heuristic: closed ink blobs that contain a long straight line)."""
import cv2, numpy as np

def chart_regions(png: bytes, min_frac=0.04):
    """Returns normalized boxes [ymin, xmin, ymax, xmax]."""
    img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE)
    h, w = img.shape
    _, th = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (max(15, w // 40), max(15, h // 40)))
    cnts, _ = cv2.findContours(cv2.morphologyEx(th, cv2.MORPH_CLOSE, k), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in cnts:
        x, y, bw, bh = cv2.boundingRect(c)
        if bw * bh < min_frac * w * h or bw < w * 0.15 or bh < h * 0.08: continue
        edges = cv2.Canny(img[y:y + bh, x:x + bw], 50, 150)
        if cv2.HoughLinesP(edges, 1, np.pi / 180, 80, minLineLength=int(bw * 0.3), maxLineGap=5) is not None:
            out.append([round(y / h, 3), round(x / w, 3), round((y + bh) / h, 3), round((x + bw) / w, 3)])
    return sorted(out)
