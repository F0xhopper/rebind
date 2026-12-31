# Pilot: small measurements behind the research

These are the experiments referred to as "measured" in [`docs/RESEARCH.md`](../../docs/RESEARCH.md). They are small: ten pages with a checked answer key, 31 pages compared engine against engine. They were run on 30 and 31 December 2026 on an Apple M4 Pro laptop (12 cores, 24 GB). They are evidence for choosing what to test properly, not a benchmark.

Nothing here is pipeline code.

## What is in this folder

| File | What it does |
|---|---|
| `fetch.sh` | Downloads 31 page images and the OCR files of one Internet Archive scan into `data/` |
| `run_engines.sh` | Parses the Archive's hOCR, runs Apple Vision and Marker on the pages |
| `tesseract_ocr.py`, `kraken_ocr.py` | Run Tesseract and Kraken, keeping word boxes and confidences |
| `vision_ocr.swift` | Apple Vision text recognition, with and without its language correction |
| `readings.py` | Loads every engine's output as a word list and aligns two word lists |
| `score.py` | Word errors of each engine against the answer key (four pages, 1,424 words) |
| `score_probe.py` | The same for the Claude transcriptions in `claude_probe/` |
| `vote.py`, `vote4.py`, `analyse.py`, `sheet.py` | Engine-against-engine comparisons on 21 pages; `sheet.py` prints one page line by line |
| `truth/` | The answer key for four pages of the 1920s book |
| `claude_probe/` | What four Claude models wrote when asked to transcribe those four pages |
| `hard/` | A second set: four pages printed in 1757 with the long s, two Latin pages from 1882 in two columns |
| `data/` | Page images and engine outputs. Not in git (see "What is not committed") |

## The pages

**Set 1, clean 1920s print with footnotes.** *The Summa Contra Gentiles*, first book, English Dominican translation, Burns Oates & Washbourne, 1924. Internet Archive item `summacontragenti01thomuoft`: 240 leaves scanned at 400 ppi in 2008, with the Archive's 2008 ABBYY text. Many pages print several footnotes side by side on one line (140 of 240 leaves have a footnote line holding two or more notes), which is the layout that broke the earlier Marker-based workflow.

**Set 2, harder pages** (`hard/`). Four pages of Burke's *Philosophical Enquiry*, London 1757 (`enqphilosophical00burkrich`, 500 ppi): long s, catchwords, a drop capital, a symbol footnote, two printer's errors. Two pages of the Leonine edition of Aquinas, volume 4, Rome 1882 (`operaomniaiussui04thom`, 300 ppi): dense Latin in two columns with margin notes and a critical apparatus.

## Results

### Set 1: four pages against the answer key

1,424 words, 24 superscript footnote markers. Running headers are left out. WER is word error rate: substitutions, deletions and insertions divided by the number of words in the key. Quotes, dashes and ligatures are folded before comparing, so a curly quote is not an error.

| Reading | Sub | Del | Ins | WER | Footnote markers found | Seconds per page |
|---|---|---|---|---|---|---|
| Claude Fable 5.2, Opus 5.6, Sonnet 5.6, Haiku 5.5 (each) | 0 | 0 | 1 | 0.07% | 24 of 24 | not timed |
| Marker 2.2.1, VLM mode (Surya 2.5) | 5 | 0 | 0 | 0.35% | 24 of 24 | about 7.5 |
| ABBYY 2008, as published by the Archive | 7 | 2 | 1 | 0.70% | 23 of 24 | none (already there) |
| Kraken 7.3 with PP-OCRv6 medium | 16 | 11 | 0 | 1.90% | 12 of 24 | 11.4 |
| Tesseract 5.5.4, `eng` | 15 | 23 | 2 | 2.81% | 1 of 24 | 2.0 |
| Tesseract 5.5.4, `eng+lat` | 7 | 33 | 2 | 2.95% | 0 of 24 | 2.4 |
| Apple Vision, language correction off | 19 | 25 | 0 | 3.09% | 2 of 24 | about 0.1 |
| Apple Vision, language correction on | 17 | 27 | 0 | 3.09% | 1 of 24 | about 0.1 |
| Kraken 7.3 with CATMuS-Print | 17 | 26 | 1 | 3.09% | 1 of 24 | 9.5 |
| Tesseract 5.5.4, `script/Latin` | 22 | 27 | 3 | 3.65% | 0 of 24 | 2.7 |
| Marker 2.2.1, fast mode (Indra) | 18 | 36 | 24 | 5.48% | 13 of 24 | about 10 |

What the rows mean:

