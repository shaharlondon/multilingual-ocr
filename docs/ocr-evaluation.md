# OCR evaluation notes

**Status:** in progress, December 2026. The numbers below come from a small sample and will change.

These notes record how different OCR engines handle one difficult book, *Die Flora der Juden*
by Immanuel Löw (4 vols., 1924-1934). A single line of it can mix German, Hebrew, Syriac, Arabic,
Greek and transliterations with diacritics. The aim is a transcription that reproduces the
printed page letter by letter.

## What Google Document AI gets right and wrong

`ocr.py` in this repository uses Google Document AI. On the sample pages below it read German
very well, but three problems appeared:

- **Syriac read as Arabic.** Of 48 randomly chosen snippets that Google returned as Arabic,
  14 contained Syriac when checked against the scan.
- **Lost diacritics.** Ordinary Latin-script words were almost always right. Transliterations
  such as `ḥarnūb` or `mōrīkōṯ` often lost their marks.
- **Reversed word order.** On some lines that mix Syriac and Latin script, the words came out
  in reverse order.

## Test sample

Five pages, chosen to cover different kinds of text:

| Volume, page | Why |
|---|---|
| I, 63 | Syriac (Estrangela), Arabic, Greek, Hebrew |
| II, 10 | Crocus entry, Syriac (Serto), transliterations |
| II, 265 | Plain German |
| II, 396 | Dense numbered references |
| III, 47 | Syriac (Serto), Greek, Hebrew |

The scanned pages (click to enlarge; reduced from the scans used in the test):

| I, 63 | II, 10 | II, 265 | II, 396 | III, 47 |
|---|---|---|---|---|
| <a href="test-pages/vol1-p063.jpg"><img src="test-pages/vol1-p063.jpg" width="160" alt="Die Flora der Juden, vol. I, page 63"></a> | <a href="test-pages/vol2-p010.jpg"><img src="test-pages/vol2-p010.jpg" width="160" alt="Die Flora der Juden, vol. II, page 10"></a> | <a href="test-pages/vol2-p265.jpg"><img src="test-pages/vol2-p265.jpg" width="160" alt="Die Flora der Juden, vol. II, page 265"></a> | <a href="test-pages/vol2-p396.jpg"><img src="test-pages/vol2-p396.jpg" width="160" alt="Die Flora der Juden, vol. II, page 396"></a> | <a href="test-pages/vol3-p047.jpg"><img src="test-pages/vol3-p047.jpg" width="160" alt="Die Flora der Juden, vol. III, page 47"></a> |

For Arabic, 28 more snippets from other pages were added, because the five pages contain few
Arabic words. They were picked from snippets Google had already recognised as Arabic, which
favours Google.

**Limits of the reference text.** The reference transcription was drafted with Claude, checked
against the scans and compared with Google's output. It has not been proofread by a specialist.
At least one word was first misread by both Claude and Google (`תמר` for the printed `תמד`,
since confirmed in a physical copy of the book), so agreement between two engines does not prove
a reading.

## Results so far

Words read correctly, ignoring vowel points:

| Script | Google Document AI | Best open model tested | Both right | Both missed |
|---|---|---|---|---|
| Hebrew | 28 / 33 | 25 / 33 (heb_rivok, Tesseract) | 21 | 1 |
| Arabic and Persian | 59 / 65 | 50 / 65 (OpenITI, Kraken) | 46 | 2 |
| Syriac, Serto | 20 / 30 | 22 / 30 (Qoruyo, Kraken) | 15 | 3 |
| Syriac, Estrangela | 30 / 41 | 36 / 41 (Qoruyo, Kraken) | 28 | 3 |

The open models received word images that had been cut out in advance, with the script already
known. Google read whole pages. Finding and cutting the words automatically has not been tested
yet, so results on full pages may be lower.

- Qoruyo read more Syriac words correctly than Google in both typefaces, with about 3.5% of
  letters wrong.
- Comparing the confidence of the Syriac and Arabic models identified the script correctly in
  75 of 79 snippets. This may help find the Syriac that Google returns as Arabic.
- HeOCR oldprint-v1, a Tesseract model for older Hebrew print, read 12 / 33 Hebrew words.
- Claude Haiku 5.5 read whole pages. It made 12 errors in 1,448 Latin-script words and 4 in 406
  numbers, but got only 11 / 33 Hebrew and 0 / 71 Syriac words right. It was scored against the
  first version of the reference, with vowel points counted.
- Stock Tesseract read 19 / 33 Hebrew words and 23 / 65 Arabic words.

## Working approach

No single engine was good at every script, so the plan is to read each word with more than one
engine and compare the results with a script, word by word. Where they agree, the reading is
accepted. Where they disagree, the word is marked and checked against the scan. Merging is done
by fixed rules, not by a language model, so that nothing is silently "corrected".

## Models mentioned

- [Google Document AI](https://cloud.google.com/document-ai)
- [HeOCR oldprint-v1](https://huggingface.co/HeOCR/heocr-oldprint-v1-tesseract-heb), Tesseract model for older Hebrew print
- [heb_rivok](https://github.com/RivoksLab/tesseract-heb-rivok), Tesseract model for printed Hebrew
- [OpenITI Arabic-script base model](https://zenodo.org/records/7050270), Kraken
- [Qoruyo](https://bethmardutho.org/qoruyo), Kraken models for printed Syriac
