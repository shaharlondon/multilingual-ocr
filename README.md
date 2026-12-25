# multilingual-ocr

A small OCR script for scanned scholarly PDFs that combine multiple writing systems.

I wrote this while working with historical academic books where German or other
Latin-script prose appears on the same page as vocalized Hebrew, Aramaic, Arabic,
Syriac, Greek, and scholarly transliterations with diacritics. These are the kinds
of pages where standard OCR workflows often become fragile.

This is not a new OCR engine. It is a simple, reproducible setup for sending scanned
PDFs to Google Document AI and saving the result as UTF-8 text.

---

## What it does

```text
Scanned PDF  ->  Google Document AI OCR  ->  UTF-8 TXT
```

The script:

- splits a PDF into 15-page chunks
- sends each chunk to Google Document AI
- writes the OCR result to one `.txt` file
- adds page-range markers such as `=== Pages 1-15 ===`
- retries failed chunks
- marks failed chunks as `[OCR FAILED]`
- can be rerun without repeating chunks already present in the output file

It does not translate the text. If the PDF is in German, Hebrew, Arabic, Syriac, or
Greek, the output text remains in those languages/scripts.

It also does not currently include structured extraction, JSON, CSV, a database, or
a catalog interface.

---

## Why Google Document AI

Open-source OCR tools such as Tesseract can be very useful, but mixed-script
scholarly pages are a difficult case. They may require per-language configuration
and often degrade when several scripts appear in the same paragraph.

Google Document AI can process mixed scripts in a single OCR pass, which made it
useful for pages containing vocalized Hebrew, Arabic, Syriac, Greek, and Latin-script
prose. It has limits: in tests on five pages it often lost the diacritics in
transliterations (such as `ā`, `ē`, `ḥ`, and `ṣ`), and it sometimes read Syriac as
Arabic. See the [OCR evaluation notes](docs/ocr-evaluation.md) for the results.

---

## Requirements

- Python 3.10+
- A Google Cloud account
- The **Cloud Document AI API** enabled
- A **Document OCR** processor
- A private Google service-account key

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## Google Cloud setup

1. Create a Google Cloud project at [console.cloud.google.com](https://console.cloud.google.com).
2. Enable the **Cloud Document AI API**.
3. Go to **Document AI -> Processors -> Create Processor -> Document OCR**.
4. Create a service account with the role `Document AI API User`.
5. Download a service-account key file.
6. Point your shell to that key file:

```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/google-credentials.json"
```

Do not commit your Google credentials to GitHub. Each user should create and use
their own Google Cloud project, Document AI processor, and private key.

---

## Usage

Edit the configuration block at the top of `ocr.py`:

```python
PROJECT_ID = "your-project-id"
LOCATION = "us"
PROCESSOR_ID = "your-processor-id"
PDF_PATH = "document.pdf"
OUTPUT_PATH = "output.txt"
```

Then run:

```bash
python3 ocr.py
```

For large PDFs, the script processes the file in chunks. If the run stops in the
middle, run the script again; chunks already written to the output file will be
skipped.

---

## Output

The output is plain UTF-8 text with page markers so passages can be traced back to
the source PDF:

```text
=== Pages 1-15 ===

Veröffentlichungen der Alexander Kohut Memorial Foundation ...

=== Pages 16-30 ===

כרכום -- Crocus sativus L.

Das Wort כַּרְכֹּם (karkōm) begegnet im A.T. nur HL 4, 13 ...
arab. زعفران zaʻafrān -- syr. ܟܘܪܟܡܐ kurkemā (Peš., Bar Bahlul 909)
```

If a chunk fails after retries, the output includes:

```text
[OCR FAILED]
```

---

## Case study

This script was used while processing *Die Flora der Juden* by Immanuel Löw
(4 vols., 1924-1934), a multilingual philological and ethnobotanical work.

The project needed a practical OCR step before any later research work could happen:
no structured data, no CSV, and no catalog can exist until the scanned pages become
usable text.

---

## License

MIT