- The single "insertion" in every Claude reading is the printed signature mark `9` at the foot of one page, which the key leaves out. It is not a misreading.
- Most of the errors of Tesseract, Apple Vision and Kraken with CATMuS-Print are the superscript footnote markers, which they drop or read as `°` or `®`. Among engines that return word positions, ABBYY saw 23 of 24 and Kraken with PP-OCRv6 saw 12 (it writes real superscript digits, and reads several more as full-size digits).
- Surya's five errors are all numerals. ABBYY's ten errors are all words Surya read correctly. On these four pages the two shared no error.
- Marker's fast mode reproduced the footnote reordering on two of the four pages and scrambled one chapter heading.
- Apple Vision's language correction removed text without any signal.

### Set 1: engines against each other, 21 pages of running text

About 345 words a page. A "difference run" is a stretch where two readings disagree, after the same folding.

| Pair | Difference runs per page |
|---|---|
| ABBYY and Surya (VLM) | 5.3 |
| Indra and Surya | 7.1 |
| ABBYY and Indra | 9.0 |
| Apple Vision and Surya | 9.4 |
| ABBYY and Apple Vision | 10.0 |
| Apple Vision and Indra | 11.1 |

All four agree on about 94 to 95% of words. The share of an engine's words that no other engine confirms: Surya 0.53%, ABBYY 1.10%, Indra 1.81%, Apple Vision 2.07%.

### Set 2: four pages from 1757, long s

702 words, 106 of them printed with a long s. The comparison folds ſ to s, so `ſuffers` and `suffers` both count as right and `fuffers` counts as wrong. The last column says what each reading did with the 106 long-s words.

| Reading | Sub | Del | Ins | WER | Long-s words |
|---|---|---|---|---|---|
| Claude Opus 5.6 | 0 | 0 | 0 | 0.0% (see caveat 2) | 106 kept as ſ |
| Claude Sonnet 5.6 | 1 | 0 | 0 | 0.1% | 106 kept as ſ |
| Claude Haiku 5.5 | 2 | 1 | 0 | 0.4% | 106 kept as ſ |
| Kraken 7.3 with CATMuS-Print | 8 | 4 | 3 | 2.1% | 105 written with s, 1 misread |
| Tesseract 5.5.4, `enm` | 40 | 7 | 9 | 8.0% | 92 kept as ſ, 14 misread |
| Apple Vision, correction off | 119 | 7 | 1 | 18.1% | all 106 misread (f for ſ) |
| The Archive's published text (Tesseract 5.3.0, `eng`) | 125 | 11 | 2 | 19.7% | all 106 misread |
| Tesseract 5.5.4, `eng+lat` | 127 | 4 | 11 | 20.2% | all 106 misread |
| Tesseract 5.5.4, `eng` | 128 | 2 | 13 | 20.4% | all 106 misread |
| Tesseract 5.5.4, `lat` | 133 | 6 | 13 | 21.7% | all 106 misread |
| Tesseract 5.5.4, `script/Latin` | 147 | 7 | 13 | 23.8% | all 106 misread |

- The page prints `ima-giue it amouuts` for "imagine it amounts" (two turned letters). All three Claude models, Tesseract and Kraken kept the misprint. None corrected it.
- Sonnet's one error is the Greek catchword `Αλλ` written with a Latin `A`. Haiku made the same slip and ran two words together (`Homer,which`, which is how tightly the line is set), which counts as two errors.
- Kraken's errors are the two drop capitals, four missing spaces, one long-s word (`susficiently`) and the Greek catchword. It wrote every long s as a plain s (no ſ character anywhere in its output), although the model's Zenodo record says its transcriptions drop letter variants "except the long s".

### Set 2: two Latin pages, two columns, no answer key

About 1,200 and 980 words of body text. There is no key for these pages, so the numbers are differences between readings, not errors.

| Pair | Short differences (h5, h6) | Longer runs |
|---|---|---|
| Claude Opus and Claude Sonnet | 0, 0 | 0, 2 (where the apparatus was placed) |
| Claude Opus and Claude Haiku | 2, 2 | 0, 2 |
| Claude Opus and Tesseract `lat` | 17, 16 | 2, 4 |
| Claude Opus and Tesseract `script/Latin` | 26, 18 | 2, 4 |

