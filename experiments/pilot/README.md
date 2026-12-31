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
| `local_vlm.py`, `score_vlm.py` | Read the pages with a local vision model served by llama.cpp, and score the result |
| `mistral_ocr.py`, `mistral_conf.py` | Read the pages with Mistral's hosted OCR, and test its word confidence scores against its errors |
| `tworeads.py` | Counts how many of a first reading's errors a second reading would flag |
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

### Two local vision models, whole pages

Run on 31 December after the tables above. Both are open-weight models with Apache-2.0 weights, run through the stock `llama-server` of llama.cpp 1.2.0 (Homebrew) on the same M4 Pro with 24 GB, one whole page per request, using each model card's own prompt and settings. Nothing else was installed.

| Model | Files used | Size |
|---|---|---|
| LightOnOCR-3-0.8B | `prithivMLmods/LightOnOCR-3-0.8B-GGUF`, `Q8_0` text model and `bf16` projector (a community conversion of `lightonai/LightOnOCR-3-0.8B`) | 1.0 GB |
| PaddleOCR-VL-1.8 | `PaddlePaddle/PaddleOCR-VL-1.8-GGUF`, Baidu's own BF16 conversion and projector | 1.8 GB |

`score_vlm.py` scores them on body text: these models write flowing Markdown, so it removes the Markdown marks, drops a running head, and on set 2 leaves the running head, catchword and signature mark out of the answer key (685 words, not 702).

**Set 1, 1920s English, 1,424 words, 24 footnote markers**

| Reader | Errors (sub/del/ins) | Word error rate | Markers found | Seconds a page |
|---|---|---|---|---|
| LightOnOCR-3-0.8B | 1 / 0 / 1 | 0.14% | 24/24 | 4.8 |
| PaddleOCR-VL-1.8 | 1 / 15 / 16 | 2.25% | 24/24 | 4.8 |

- LightOnOCR's two errors: a footnote number `1` read as `i`, and the signature mark `9` at the foot of a page, which the answer key leaves out (every Claude model has that one too).
- PaddleOCR-VL misread the same two and nothing else. Its other 30 errors are footnotes written in a different order: where the page prints its notes in two or three columns, it read down the columns and the answer key reads across.
- For comparison, from the first table: Claude 0.07%, Marker with Surya 0.35%, ABBYY 0.70%, Kraken PP-OCRv6 1.90%, Tesseract 2.81%.

**Set 2, London 1757, 685 words, 106 with a long s**

| Reader | Errors (sub/del/ins) | Word error rate | Long s: kept ſ / wrote s / misread | Seconds a page |
|---|---|---|---|---|
| PaddleOCR-VL-1.8 | 6 / 1 / 1 | 1.2% | 57 / 47 / 2 | 3.6 |
| LightOnOCR-3-0.8B | 6 / 1 / 8 | 2.2% | 0 / 105 / 1 | 3.5 |

- **Both models corrected the printer.** The page prints `ima-giue it amouuts`. LightOnOCR wrote `imagine` and `amounts`; PaddleOCR-VL wrote `imagine` and kept `amouuts`. Every Claude model, Tesseract and Kraken kept both misprints.
- PaddleOCR-VL also wrote `making` for `maiming`: a real word in place of a real word. It wrote `perſections` where the page has `perfections`, and `paffion` twice.
- LightOnOCR's other real misreading is `minutenefs`. The rest of its count is not misreading: the letter-spaced `S E C T.` counted as four words (twice), the running head's page number read as `II`, the Greek catchword read as `Aaa`, and a word broken across the page end.
- LightOnOCR modernises the long s everywhere. PaddleOCR-VL keeps it on about half the words and is not consistent within a page.

**Set 2, Latin in two columns** (no answer key: differences from the Claude Opus reading, body text)

| Reader | Page h5 | Page h6 |
|---|---|---|
| LightOnOCR-3-0.8B | 30 short differences | 31 short differences, 3 longer runs |
| PaddleOCR-VL-1.8 | 28 short differences, 1 longer run | stopped reading after 369 of 984 words and wrote `*` lines until the token limit |

- Tesseract `lat` had 16 to 21 differences a page from the same reading, and Claude Sonnet had none.
- LightOnOCR's differences are mostly a Latin word turned into a nearby word: `responsione` to `response`, `siquidem` to `quidem`, `aliud` to `aliquid`, `perfectio` to `perfecto`. It wrote the Greek reference letters of the apparatus as superscript digits. Both columns came out in the right order.
- Each Latin page took LightOnOCR 17 to 18 seconds.

**Settings that mattered**

- LightOnOCR needs its thinking switched off the way its card says: `--chat-template-kwargs '{"enable_thinking": false}'`. With `--reasoning-budget 0` instead, transcription scored the same, but the layout mode below returned only `</think>` on the 1757 pages.
- Raising `--image-max-tokens` from the default cap of 2,116 to 4,096 changed no score on sets 1 and 2 and made the two large Latin pages take 12 and 61 minutes each. The default is the setting to use.

