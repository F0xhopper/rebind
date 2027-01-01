# Pilot: small measurements behind the research

These are the experiments referred to as "measured" in [`docs/RESEARCH.md`](../../docs/RESEARCH.md). They are small: sixteen pages with a checked answer key, two more compared against one reading, 31 pages compared engine against engine. They were run on 30 and 31 December 2026 on an Apple M4 Pro laptop (12 cores, 24 GB). They are evidence for choosing what to test properly, not a benchmark.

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
| `gemini_ocr.py` | Read the pages with a Gemini model through Google's hosted API |
| `openai_ocr.py` | Read the pages with a GPT model through OpenAI's hosted API |
| `google_vision_ocr.py` | Read the pages with Google Cloud Vision, a hosted conventional engine that returns word boxes |
| `tworeads.py` | Counts how many of a first reading's errors a second reading would flag |
| `settle.py` | The settling step: cuts out the printed line at each place two readings differ, and scores a judge's choice between them |
| `truth/` | The answer key for four pages of the 1920s book |
| `claude_probe/` | What four Claude models wrote when asked to transcribe those four pages |
| `hard/` | A second set: four pages printed in 1757 with the long s, two Latin pages from 1882 in two columns |
| `unseen/` | A third set: eight pages from two books added to the Archive in December 2026, with their answer key, the Claude readings and a scorer |
| `settle/` | The settling test's cases and each judge's answers |
| `data/` | Page images and engine outputs. Not in git (see "What is not committed") |

## The pages

**Set 1, clean 1920s print with footnotes.** *The Summa Contra Gentiles*, first book, English Dominican translation, Burns Oates & Washbourne, 1924. Internet Archive item `summacontragenti01thomuoft`: 240 leaves scanned at 400 ppi in 2008, with the Archive's 2008 ABBYY text. Many pages print several footnotes side by side on one line (140 of 240 leaves have a footnote line holding two or more notes), which is the layout that broke the earlier Marker-based workflow.

**Set 2, harder pages** (`hard/`). Four pages of Burke's *Philosophical Enquiry*, London 1757 (`enqphilosophical00burkrich`, 500 ppi): long s, catchwords, a drop capital, a symbol footnote, two printer's errors. Two pages of the Leonine edition of Aquinas, volume 4, Rome 1882 (`operaomniaiussui04thom`, 300 ppi): dense Latin in two columns with margin notes and a critical apparatus.

**Set 3, two obscure books in new scans** (`unseen/`). Both are Wellcome Library scans at 360 ppi that were added to the Internet Archive in December 2026, after every model tested here was trained, and showed no downloads. The works are little known, though other copies of them may exist elsewhere. Four pages of Samuel Parker, *On the effects of certain mental and bodily states upon the imagination*, printed in Birmingham by Josiah Allen in 1876 (`b20405169`): plain prose, proper names, one footnote with verse in small type. Four pages of Dale Ingram, *An essay on the cause and seat of the gout*, Reading 1743 (`b3054726x_0001`): long s, italics, Latin terms, catchwords and signature marks.

## Results

### Overview: the model readers on the sixteen pages with a key

Word error rate on each set, what each reader did with the 170 words printed with a long s, and whether it kept the two misprints on the 1757 pages. The sections below give the detail, the conventional engines, and the caveats. All of this is sixteen pages from four books.

| Reader | 1920s | 1757 | 1876 | 1743 | Long s | The two misprints | A 400-page book |
|---|---|---|---|---|---|---|---|
| Claude Opus 5.6 | 0.07% | 0.0% | 0.00% | 0.00% | kept all 170 | kept | not measured |
| Claude Sonnet 5.6 | 0.07% | 0.1% | 0.00% | 0.00% | kept all 170 | kept | not measured |
| GPT-6.2 Sol | 0.07% | 0.4% | 0.00% | 0.00% | kept all 170 | kept | about $10 |
| Claude Haiku 5.5 | 0.07% | 0.4% | 0.00% | 0.00% | kept all 170 | kept | not measured |
| GPT-6 Luna | 0.91% | 1.2% | 0.00% | 0.19% | kept 168 | corrected both | about $0.85 |
| Gemini 3.5 Flash-Lite | 0.28% | 1.3% | 0.40% | 0.38% | kept 128 of 130 | kept | about $0.80 |
| LightOnOCR-3-4B (local) | 0.07% | 1.2% | 0.00% | 0.38% | wrote `s` | corrected both | free |
| LightOnOCR-3-0.8B (local) | 0.14% | 1.0% | 0.00% | 0.76% | wrote `s` | corrected both | free |
| PaddleOCR-VL-1.8 (local) | 2.25% | 1.2% | 0.00% | 0.57% | kept 107 | corrected one | free |
| Mistral OCR 4.1 | 4.28% | 5.0% | 0.00% | 7.40% | read 62 as `f` | corrected one | $1.60 |

- The four at the top misread no word of body text on these pages. What is left in their counts is page furniture (a signature mark, a Greek catchword, a word broken across the page end) and, for Haiku, two words run together. On the two Latin pages, which have no key, Sonnet and GPT-6.2 Sol match Opus word for word and Haiku swapped one word (`aeternum` for `aeviternum`).
- Some counts are not misreadings: Mistral's and PaddleOCR-VL's on the 1920s pages are footnotes written in a different order, and most of GPT-6 Luna's there is one footnote out of order.
- Gemini read three of the four 1757 pages (Google refused the fourth), and its 1876 figure falls to 0.16% when the prompt does not mention the long s.
- The Claude rows were made through subagents of this session, not the API. **Through the API, Haiku at its default effort does worse on the long-s pages**: see "Claude through the API" below. The other costs are measured token counts at list prices.
- As the judge in the settling step: Claude Opus and Sonnet 51 of 51, GPT-6.2 Sol 49, Claude Haiku 26, Gemini 3.5 Flash-Lite 20.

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
| LightOnOCR-3-0.8B | 4 / 1 / 2 | 1.0% | 0 / 105 / 1 | 3.5 |

