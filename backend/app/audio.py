from .config import S
from .chunking import chunk_segments  # noqa: F401  (re-exported)

def transcribe(path):
    from faster_whisper import WhisperModel
    segs, _ = WhisperModel(S.whisper_model, compute_type="int8").transcribe(path, vad_filter=True)
    return [{"start": s.start, "end": s.end, "text": s.text.strip()} for s in segs]