**LightOnOCR's layout mode** (prompt `grounding`, six pages, 4 to 7 seconds each). It returns every block with a label and a box. On one 1920s page it labelled the running head, both chapter titles and all five footnotes correctly. On the other it labelled the three columns of footnotes as plain text. On the 1757 pages it labelled the running head `title` on two pages and `header` on one, a footnote `list` on one page and `footnote` on another, and catchwords `text` or `page_number`. So it is a free hint for the labelling stage, not a replacement for it.

### Mistral OCR 4.1 (hosted)

Run on 31 December through `POST /v1/ocr` with model `mistral-ocr-latest`, one page image per request, with layout blocks and word confidence scores switched on. Fourteen pages were billed (the ten, then four again with header and footer extraction): about 6 cents at the listed $4 per 1,000 pages. Scored with `score_vlm.py`, under the same body-text rules as the local models.

| Pages | Errors (sub/del/ins) | Word error rate | | Seconds a page |
|---|---|---|---|---|
| Set 1, 1920s English, 1,424 words | 0 / 30 / 31 | 4.28% | 24/24 footnote markers | 1.7 |
| Set 2, London 1757, 685 words | 30 / 1 / 3 | 5.0% | long s: wrote s on 78 words, misread 28, kept none | 1.3 |
| Set 2, Latin, against Claude Opus | | | 16 and 14 short differences a page | 4 |

- **Set 1: not one misread word.** All 61 counted errors are footnotes written in a different order on the three pages that print their notes in columns, plus the signature mark `9`. Counting misread words only, it ties with Claude.
- **Set 2: it read the long s as `f` in 28 of 106 words**, and as `s` in the other 78, on the same pages: `fame` for `ſame`, `foul` for `ſoul`, `cafe` for `caſe`. It also wrote `imagine` for the misprint `imagiue` (and kept `amouuts`).
- **Latin: the closest to Claude of any other reader.** Tesseract `lat` had 16 to 21 differences a page and LightOnOCR 30 to 31.
- **Its confidence scores rank the doubtful words but do not find the dangerous ones** (`mistral_conf.py`, set 2). A cut-off of 0.99 catches 24 of its 28 wrong words and flags 105 of the 710 words on the four pages. A cut-off of 0.90 catches 15 and flags 57. It gave `imagine` 0.981, `fame` 0.998 and `miftake` 0.999.
- **Its layout labels are right on the 1920s pages and unsafe on the 1757 pages.** On the two 1920s pages checked, running heads came back as `header`, every footnote as `references` and the signature mark as `footer`. On one 1757 page the symbol footnote was typed `footer` together with the catchword and signature mark, so with `extract_footer` on it left the text; on another the footnote and catchword were plain `text`. The pipeline has to do its own labelling and leave that option off.

### Does a second reading catch the first reading's mistakes?

`tworeads.py` takes each first reading's word errors against the answer key (note markers left out) and asks whether the second reading differs at that spot, so that a comparison would send it to be settled.

| First reading | Errors on set 2 | Flagged by Tesseract `enm` | Flagged by Kraken CATMuS | Flagged by a second local vision model |
|---|---|---|---|---|
| Claude Opus | 0 | | | |
| Claude Sonnet | 1 | 1 | 1 | 1 |
| Claude Haiku | 2 | 2 | 2 | 2 |
| Mistral OCR 4.1 | 32 | 31 | 30 | 28 |
| LightOnOCR-3-0.8B | 8 | 8 | 6 | 5 |
| PaddleOCR-VL-1.8 | 7 | 7 | 5 | 4 |

- The two that Kraken did not flag for each local model are the Greek catchword and the word broken across the page end. Neither is a misread word of body text.
- The one Mistral error Tesseract did not flag is `fo` for `ſo`: both read the long s as `f` there. Kraken's CATMuS model, trained on old print, misread one of the 106 long-s words where Tesseract `enm` misread 14, so it is the better second reading for books with the long s.
- **Two vision models do not check each other.** LightOnOCR and PaddleOCR-VL agree on `imagine` for the misprint `imagiue`, so comparing them finds nothing there. Tesseract and Kraken both read the misprint as printed. This is one case on four pages, but it is the failure the method is built around.
- On set 1 the only errors left unflagged are the signature mark `9`, which Tesseract and both vision models also read, and the footnote number `1` read as `I`.
- The work this makes for the settling step: a Claude reading against Kraken differs in 2.5 to 4.2 places a page, and against Tesseract in 4.2 to 9.8. A Mistral reading against Kraken differs in 5 places a page on set 1 and 9 on set 2.

## Caveats