- **Both models corrected the printer.** The page prints `ima-giue it amouuts`. LightOnOCR wrote `imagine` and `amounts`; PaddleOCR-VL wrote `imagine` and kept `amouuts`. Every Claude model, Tesseract and Kraken kept both misprints.
- PaddleOCR-VL also wrote `making` for `maiming`: a real word in place of a real word. It wrote `perſections` where the page has `perfections`, and `paffion` twice.
- LightOnOCR's other real misreading is `minutenefs`. The rest of its count is not misreading: the running head's page number read as `II`, the Greek catchword read as `Aaa`, and a word broken across the page end. (An earlier version of this table gave it 6 / 1 / 8: the scorer then counted the letter-spaced `S E C T.` and a letter-spaced running head as separate words. It now joins capitals printed with spaces between them, for every reader.)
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

### LightOnOCR-3-4B, the larger local model

`mradermacher/LightOnOCR-3-4B-GGUF`, `Q4_K_M` text model and `f16` projector, 3.4 GB, a community conversion of `lightonai/LightOnOCR-3-4B` (Apache-2.0). Same server, prompt and settings as the 0.8B model, with one change that it needed: `--image-max-tokens 1280`.

| Pages | Errors (sub/del/ins) | Word error rate | | Seconds a page |
|---|---|---|---|---|
| Set 1, 1920s English, 1,424 words | 1 / 0 / 0 | 0.07% | 24/24 footnote markers | 29 |
| Set 2, London 1757, 685 words | 7 / 0 / 1 | 1.2% | long s: wrote s on 105 words, misread 1, kept none | 18 |
| Set 2, Latin, against Claude Opus | | | 54 and 25 short differences a page | 79 to 139 |
| Set 3, Birmingham 1876, 1,264 words | 0 / 0 / 0 | 0.00% | | 9 to 12 |
| Set 3, Reading 1743, 527 words | 2 / 0 / 0 | 0.38% | long s: wrote s on 63 words, misread 1 | 7 |

- **On modern print it matches Claude**: its one error on set 1 is the footnote number `1` read as `i`, and it left out the signature mark that most other readers copied.
- **On old print it has the same habits as the small model.** It wrote `imagine` and `amounts` for the misprints `imagiue` and `amouuts`, `its` for the printed `it's` three times, and `s` for every long s. On the 1743 pages it wrote `scirrhou` for `ſcirrhous` and `abena` for the italic `ahena`.
- **It is no better than the small model on dense Latin** at this image size: 54 and 25 differences from Claude Opus against the small model's 30 and 31.
- **At the default image size it is not usable on this laptop.** With the default cap of 2,116 image tokens the first page took over ten minutes to encode (3.4 tokens a second), so that run was stopped. At 1,280 it encodes a page in under four seconds.
- So the larger model buys one fewer error on clean modern pages for about five times the time and three times the download. For an offline mode the 0.8B model is the better choice.

### Gemini (hosted)

Run on 31 December through Google's Interactions API with `store` set to false, one page image per request at the default image size (about 1,080 image tokens a page), and the Claude prompt cut down to one page (`gemini_ocr.py`).

**Gemini 3.5 Flash-Lite**

| Pages | Errors (sub/del/ins) | Word error rate | | Seconds a page |
|---|---|---|---|---|
| Set 1, 1920s English, 1,424 words | 3 / 0 / 1 | 0.28% | 24/24 footnote markers | 3 to 16 |
| Set 2, London 1757, three of four pages, 471 words | 4 / 1 / 1 | 1.3% | long s: kept 65 of 66, misread 1 | 2 |
| Set 2, Latin, against Claude Opus | | | 7 and 17 short differences a page | 7 to 8 |
| Set 3, Birmingham 1876, 1,264 words | 3 / 0 / 2 | 0.40% | | 3 to 21 |
| Set 3, Reading 1743, 527 words | 2 / 0 / 0 | 0.38% | long s: kept 63 of 64, misread 1 | 2 to 5 |

- **The closest to Claude of any other reader, on every set.** It kept the long s and both misprints (`ima-giue it amouuts`), and on Latin it differs from Claude Opus in fewer words than Mistral (16 and 14) or Tesseract (16 to 21).
- **Google refused one page.** `burke0030`, a page of a book printed in 1757, came back four times as HTTP 400, "Request blocked due to copyright/recitation content". Nothing in the request can switch that off, so a pipeline that reads with Gemini needs a second reader for refused pages.
- **Telling it about the long s made it write one where there is none.** The prompt says to write `ſ` where the page prints a long s. On six of the eight modern pages (1924 and 1876) it then wrote `ſ` for ordinary `s`, 272 times in all (`firſt`, `cauſe`, `diſeaſe`). The scorers fold `ſ` into `s`, so the table above does not count this. The Claude models were not given that sentence for the modern pages, so I ran the eight modern pages again without it (`--modern`): no `ſ` at all, set 1 at 3 / 0 / 2 (0.35%) and the 1876 pages at 1 / 0 / 1 (0.16%). All that is left on the 1876 pages is one dash, and on set 1 `i` for `1` twice, `ii` for `11`, a stray `1` and the signature mark. Two misreadings of the first run were the sentence at work (`theſ` for `these`, `feas` for `seas`) and did not come back; nor did the footnote asterisk read as the number 3, though with one run each that may be chance. So Gemini has to be told per book whether the long s is there, and told wrongly it does damage.
- Its misreadings with the right prompt for each page: `ii` for `11` and `i` for `1` in footnote references, `HE` for `THE` at a drop capital, `I DEAS` in a heading, `fort` for `ſort`, `adipofa` for `adipoſa`, and `abena` for the italic `ahena`.
- **Cost.** Seventeen pages used 22,097 input tokens and 10,933 output tokens, and no thinking tokens. At the list price of $0.30 and $2.50 per million tokens that is about 0.2 cents a page, or $0.80 for a 400-page book.

