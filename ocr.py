#!/usr/bin/env python3
"""OCR a folder of page scans with Google Document AI, one image per page.

    python3 ocr.py scans/ output/                 every image in the folder
    python3 ocr.py scans/ output/ 0021 0275-0292  only these pages (file names without extension)

For every page NNNN it writes:
    NNNN.json         the full Document AI response: layout, positions, confidence, languages
    NNNN.txt          the plain text
    NNNN.lines.jsonl  one row per printed line: text, box (0-1: x0 y0 x1 y1), confidence, languages

Pages that are already done are skipped, so the script can be stopped and started again.
"""
import json
import os
import re
import sys
import time
from pathlib import Path

# Your own Google Cloud project and Document OCR processor
PROJECT_ID = os.environ.get("DOCAI_PROJECT_ID", "your-project-id")
LOCATION = os.environ.get("DOCAI_LOCATION", "us")
PROCESSOR_ID = os.environ.get("DOCAI_PROCESSOR_ID", "your-processor-id")

MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".tif": "image/tiff", ".tiff": "image/tiff"}
RETRIES = 4


def select(scans, wanted):
    """Page images in name order; 'wanted' holds names or ranges such as 0275-0292."""
    pages = {p.stem: p for p in sorted(scans.iterdir()) if p.suffix.lower() in MIME}
    if not wanted:
        return list(pages.values())
    names = []
    for w in wanted:
        r = re.fullmatch(r"(\d+)-(\d+)", w)
        names += [str(i).zfill(len(r[1])) for i in range(int(r[1]), int(r[2]) + 1)] if r else [w]
    missing = [n for n in names if n not in pages]
    if missing:
        sys.exit("Not found in the scans folder: " + ", ".join(missing))
    return [pages[n] for n in dict.fromkeys(names)]


def text_of(doc, layout):
    return "".join(doc.text[int(s.start_index or 0):int(s.end_index)] for s in layout.text_anchor.text_segments)


def lines_of(doc):
    for page in doc.pages:
        for line in page.lines:
            v = line.layout.bounding_poly.normalized_vertices
            xs, ys = [p.x for p in v], [p.y for p in v]
            yield {
                "text": text_of(doc, line.layout).rstrip("\n"),
                "box": [round(n, 4) for n in (min(xs), min(ys), max(xs), max(ys))] if v else None,
                "conf": round(line.layout.confidence, 3),
                "langs": [lang.language_code for lang in line.detected_languages],
            }


def save(doc, out, name, documentai):
    for page in doc.pages:  # the response carries a copy of the scan, which we already have
        page.image = documentai.Document.Page.Image()
    (out / f"{name}.json").write_text(documentai.Document.to_json(doc, indent=0), encoding="utf-8")
    (out / f"{name}.txt").write_text(doc.text, encoding="utf-8")
    rows = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in lines_of(doc))
    (out / f"{name}.lines.jsonl").write_text(rows, encoding="utf-8")  # written last: marks the page as done


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    scans, out = Path(sys.argv[1]), Path(sys.argv[2])
    pages = select(scans, sys.argv[3:])
    if PROJECT_ID == "your-project-id" or PROCESSOR_ID == "your-processor-id":
        sys.exit("Set DOCAI_PROJECT_ID and DOCAI_PROCESSOR_ID first (see README).")

    from google.api_core.client_options import ClientOptions
    from google.cloud import documentai_v1 as documentai

    client = documentai.DocumentProcessorServiceClient(
        client_options=ClientOptions(api_endpoint=f"{LOCATION}-documentai.googleapis.com"))
    processor = client.processor_path(PROJECT_ID, LOCATION, PROCESSOR_ID)
    out.mkdir(parents=True, exist_ok=True)

    failed = []
    for n, page in enumerate(pages, 1):
        label = f"[{n}/{len(pages)}] {page.stem}"
        if (out / f"{page.stem}.lines.jsonl").exists():
            print(label, "already done")
            continue
        raw = documentai.RawDocument(content=page.read_bytes(), mime_type=MIME[page.suffix.lower()])
        for attempt in range(1, RETRIES + 1):
            try:
                doc = client.process_document(request=documentai.ProcessRequest(name=processor, raw_document=raw)).document
                save(doc, out, page.stem, documentai)
                print(label, "ok")
                break
            except Exception as e:
                print(label, f"error ({type(e).__name__}), attempt {attempt} of {RETRIES}")
                if attempt < RETRIES:
                    time.sleep(10 * attempt)
        else:
            failed.append(page.stem)
    if failed:
        sys.exit("Failed, run again to retry: " + ", ".join(failed))


if __name__ == "__main__":
    main()
