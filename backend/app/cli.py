"""python -m app.cli pdf|photo|audio <path>   (batch ingestion without the HTTP API)"""
import sys
from pathlib import Path
from . import ingestion

def main():
    kind, target = sys.argv[1], Path(sys.argv[2])
    fn = {"pdf": ingestion.ingest_pdf, "photo": ingestion.ingest_photo, "audio": ingestion.ingest_audio}[kind]
    for p in ([target] if target.is_file() else sorted(x for x in target.iterdir() if x.is_file())):
        print(fn(str(p)))

if __name__ == "__main__": main()