**Gemini 3.8 Flash** read one page (`leaf0060`, no errors) in 160 seconds, using 2,578 thinking tokens for 468 of output. Every later request failed with HTTP 503 "currently experiencing high demand" or HTTP 429, including retries spread over three hours. Not measured.

### GPT (hosted)

Run on 31 December through OpenAI's Responses API with `store` set to false, one page image per request, and the image detail and reasoning effort left at each model's default (`openai_ocr.py`). The prompt is the one Gemini was given, with the sentence about the long s sent for set 2 and the 1743 pages only, as it was for the Claude readings.

| Pages | GPT-6.2 Sol | GPT-6 Luna |
|---|---|---|
| Set 1, 1920s English, 1,424 words | 0 / 0 / 1, 0.07%, 24/24 markers | 3 / 4 / 6, 0.91%, 24/24 markers |
| Set 2, London 1757, 685 words | 1 / 1 / 1, 0.4%, long s kept in 106 of 106 | 5 / 1 / 2, 1.2%, long s kept in 104, written `s` in 1, misread in 1 |
| Set 2, Latin, against Claude Opus | no word differs in 2,185 | 5 and 3 short differences a page |
| Set 3, Birmingham 1876, 1,264 words | 0 / 0 / 0 | 0 / 0 / 0 |
| Set 3, Reading 1743, 527 words | 0 / 0 / 0, long s kept in 64 of 64 | 1 / 0 / 0, 0.19%, long s kept in 64 of 64 |
| Seconds a page | 4 to 8, and 30 for a Latin page | 6 to 17, and 32 to 37 for a Latin page |
| Cost a page at list price | 2.5 cents | 0.2 cents |

- **GPT-6.2 Sol read these pages as well as the Claude models.** On the sixteen pages with a key, the only places it differs are page furniture: the signature mark `9` that the Claude models also copied, a Greek catchword, and a word broken across the page end. It misread no word, kept every long s (170 of 170) and both misprints, and read the italic `ahena`.
- **It is independent support for the answer keys.** On the two Latin pages, which have no key, its text is the same as the Claude Opus reading in all 2,185 words; they differ only in where three notes of the apparatus are placed. On set 3, where the key is the Opus reading, it matches word for word. Two models from different makers agreeing on every word is better evidence for those keys than my own checking.
- **GPT-6 Luna, the cheapest model, corrects the printer.** It wrote `imagine` and `amounts` for the two misprints, as the local models did. On the Latin pages I looked at six of its eight differences from Opus on the page image, and in all six the page agrees with Opus: `resurrectio` for `resuscitatio`, `quidem` for `siquidem`, `objectionem` for `obiectionem`, `rationalibiliter` for `rationabiliter`. On the 1743 pages it wrote `tho’` for `altho’`, and on the 1757 pages `Philofophical`.
- Luna's count on set 1 is mostly one footnote written out of order (four words deleted and four inserted). Its misreadings there are `i` for `1` three times and a stray `1`, all in footnote references, and the signature mark.
- **Neither model refused a page** in 36 requests, including the 1757 page Gemini would not read.
- **Cost.** At the default image detail a page is sent at full size: 7,000 to 13,900 input tokens, against about 1,080 for Gemini. Eighteen pages cost $0.45 with Sol (169,696 input and 11,359 output tokens) and $0.04 with Luna (the same input, 43,422 output tokens, three quarters of them reasoning). For a 400-page book that is about $10 and $0.85, or half that through the batch route. A lower image detail was not tried.

### Claude through the API (hosted)

The Claude readings in the overview were made by subagents of a session, not through the paid API. `claude_ocr.py` repeats the test through the API, with full-size images and the same instructions as the other hosted readers. All 18 pages were read by Haiku; the eight long-s pages were repeated, and read once by Sonnet.

| Reader, through the API | Set 1 | Set 2 (1757) | Set 3 (1876) | Set 3 (1743) | Long s kept, of 170 | 400 pages like these | Seconds a page |
|---|---|---|---|---|---|---|---|
| Haiku 5.5, default effort (medium), run 1 | 0.07% | 2.3% | 0.00% | 1.14% | 116 | $0.35 to $0.41 | 4 |
| the same, run 2 | | 4.5% | | 0.38% | 118 | | |
| Haiku 5.5, high effort, run 1 | 0.63% | 0.6% | 0.00% | 0.19% | 168 | $0.55 to $0.62 | 8 to 11 |
| the same, run 2 | | 1.0% | | 0.19% | 168 | | |
| the same, run 3 | | 1.3% | | 1.33% | 167 | | |
| Haiku 5.5, thinking off | 0.14% | 4.2% | 0.00% | 7.59% | 76 | | |
| Sonnet 5.6, default effort | | 0.4% | | 0.00% | 170 | $5.53 | 4 |