1. **Small.** Ten pages with a key or partial check, from three books. One clean 1920s book supplies most of the words.
2. **The answer keys are mine.** For set 1 I aligned the readings, looked at the page image wherever any two disagreed, and wrote down what the page prints. For set 2 (h1 to h4) the key is the text all three Claude models agreed on, which I then read against the page images, with crops at full resolution wherever Tesseract or Kraken differed. So Opus's 0.0% on set 2 is partly true by construction. What is independent is that three models agreed on 702 words and that two classical engines confirm the same text.
3. **Agreed text is not proven text.** Where every reading agrees and is wrong, this method cannot see it.
4. **The Claude readings did not go through the API.** They were made by subagents of the session that wrote this, one per model, each allowed only to open the images and write its own files. The session log records the model that answered (`claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5`) and shows no other file was opened. The harness showed each image scaled to at most 1,568 pixels on its longer side (2,576 for the 1757 pages). An API run could send larger images and must be costed separately.
5. **Famous texts.** Aquinas and Burke are in every training set. A model could in principle recall the words. Against that: the models reproduced the printed line breaks, kept two misprints, and agreed on a page of Cajetan's commentary that is not a commonly reproduced text. It still needs testing on obscure books.
6. **Speed** is wall time on a laptop CPU, including model loading where the tool reloads per page (Kraken, Marker). It ranks the engines; it is not a tuned figure.
7. **The local vision models were run on whole pages.** That is how LightOnOCR is meant to be used. PaddleOCR-VL is meant to be given regions cut out by its own layout model, which was not installed, so its footnote order and its failure on the dense Latin page may not happen in its full pipeline. Not tested: Granite Docling v2 (its llama.cpp support is still an open pull request, so the stock server does not load it), the larger LightOnOCR-3-4B, and any quantisation other than the two above.
8. **`score_vlm.py` is a little kinder than the other scorers.** It rejoins a word the model left split as `impos- sible`, and on set 2 it does not ask for the running head, catchword or signature mark.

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

# local vision models: llama.cpp's llama-server, and the two GGUF pairs named in the results
llama-server -m LightOnOCR-3-0.8B.Q8_0.gguf --mmproj LightOnOCR-3-0.8B.mmproj-bf16.gguf --port 8118 -c 16384 -np 1 -ngl 99 \
    --chat-template-kwargs '{"enable_thinking": false}'
python local_vlm.py lighton08 --max-edge 2048 --temp 0.2 --top-p 0.9
python local_vlm.py lighton08_grounding --prompt grounding --max-edge 2048 --temp 0.2 --top-p 0.9
llama-server -m PaddleOCR-VL-1.8-GGUF.gguf --mmproj PaddleOCR-VL-1.8-GGUF-mmproj.gguf --port 8118 -c 16384 -np 1 -ngl 99
python local_vlm.py paddle18_page --prompt "OCR:" --max-tokens 4096
MISTRAL_API_KEY=... python mistral_ocr.py mistral          # paid: about half a cent a page
MISTRAL_API_KEY=... python mistral_ocr.py mistral_headers --headers --only leaf0141 leaf0144 burke0060 burke0150
python mistral_conf.py
python score_vlm.py               # add  -v  to list every error
python tworeads.py                # add  -v  to list the errors no second reading flagged
```

Model files: Tesseract language data from <https://github.com/tesseract-ocr/tessdata_best>; CATMuS-Print from <https://zenodo.org/records/10592716> (CC BY 4.0); PP-OCRv6 for Kraken from <https://zenodo.org/records/21788410> (Apache-2.0).

The fetch scripts send a plain tool name as User-Agent and wait a second between requests, as the Archive asks of automated clients: <https://archive.org/developers/bots.html>. Set `USER_AGENT` to change it.

## What is not committed

`data/` is ignored by git, for two reasons. The page images belong on the Archive, not in this repo. And the Marker outputs were made with Datalab's Surya weights, whose licence asks that the licence be applied to the model's output as well as the model (clause 8 of <https://raw.githubusercontent.com/datalab-to/marker/master/MODEL_LICENSE>). Until that is settled the outputs stay local and only the scores derived from them are reported.

The answer keys and the Claude transcriptions are committed. They are transcriptions of public-domain pages.

## The prompt used for the Claude readings

Set 1 and set 2 used the same instructions, with set 2 adding the lines about old letterforms, columns and margins:

> This is a transcription accuracy test. Transcribe the scanned book pages exactly as printed, using only your own reading of the images. Transcribe every printed character on the page from top to bottom. Keep the printed line breaks: one printed line per output line. Keep end-of-line hyphens as printed. Do not rejoin words. Do not correct, modernise or complete anything. Spell every word, numeral and abbreviation exactly as printed, even if it looks odd or old-fashioned. If a character is unreadable, write [?]. Do not guess from memory of any text you may recognise: write only what is on the page. Where the page prints a long s, write ſ, not s and not f. Write superscript footnote numbers as a caret and the number. A page printed in two columns: transcribe the whole left column first, then the right. Notes printed in the outer margins go last, under a line reading [margin]. Ignore handwriting, stains, show-through and library stamps.
