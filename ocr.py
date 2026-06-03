from pathlib import Path
import re
from tempfile import TemporaryDirectory
from time import sleep

from google.api_core.client_options import ClientOptions
from google.cloud import documentai
from pypdf import PdfReader, PdfWriter


PROJECT_ID = "your-project-id"
LOCATION = "us"
PROCESSOR_ID = "your-processor-id"
PDF_PATH = "document.pdf"
OUTPUT_PATH = "output.txt"
CHUNK_SIZE = 15
MAX_RETRIES = 3


def run_ocr() -> None:
    client = documentai.DocumentProcessorServiceClient(
        client_options=ClientOptions(api_endpoint=f"{LOCATION}-documentai.googleapis.com")
    )
    name = client.processor_path(PROJECT_ID, LOCATION, PROCESSOR_ID)

    input_path = Path(PDF_PATH)
    output_path = Path(OUTPUT_PATH)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    reader = PdfReader(str(input_path))
    page_count = len(reader.pages)
    completed_chunks = read_completed_chunks(output_path)

    with TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)

        for start in range(0, page_count, CHUNK_SIZE):
            end = min(start + CHUNK_SIZE, page_count)
            chunk_key = (start + 1, end)

            if chunk_key in completed_chunks:
                print(f"Skipping pages {start + 1}-{end}")
                continue

            chunk_pdf = tmp_path / f"pages_{start + 1}_{end}.pdf"
            write_pdf_chunk(reader, chunk_pdf, start, end)

            text = process_chunk_with_retries(client, name, chunk_pdf)
            marker = f"\n\n=== Pages {start + 1}-{end} ===\n\n"

            with output_path.open("a", encoding="utf-8") as handle:
                handle.write(marker)
                handle.write(text)

            print(f"Saved pages {start + 1}-{end}")


def write_pdf_chunk(reader: PdfReader, output_path: Path, start: int, end: int) -> None:
    writer = PdfWriter()
    for page_index in range(start, end):
        writer.add_page(reader.pages[page_index])

    with output_path.open("wb") as handle:
        writer.write(handle)


def process_chunk_with_retries(
    client: documentai.DocumentProcessorServiceClient,
    processor_name: str,
    pdf_path: Path,
) -> str:
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return process_chunk(client, processor_name, pdf_path)
        except Exception as exc:
            if attempt == MAX_RETRIES:
                return f"[OCR FAILED] {type(exc).__name__}: {exc}\n"
            sleep(2 * attempt)

    return "[OCR FAILED]\n"


def process_chunk(
    client: documentai.DocumentProcessorServiceClient,
    processor_name: str,
    pdf_path: Path,
) -> str:
    raw_document = documentai.RawDocument(
        content=pdf_path.read_bytes(),
        mime_type="application/pdf",
    )

    request = documentai.ProcessRequest(name=processor_name, raw_document=raw_document)
    result = client.process_document(request=request)
    return result.document.text or ""


def read_completed_chunks(output_path: Path) -> set[tuple[int, int]]:
    if not output_path.exists():
        return set()

    text = output_path.read_text(encoding="utf-8", errors="replace")
    return {
        (int(match.group(1)), int(match.group(2)))
        for match in re.finditer(r"=== Pages (\d+)-(\d+) ===", text)
    }


if __name__ == "__main__":
    run_ocr()