- **On modern print the API result matches the subagent result.** Haiku misread no word of sets 1 and 1876 at any setting. The 0.63% is four words in a different order and a signature mark.
- **On long-s print it does not.** At default effort Haiku wrote `f` for the long s in some words (`cafe` for `caſe`) and a plain `s` in many more, and two runs differed widely. The subagent run had kept all 170. The subagents had other instructions around them and could look at a page for longer, so their figures should not be used to predict the API's.
- **High effort nearly removes the problem**: one or no long s read as `f` in each of three runs. Part of what remains in the counts is page furniture.
- **Kraken flagged every misread word.** Over the six Haiku runs on the eight long-s pages, Kraken as second reading flagged 111 of 114 differences from the key. The three it did not flag are one place, where a word broken across the page end runs into the catchword.
- **Thinking must stay on.** With it off, Haiku returned 281 words of a Latin page of about 1,300 and still reported a normal finish. Only a coverage check would notice.
- As the settling judge through the API, Sonnet chose the printed text in 49 of 51 cases at default effort (one reply had no usable answer, and one accepted `fort` for `ſort` where neither reading was right) and in 51 of 51 at high effort, at 0.26 cents a case. One run each.
- The whole test cost about 46 cents. Costs are measured tokens at list prices, on pages of 100 to 380 words; the two Latin pages cost about half a cent each.

### General Mistral models (hosted)

Mistral OCR takes no instructions. Mistral's general models accept images too, and can be told what a long s is. `mistral_chat.py` gives three of them the same pages and instructions as the other hosted readers. One run each, on 31 December 2026.

| Reader | Set 1 | Set 2 (1757) | Set 3 (1876) | Set 3 (1743) | Long s kept, of 170 | Two Latin pages | Seconds a page (set 1) |
|---|---|---|---|---|---|---|---|
| Mistral 5 Flash, low effort | 0.28% | 1.5% | 0.08% | 0.38% | 166 | **returned nothing** | 8 |
| Mistral 5 Flash, default | 0.77% | 9.1% (one page cut off) | 0.32% | 0.38% | 156 | **returned nothing** | 19 |
| Mistral Medium 3.5, default | 0.14% | 1.9% | 0.08% | 3.42% | 80 | 124 short differences from Opus | 5 |
| Mistral Large 4, low effort | 0.28% | 3.2% | 0.08% | 1.14% | 143 | 115 short differences from Opus | 16 |
| Mistral Large 4, default | ten of eighteen pages came back empty and one timed out | | | | | | 81 |

- **Mistral 5 Flash at low effort is the best of them**, far better than Mistral OCR on old print and close to Haiku at high effort. At $0.21 and $0.60 per million tokens, 400 ordinary pages come to about 60 cents, the same as Haiku.
- **It cannot be the reader.** On the two dense Latin pages it spent its whole allowance of 12,000 tokens thinking and returned no text, at both settings.
- **Thinking can use up the reply.** At its default Large 4 did this on ten pages. Neither model can switch thinking off. A reader must treat a reply cut off at the limit as a failure, even when some text came back.
- Medium changed one misprint to the right word (`imagine`) and turned the other into a third form (`amouts`).
- A possible use: a spare first reader from another maker, for pages that are not dense. It was not tried as the settling judge.
- Cost: about 57 cents for the Flash and Large runs, at list prices, plus Medium's 37,508 input and 11,115 output tokens.

### Google Cloud Vision (hosted, conventional)

Google's document text detection is a conventional OCR service: it returns a box and a confidence for every word and symbol, which is what a second reading needs. Run through `images:annotate` with a service account (`google_vision_ocr.py`); an API key made for Gemini was refused. About one second a page.

| Pages | Places where it differs from the answer key | For comparison |
|---|---|---|
| Set 1, 1920s English, 1,400 words | 12 | Kraken 17, Tesseract 18 |
| Set 2, London 1757, 685 words | 86 | Kraken 10, Tesseract `enm` 38 |
| Set 3, Birmingham 1876, 1,264 words | 1 | Kraken 1, Tesseract 6 |
| Set 3, Reading 1743, 527 words | 57 | Kraken 1, Tesseract `enm` 49 |

- **On modern print it is the best conventional reader here.** All twelve of its differences on set 1 are in the footnotes: note numbers, and `I` for `1` in references. It misread no word of body text.
- **It cannot read the long s.** It wrote `f` in 97 of 106 long-s words on the 1757 pages and 62 of 64 on the 1743 pages (`fame`, `thefe`, `Cafes`).
- **It reads print showing through the paper.** On the 1743 pages it returned 31 words that are the other side of the leaf seen in mirror image (`olas vids zol`, `bebeib`).
- So it is a good second reading for books after about 1800 and the wrong one for older books. See the next section for what that does to the number of flags.

### Set 3: two obscure books in new scans

The first two sets are famous texts, which a model could have memorised. These eight pages are from scans that went online after the models were trained (`unseen/`, scored by `unseen/score_unseen.py` under the same body-text rules as `score_vlm.py`). The Claude readings were made the same way as before, by one subagent per model that could open only the page images.

**Birmingham 1876, four pages, 1,264 words**