- Where Tesseract and the three Claude readings differ in the body text, the ones I looked at are Tesseract errors: `mihil` for *nihil*, `ile` for *ille*, `lamen` for *tamen*, `xix` for *xlix*.
- Haiku wrote *aeternum* where the page, the other two models and Tesseract all have *aeviternum*: a real Latin word in place of the printed one. This is the error the research warns about, and a second reading caught it.
- Haiku read the Greek letters that key the apparatus as `0` and `×`.
- All three Claude readings kept the two columns in order. Tesseract's automatic layout analysis did too, and put the margin notes after the body.

## Caveats

1. **Small.** Ten pages with a key or partial check, from three books. One clean 1920s book supplies most of the words.
2. **The answer keys are mine.** For set 1 I aligned the readings, looked at the page image wherever any two disagreed, and wrote down what the page prints. For set 2 (h1 to h4) the key is the text all three Claude models agreed on, which I then read against the page images, with crops at full resolution wherever Tesseract or Kraken differed. So Opus's 0.0% on set 2 is partly true by construction. What is independent is that three models agreed on 702 words and that two classical engines confirm the same text.
3. **Agreed text is not proven text.** Where every reading agrees and is wrong, this method cannot see it.
4. **The Claude readings did not go through the API.** They were made by subagents of the session that wrote this, one per model, each allowed only to open the images and write its own files. The session log records the model that answered (`claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5`) and shows no other file was opened. The harness showed each image scaled to at most 1,568 pixels on its longer side (2,576 for the 1757 pages). An API run could send larger images and must be costed separately.
5. **Famous texts.** Aquinas and Burke are in every training set. A model could in principle recall the words. Against that: the models reproduced the printed line breaks, kept two misprints, and agreed on a page of Cajetan's commentary that is not a commonly reproduced text. It still needs testing on obscure books.
6. **Speed** is wall time on a laptop CPU, including model loading where the tool reloads per page (Kraken, Marker). It ranks the engines; it is not a tuned figure.

## Reproducing

```sh
python3 -m venv .venv && .venv/bin/pip install pillow rapidfuzz tesserocr kraken   # about 1 GB with PyTorch
cd experiments/pilot
sh fetch.sh                       # 31 pages and OCR files, about 50 MB
sh run_engines.sh                 # hOCR parse, Apple Vision, Marker (Marker downloads model weights; see below)
python tesseract_ocr.py <tessdata dir> eng script/Latin eng+lat
python kraken_ocr.py catmus <catmus-print-fondue-large.mlmodel>
python score.py                   # add any argument to list every error
python score_probe.py
python vote4.py

sh hard/fetch_hard.sh
PILOT_DATA=data/hard python tesseract_ocr.py <tessdata dir> eng enm script/Latin lat eng+lat
PILOT_DATA=data/hard python kraken_ocr.py catmus <model> burke0030 burke0060 burke0100 burke0150
python hard/score_hard.py         # add  -v kraken  to list one reading's errors
```

Model files: Tesseract language data from <https://github.com/tesseract-ocr/tessdata_best>; CATMuS-Print from <https://zenodo.org/records/10592716> (CC BY 4.0); PP-OCRv6 for Kraken from <https://zenodo.org/records/21788410> (Apache-2.0).

The fetch scripts send a plain tool name as User-Agent and wait a second between requests, as the Archive asks of automated clients: <https://archive.org/developers/bots.html>. Set `USER_AGENT` to change it.

## What is not committed

`data/` is ignored by git, for two reasons. The page images belong on the Archive, not in this repo. And the Marker outputs were made with Datalab's Surya weights, whose licence asks that the licence be applied to the model's output as well as the model (clause 8 of <https://raw.githubusercontent.com/datalab-to/marker/master/MODEL_LICENSE>). Until that is settled the outputs stay local and only the scores derived from them are reported.

The answer keys and the Claude transcriptions are committed. They are transcriptions of public-domain pages.

## The prompt used for the Claude readings

Set 1 and set 2 used the same instructions, with set 2 adding the lines about old letterforms, columns and margins:

> This is a transcription accuracy test. Transcribe the scanned book pages exactly as printed, using only your own reading of the images. Transcribe every printed character on the page from top to bottom. Keep the printed line breaks: one printed line per output line. Keep end-of-line hyphens as printed. Do not rejoin words. Do not correct, modernise or complete anything. Spell every word, numeral and abbreviation exactly as printed, even if it looks odd or old-fashioned. If a character is unreadable, write [?]. Do not guess from memory of any text you may recognise: write only what is on the page. Where the page prints a long s, write ſ, not s and not f. Write superscript footnote numbers as a caret and the number. A page printed in two columns: transcribe the whole left column first, then the right. Notes printed in the outer margins go last, under a line reading [margin]. Ignore handwriting, stains, show-through and library stamps.
