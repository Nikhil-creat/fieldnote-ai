import base64, re
_D = re.compile(r"^data:(image/(?:png|jpeg|webp|gif));base64,([A-Za-z0-9+/=]+)$")

def parse_data_url(d):
    m = _D.match(d or "")
    return (m.group(1), m.group(2), base64.b64decode(m.group(2))) if m else None

def fmt_ts(sec):
    sec = int(sec)
    return f"{sec // 60:02d}:{sec % 60:02d}"