| Reader | Errors (sub/del/ins) | Word error rate |
|---|---|---|
| Claude Opus, Sonnet and Haiku | 0 / 0 / 0 each | 0.00% |
| GPT-6.2 Sol and GPT-6 Luna | 0 / 0 / 0 each | 0.00% |
| Mistral OCR 4.1 | 0 / 0 / 0 | 0.00% |
| LightOnOCR-3-0.8B and 4B, PaddleOCR-VL-1.8 | 0 / 0 / 0 each | 0.00% |
| Kraken PP-OCRv6 | 1 / 0 / 0 | 0.08% |
| Google Cloud Vision | 1 / 0 / 1 | 0.16% |
| Kraken CATMuS-Print | 4 / 0 / 0 | 0.32% |
| Gemini 3.5 Flash-Lite | 3 / 0 / 2 | 0.40% |
| Tesseract `eng` | 5 / 1 / 2 | 0.63% |

**Reading 1743, four pages, 527 words, 64 with a long s**

| Reader | Errors (sub/del/ins) | Word error rate | Long s: kept ſ / wrote s / misread |
|---|---|---|---|
| Claude Opus, Sonnet and Haiku | 0 / 0 / 0 each | 0.00% | 64 / 0 / 0 each |
| GPT-6.2 Sol | 0 / 0 / 0 | 0.00% | 64 / 0 / 0 |
| GPT-6 Luna | 1 / 0 / 0 | 0.19% | 64 / 0 / 0 |
| Kraken CATMuS-Print | 1 / 0 / 0 | 0.19% | 0 / 64 / 0 |
| Gemini 3.5 Flash-Lite | 2 / 0 / 0 | 0.38% | 63 / 0 / 1 |
| LightOnOCR-3-4B | 2 / 0 / 0 | 0.38% | 0 / 63 / 1 |
| Kraken PP-OCRv6 | 1 / 0 / 1 | 0.38% | 16 / 46 / 0 (2 mixed) |
| PaddleOCR-VL-1.8 | 3 / 0 / 0 | 0.57% | 50 / 12 / 2 |
| LightOnOCR-3-0.8B | 4 / 0 / 0 | 0.76% | 0 / 61 / 3 |
| Mistral OCR 4.1 | 38 / 1 / 0 | 7.40% | 0 / 30 / 34 |
| Tesseract `enm` | 50 / 8 / 8 | 12.5% | 47 / 0 / 17 |
| Google Cloud Vision | 62 / 0 / 31 | 17.7% | 2 / 0 / 62 |
| Tesseract `eng` | 88 / 3 / 5 | 18.2% | 0 / 0 / 64 |

- **The Claude models read obscure books as well as famous ones.** All three made no word error on either book and kept all 64 long-s words. They also kept the unusual names and spellings as printed: `Ojibbeway`, `Frederic Alsop`, `Collisson`, `Histrio-mastix`, `ſtiled`, `Expence`, `Stipticity`. So the earlier scores were not memory of Aquinas and Burke. GPT-6.2 Sol did the same.
- **The other readers' habits carried over.** Mistral again read the long s as `f` in about half the words that have one (34 of 64). LightOnOCR again modernised: the small model wrote `styled` for `ſtiled`.
- **One italic letter split the readers.** The 1743 book prints `tria Vaſaria ahena` in italic, where the italic `h` curls in at the foot. All three Claude models, both GPT models and Google Vision read `ahena`; Gemini, Mistral, both LightOnOCR models, PaddleOCR-VL and both Kraken models read `abena`. The same letter ends `Bath-` a few lines above, and the italic `b` of `Membrana` on another page has a different shape, so the key has `ahena`. It is also the only reading that is a word: `ahena` is Latin for "of bronze", and the sentence is about the three vessels of a Roman bath.
- One ligature in the 1743 pages could be `æ` or `œ` (`Cæliac`); the scorer accepts both.
- Clean 1876 print is easy for everything: the worst reader made eight errors in 1,264 words. It says little about which reader is best, only that none of them falls apart on a book it has not seen.

### Does a second reading catch the first reading's mistakes?

`tworeads.py` takes each first reading's word errors against the answer key (note markers left out) and asks whether the second reading differs at that spot, so that a comparison would send it to be settled.

**Set 2, London 1757** (errors, then how many of them each second reading flags)

| First reading | Errors | Tesseract `enm` | Kraken CATMuS | Google Vision | LightOnOCR-3-0.8B as the second reading |
|---|---|---|---|---|---|
| Claude Opus | 0 | | | | |
| Claude Sonnet | 1 | 1 | 1 | 1 | 1 |
| Claude Haiku | 2 | 2 | 2 | 2 | 2 |
| GPT-6.2 Sol | 2 | 2 | 1 | 2 | 1 |
| Gemini 3.5 Flash-Lite (three pages) | 4 | 4 | 3 | 3 | 3 |
| GPT-6 Luna | 6 | 6 | 5 | 4 | 2 |
| LightOnOCR-3-4B | 7 | 7 | 7 | 7 | 5 |
| PaddleOCR-VL-1.8 | 7 | 7 | 5 | 7 | 4 |
| LightOnOCR-3-0.8B | 6 | 6 | 4 | 5 | (PaddleOCR-VL: 3) |
| Mistral OCR 4.1 | 32 | 31 | 30 | 8 | 28 |

**Set 3, Reading 1743**

| First reading | Errors | Tesseract `enm` | Kraken CATMuS | Google Vision |
|---|---|---|---|---|
| Claude Opus, Sonnet, Haiku | 0 each | | | |
| GPT-6.2 Sol | 0 | | | |
| GPT-6 Luna | 1 | 1 | 1 | 1 |
| Gemini 3.5 Flash-Lite | 2 | 2 | 1 | 1 |
| LightOnOCR-3-4B | 2 | 2 | 1 | 2 |
| LightOnOCR-3-0.8B | 3 | 2 | 3 | 2 |
| PaddleOCR-VL-1.8 | 3 | 3 | 2 | 1 |
| Mistral OCR 4.1 | 35 | 33 | 34 | 12 |

