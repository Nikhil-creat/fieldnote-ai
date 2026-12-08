import base64, io
from functools import lru_cache
from .config import S

CLASSES = sorted(["compressor_terminal_burn", "evaporator_coil_icing", "capacitor_swelling", "contactor_pitting",
                  "refrigerant_oil_leak", "fan_blade_crack", "filter_clogging", "nominal_condition"])

@lru_cache
def _model():
    p = S.data_dir / "hvac_cnn.pt"
    if not p.exists(): return None
    try:
        import torch, torchvision
    except ImportError:
        return None
    m = getattr(torchvision.models, S.cnn_arch)(weights=None)
    m.fc = torch.nn.Linear(m.fc.in_features, len(CLASSES))
    m.load_state_dict(torch.load(p, map_location="cpu"))
    return m.eval()

def classify(data: bytes):
    """Returns defect class, confidence, severity (1 - P(nominal)) and a Grad-CAM overlay, or None without weights/torch."""
    m = _model()
    if m is None: return None
    import numpy as np, torch
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert("RGB").resize((224, 224))
    mean, std = np.array([.485, .456, .406], "float32"), np.array([.229, .224, .225], "float32")
    x = torch.from_numpy(((np.asarray(im, "float32") / 255 - mean) / std).transpose(2, 0, 1)).unsqueeze(0)
    acts, grads = [], []
    def fwd(_m, _i, o):
        acts.append(o); o.register_hook(lambda g: grads.append(g))
    h = m.layer4.register_forward_hook(fwd)
    try:
        out = m(x); probs = out.softmax(1)[0]; c = int(probs.argmax())
        m.zero_grad(); out[0, c].backward()
    finally:
        h.remove()
    w = grads[0].mean((2, 3), keepdim=True)
    cam = torch.relu((w * acts[0]).sum(1))[0].detach().numpy()
    cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
    heat = Image.fromarray((cam * 255).astype("uint8")).resize(im.size)
    red = Image.merge("RGB", (heat, Image.new("L", im.size, 0), Image.new("L", im.size, 0)))
    buf = io.BytesIO(); Image.blend(im, red, 0.45).save(buf, "PNG")
    return {"defect_class": CLASSES[c], "confidence": round(float(probs[c]), 3),
            "severity": round(1 - float(probs[CLASSES.index("nominal_condition")]), 2),
            "heatmap_png_b64": base64.b64encode(buf.getvalue()).decode()}
