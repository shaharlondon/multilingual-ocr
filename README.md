# multilingual-ocr

OCR for scanned scholarly books that mix many scripts on one page: German, Hebrew,
Aramaic, Syriac, Arabic, Persian, Greek, and transliterations with diacritics.

The working case is *Die Flora der Juden* by Immanuel Löw (4 vols., 1924-1934). The aim
is a transcription that matches the printed page letter by letter, and that marks every
word it is not sure about.

The input is a folder of page scans, one image per page. For this book they are the
full-resolution scans published by the
[Frankfurt University Library](https://sammlungen.ub.uni-frankfurt.de/freimann/content/titleinfo/781127):
2,670 images.

![A page from Die Flora der Juden with Hebrew, Syriac, Arabic and Greek](docs/test-pages/vol1-p063.jpg)

---

## The approach

No single engine I tested reads all of these scripts well. So each word is read by two
engines, chosen by script, and the readings are compared:

| Script | Readers |
|---|---|
| German, transliterations, Greek, numbers | Claude Haiku + Google Document AI |
| Hebrew, and Aramaic in Hebrew letters | Google Document AI + heb_rivok (Tesseract) |
| Arabic and Persian | Google Document AI + OpenITI (Kraken) |
| Syriac, Serto and Estrangela | Qoruyo (Kraken) + Google Document AI |

- If the two readers agree, the word is accepted.
- If they disagree, the word is marked and both readings are kept for proofreading.
- The comparison is done by a script with fixed rules, not by a language model, so that
  printing errors and old spellings are not silently "corrected".

---

## Where it stands

| Step | Status |
|---|---|
| Google Document AI over the whole book, page by page | Done, with `ocr.py` in this repository |
| Comparing engines on five test pages | Done, see the [evaluation notes](docs/ocr-evaluation.md) |
| Finding and cutting out the non-Latin words automatically | Being tested |
| Merging all readers into one marked text | Next |
| Proofreading by people who read each script | Later |

Only `ocr.py` is published here so far. The other scripts will be added once they work
and have been measured.

---

## Running `ocr.py`

### Requirements

- Python 3.10+
- A Google Cloud account
- The **Cloud Document AI API** enabled
- A **Document OCR** processor
- A private Google service-account key

Install dependencies:

```bash
pip install -r requirements.txt
```

### Google Cloud setup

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

### Usage

Set your own project and processor:

```bash
export DOCAI_PROJECT_ID="your-project-id"
export DOCAI_PROCESSOR_ID="your-processor-id"
```

Then give the script a folder of scans and a folder for the results:

```bash
python3 ocr.py scans/ output/
```

To read only some of the pages, add their names or a range:

```bash
python3 ocr.py scans/ output/ 0021 0275-0292
```

Pages that are already done are skipped, so a run can be stopped and started again.
Google charges for every page it reads.

### Output

Three files for every page image:

| File | Content |
|---|---|
| `0024.txt` | The plain text |
| `0024.lines.jsonl` | One row per printed line: text, position on the page, confidence, languages |
| `0024.json` | The full Document AI response, with the position of every word |

The word positions are what makes the next step possible: finding each Hebrew, Syriac or
Arabic word on the scan and giving it to a second reader.

---

## License

MIT