**Flags a page, with a Claude reading first** (the work this makes for the settling step)

| Pages | Kraken | Tesseract | Google Vision |
|---|---|---|---|
| Set 1, 1920s English | 4.2 | 4.2 | 2.8 |
| Set 2, London 1757 | 2.5 to 2.8 | 9.5 to 9.8 | 21.5 to 22.0 |
| Set 3, Birmingham 1876 | 0.2 | 1.5 | 0.2 |
| Set 3, Reading 1743 | 0.2 | 12.2 | 14.2 |

(Kraken with PP-OCRv6 and Tesseract `eng` on the modern pages, Kraken with CATMuS-Print and Tesseract `enm` on the two old books.)

- **Kraken is the second reading to use for old print.** With a Claude reading first it raises 0.2 to 2.8 flags a page on the two long-s books, where Tesseract raises 10 to 12 and Google Vision 14 to 22, nearly all of them their own misreadings of the long s.
- **A second reading that makes the same mistake finds nothing.** Google Vision flags only 8 of Mistral's 32 errors on set 2 and 12 of 35 on the 1743 pages, because both read the long s as `f`. Tesseract missed `fo` for `ſo` for the same reason.
- **Kraken has one blind spot of this kind too.** On the 1743 pages it read the italic `ahena` as `abena`, as five of the vision models did, so for them that error goes unflagged. With a Claude reading first the two differ there, and the settling step has to choose (see the next section).
- The other errors Kraken left unflagged on set 2 are the Greek catchword and a word broken across the page end, not misread words of body text. GPT-6.2 Sol's two "errors" on set 2 are exactly these.
- **Two vision models do not check each other.** LightOnOCR and PaddleOCR-VL agree on `imagine` for the misprint `imagiue`, and so do the two LightOnOCR models, so comparing them finds nothing there. Tesseract and Kraken both read the misprint as printed. This is one case on four pages, but it is the failure the method is built around. GPT-6 Luna made the same two corrections, and with LightOnOCR as its second reading only 2 of its 6 errors are flagged.
- On set 1 the only errors left unflagged are the signature mark `9`, which most readers also copied, and a footnote number `1` read as `I`.
- For modern print Google Vision makes the fewest flags (2.8 a page on set 1 against 4.2). It costs about $1.50 for 1,000 pages and sends every page to a second company; Kraken is free and local.

### The settling step: can a model choose between two readings?

When the two readings differ, the plan cuts the printed line out of the page and asks a model which reading matches it: the first, the second, or neither. `settle.py` tests that step on the differences found above.

**The cases.** Every place where one of the eight first readings differs from Kraken on the sixteen keyed pages, left out when the difference is only spacing, a hyphen, a footnote marker or the long s written as `s`, when it is longer than three words, or when it sits at the page edge. Mistral alone wrote `f` for a long s so often that only twenty of those cases were kept. The GPT readings were made after the cases were fixed and add none. That leaves 51 cases (`settle/cases.json`), each with a strip of one to three printed lines and the two readings with the disputed word in brackets. Which reading is called A is fixed by a hash, so position gives nothing away. The judges were told to go by the letter shapes, to keep misprints and old spellings, and that a long s is the letter `s`.

| Kind of case | Cases | Claude Opus | Claude Sonnet | GPT-6.2 Sol | Claude Haiku | Gemini 3.5 Flash-Lite |
|---|---|---|---|---|---|---|
| The first reading wrote `f` for a long s (`cafe` for `caſe`) | 30 | 30 | 30 | 30 | 8 | 7 |
| Another mistake by the first reading | 9 | 9 | 9 | 9 | 9 | 8 |
| A mistake by the second reading | 11 | 11 | 11 | 9 | 9 | 5 |
| Neither reading right | 1 | 1 | 1 | 1 | 0 | 0 |
| **All** | **51** | **51** | **51** | **49** | **26** | **20** |

- **Claude Sonnet and Claude Opus chose the printed text in all 51 cases.** That includes the two misprints (`imagiue` and `amouuts`, against a first reading that had corrected them), `ſtiled` against `styled`, `maiming` against `making`, the italic `ahena` against Kraken's `abena`, and the one case where neither reading was right, for which both gave the printed word.
- **GPT-6.2 Sol, a judge from another maker, chose the printed text in 49.** It got every long-s case, both misprints and the "neither" case right. Its two misses are both places where the first reading was right: it chose `I` for the footnote reference `1`, and Kraken's `abena` for `ahena`, a word it had read correctly when it transcribed the whole page.
- **The two cheapest models cannot be the judge for a long-s book.** Shown `cafe` and `case` beside the printed `caſe`, Claude Haiku chose the `f` reading in 22 of 30 cases and Gemini Flash-Lite in 23, although the instructions say the long s is an `s`. Haiku had kept every long s when it transcribed these same pages, so this is a weakness in choosing between two given words, not in seeing.
- **Both were good at everything else in the old books.** Haiku got all nine of the other first-reading mistakes right and Gemini eight: every judge kept both misprints and the old spelling.
- **Small footnote type beat them too.** Both chose `I` for the footnote reference `1` and `II.` for `11.`, and Gemini also got a footnote number wrong and chose `TOW` for `NOW`, the opening word of a section.
- **On `ahena`**, the word that split the readers, Opus, Sonnet and Haiku chose `ahena`. GPT-6.2 Sol chose `abena`, and Gemini answered "neither" and then wrote `abena`.
- **With a Claude reading first, there is little to settle.** Only 11 of the 51 cases arise from a Claude first reading, on sixteen pages, and in all of them Claude was right and Kraken wrong. Sonnet and Opus kept the Claude reading in all 11; GPT-6.2 Sol and Haiku gave up 2 each and Gemini 6. The other 40 cases come from the other first readers, 28 of them from Mistral.
- What this means for the plan: the settling step works, but only with a judge at the level of Claude Sonnet or GPT-6.2 Sol. A judge from another maker is possible. Here it did slightly worse than a Claude model judging, and both its misses overruled a first reading that was right. Flags are few (0.2 to 4.2 a page with Kraken second), so the stronger judge costs little: the 51 cases cost GPT-6.2 Sol 6.5 cents (30,244 input and 460 output tokens).

Limits of this test: the cases are few and of few kinds, with thirty of the same kind from two books. The Claude answers in the table came from one subagent per model, which was given the strips and nothing else; Sonnet was then asked through the API too (see "Claude through the API"). The plan wants the judge to be a different model from the first reader, so that the two do not share a blind spot; the judges from other makers were GPT-6.2 Sol and the cheapest Gemini, and the larger Gemini could not be reached. And this test cannot show a blind spot shared by reader and judge, because the Claude first readings made no error for the judge to catch.

## Caveats

1. **Small.** Sixteen pages with a key and two with a partial check, from five books: about 3,900 words with a key. Two clean books, of 1924 and 1876, supply two thirds of them.
2. **The answer keys are mine.** For set 1 I aligned the readings, looked at the page image wherever any two disagreed, and wrote down what the page prints. For set 2 (h1 to h4) the key is the text all three Claude models agreed on, which I then read against the page images, with crops at full resolution wherever Tesseract or Kraken differed. So Opus's 0.0% on set 2 is partly true by construction. What is independent is that three models agreed on 702 words and that two classical engines confirm the same text. For set 3 I aligned thirteen readings of each page and looked at the page image wherever any one of them differed from the rest. Each time the image agreed with the Claude Opus reading, so the key files are that reading, and the Claude scores of 0.00% on set 3 are again partly true by construction. What is independent there: Sonnet and Haiku, reading separately, matched it word for word, and Kraken matched it in all but one word of the 1743 pages. The one doing the checking was also a Claude model, so a blind spot shared by Claude models would not show. A person should spot-check the keys before much is built on them. Since then GPT-6.2 Sol, a model from another maker, has read all eighteen pages: apart from three pieces of page furniture it agrees with the keys in every word on sets 1 to 3, and with the Opus reading in every word of the two Latin pages. That is the strongest independent check the keys have had, though two models can still share a mistake.
3. **Agreed text is not proven text.** Where every reading agrees and is wrong, this method cannot see it.
4. **Most Claude readings did not go through the API.** Those under `claude_probe/` were made by subagents of the session that wrote this, one per model, each allowed only to open the images and write its own files. The session log records the model that answered (`claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5`) and shows no other file was opened. The harness showed each image scaled to at most 1,568 pixels on its longer side (2,576 for the 1757 pages). The API runs, reported separately, sent the full images and gave worse results for Haiku on long-s pages.
5. **Famous texts.** Aquinas and Burke are in every training set, and a model could in principle recall the words. Set 3 was added to test that, and the Claude models read it as well as the famous texts. Its limits: both books are cleanly printed, eight pages is few, and the works may exist in other copies that a model has seen, even though these scans are new.
6. **Speed** is wall time on a laptop CPU, including model loading where the tool reloads per page (Kraken, Marker). It ranks the engines; it is not a tuned figure.
7. **The local vision models were run on whole pages.** That is how LightOnOCR is meant to be used. PaddleOCR-VL is meant to be given regions cut out by its own layout model, which was not installed, so its footnote order and its failure on the dense Latin page may not happen in its full pipeline. LightOnOCR-3-4B was run with fewer image tokens than the 0.8B model (1,280 against 2,116), because the default was too slow on this machine, so the two are not compared like for like on the dense Latin pages. Not tested: Granite Docling v2 (its llama.cpp support is still an open pull request, so the stock server does not load it), and any quantisation other than those named.
8. **`score_vlm.py` is a little kinder than the other scorers.** It rejoins a word the model left split as `impos- sible`, joins capitals printed with spaces between them (`S E C T.`), and on set 2 it does not ask for the running head, catchword or signature mark. `unseen/score_unseen.py` follows the same rules, and does not count a dash read as a hyphen.
9. **The hosted services were tried once each, at default settings.** Mistral read 22 pages, Gemini answered about 90 requests, Cloud Vision 33, and OpenAI 36 page requests and 51 for the settling test, all on 31 December 2026. These services change without notice, and Gemini 3.8 Flash could not be reached at all that day.

## Reproducing

```sh
python3 -m venv .venv && .venv/bin/pip install pillow rapidfuzz tesserocr kraken cryptography anthropic   # about 1 GB with PyTorch
cd experiments/pilot
sh fetch.sh                       # 31 pages and OCR files, about 50 MB
sh run_engines.sh                 # hOCR parse, Apple Vision, Marker (Marker downloads model weights; see below)
python tesseract_ocr.py <tessdata dir> eng script/Latin eng+lat
python kraken_ocr.py catmus <catmus-print-fondue-large.mlmodel>
python kraken_ocr.py ppocr <ppocrv6-medium.safetensors>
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
llama-server -m LightOnOCR-3-4B.Q4_K_M.gguf --mmproj LightOnOCR-3-4B.mmproj-f16.gguf --port 8118 -c 16384 -np 1 -ngl 99 \
    --image-max-tokens 1280 --chat-template-kwargs '{"enable_thinking": false}'
python local_vlm.py lighton4b --max-edge 2048 --temp 0.2 --top-p 0.9
GEMINI_API_KEY=... python gemini_ocr.py gemini35lite --model gemini-3.5-flash-lite      # paid: about 0.2 cents a page
GEMINI_API_KEY=... python gemini_ocr.py gemini35lite_modern --model gemini-3.5-flash-lite --modern --only leaf0060 leaf0100 leaf0141 leaf0144
OPENAI_API_KEY=... python openai_ocr.py gpt62sol --model gpt-6.2-sol       # paid: about 2.5 cents a page
OPENAI_API_KEY=... python openai_ocr.py gpt6luna --model gpt-6-luna        # paid: about 0.2 cents a page
MISTRAL_API_KEY=... python mistral_chat.py mistral-5-flash_low --model mistral-5-flash --effort low      # paid: also run with mistral-medium-3-5 and mistral-large-4
python claude_ocr.py haiku55api --model claude-haiku-5-5       # paid: about 0.1 cents a page; signs in with `ant auth login` or ANTHROPIC_API_KEY
python claude_ocr.py haiku55api_high --model claude-haiku-5-5 --effort high
python claude_ocr.py sonnet56api --model claude-sonnet-5-6 --only burke0030 burke0060 burke0100 burke0150 ingram0020 ingram0040 ingram0060 ingram0080      # paid: about 1.4 cents a page
GOOGLE_CREDENTIALS_JSON="$(cat service-account.json)" python google_vision_ocr.py      # paid after 1,000 pages a month
python score_vlm.py               # add  -v  to list every error

# set 3: fetch it before the readers above, so that they read its pages too
sh unseen/fetch_unseen.sh         # eight pages, about 6 MB
PILOT_DATA=$PWD/data/unseen python tesseract_ocr.py <tessdata dir> eng enm
PILOT_DATA=$PWD/data/unseen python kraken_ocr.py catmus <catmus-print-fondue-large.mlmodel>
PILOT_DATA=$PWD/data/unseen python kraken_ocr.py ppocr <ppocrv6-medium.safetensors>
python unseen/score_unseen.py     # add  -v  to list every error
python tworeads.py                # add  -v  to list the errors no second reading flagged

python settle.py cases            # the settling test: writes settle/cases.json and the line strips under data/settle/
GEMINI_API_KEY=... python settle.py ask gemini-3.5-flash-lite      # paid: one small request a case
OPENAI_API_KEY=... python settle.py ask gpt-6.2-sol --model gpt-6.2-sol     # paid: about 0.13 cents a case
python settle.py ask claude-sonnet-api-high --model claude-sonnet-5-6 --effort high      # paid: about 0.26 cents a case
python settle.py score            # add  -v  to list each judge's wrong choices,  --first claude  for the cases a Claude reading gives rise to
```

Model files: LightOnOCR-3-4B from <https://huggingface.co/mradermacher/LightOnOCR-3-4B-GGUF> (Apache-2.0); Tesseract language data from <https://github.com/tesseract-ocr/tessdata_best>; CATMuS-Print from <https://zenodo.org/records/10592716> (CC BY 4.0); PP-OCRv6 for Kraken from <https://zenodo.org/records/21788410> (Apache-2.0).

The fetch scripts send a plain tool name as User-Agent and wait a second between requests, as the Archive asks of automated clients: <https://archive.org/developers/bots.html>. Set `USER_AGENT` to change it.

## What is not committed

`data/` is ignored by git, for two reasons. The page images belong on the Archive, not in this repo. And the Marker outputs were made with Datalab's Surya weights, whose licence asks that the licence be applied to the model's output as well as the model (clause 8 of <https://raw.githubusercontent.com/datalab-to/marker/master/MODEL_LICENSE>). Until that is settled the outputs stay local and only the scores derived from them are reported.

The answer keys and the Claude transcriptions are committed. They are transcriptions of public-domain pages. So are the settling test's cases and the judges' answers (`settle/`), which hold a few words each; the line strips they refer to are cut again by `settle.py cases`.

## The prompt used for the Claude readings

Set 1 and set 2 used the same instructions, with set 2 adding the lines about old letterforms, columns and margins. Set 3 used them too, with the sentence about the long s given for the 1743 pages only. `gemini_ocr.py` and `openai_ocr.py` send the same text for one page, and the judges of the settling test were given the instructions in `settle.py`.

> This is a transcription accuracy test. Transcribe the scanned book pages exactly as printed, using only your own reading of the images. Transcribe every printed character on the page from top to bottom. Keep the printed line breaks: one printed line per output line. Keep end-of-line hyphens as printed. Do not rejoin words. Do not correct, modernise or complete anything. Spell every word, numeral and abbreviation exactly as printed, even if it looks odd or old-fashioned. If a character is unreadable, write [?]. Do not guess from memory of any text you may recognise: write only what is on the page. Where the page prints a long s, write ſ, not s and not f. Write superscript footnote numbers as a caret and the number. A page printed in two columns: transcribe the whole left column first, then the right. Notes printed in the outer margins go last, under a line reading [margin]. Ignore handwriting, stains, show-through and library stamps.
