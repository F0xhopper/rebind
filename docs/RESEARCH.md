# Rebind: research findings

Research done on 30 and 31 December 2026 for Rebind, a tool that turns scanned or badly OCR'd books into clean, reflowable EPUBs. The plan built on these findings is in [`PLAN.md`](PLAN.md).

**Updated after a second round of tests.** Section 1.10 is newer than the rest of section 1 and wins wherever the two differ. The most important change: through its real API, Claude Haiku is less reliable on old print than the first test showed.

## How to read this document

Two kinds of statement appear here, and they are kept apart.

- **Measured** means I ran it on this project's machine and the scripts and results are in [`experiments/pilot/`](../experiments/pilot/README.md). Section 1 is entirely measured. Elsewhere a measured fact is marked "(measured, §1)".
- **Read** means it comes from a web page, paper, repository or documentation page. Every such claim carries its link. The reports in [`research/`](research/README.md) hold the full detail and say, claim by claim, whether the source was opened or only seen as a search snippet.

Paragraphs headed "What this means" are my judgement, not findings.

Prices, model names and leaderboard positions are as of 31 December 2026 and will date quickly.

## Short answers to the brief's questions

1. **Is Mistral's OCR the best choice?** No, and this is now measured. On modern print it reads well but puts footnotes out of order. On long-s print it read 62 of 170 long-s words with an `f`. Mistral's general models do better: 5 Flash comes close to Claude Haiku, but returned nothing for dense Latin pages. (§1.10, §2.2)
2. **Is Claude good at this?** Yes, with the right settings. Through the API, Haiku misread no word on 2,688 words of modern print. On 1,212 words of old print it made 0.2% to 1.3% errors at high effort and up to 4.5% at its default. Sonnet misread none. GPT-6.2 Sol is as good as Sonnet and dearer. A Claude reading is a strong first reading and cannot be trusted alone. (§1.10, §2.3, §3)
3. **What else was tested?** Gemini Flash-Lite, two GPT-6 models, Google Cloud Vision, four Mistral models and three local models, all on the same pages. Google Cloud Vision is the fastest good second reader for modern print and cannot read the long s. Kraken is the best second reader for old print. (§1.10)
4. **Does reading every page twice catch errors?** In every pilot run so far, yes: over six runs of Haiku on old pages, Kraken flagged every misread word. The limit is an error both readers share, and one was found: an italic letter that Kraken and five models all misread the same way. How often that happens on a whole book is still unknown. (§1.10, §3)
5. **Should a language model clean up the text?** No. Three studies found that LLM correction of historical OCR makes text worse or mostly changes spelling conventions, and the tools that did this have been walking it back. A model should choose between readings and label lines. It should not retype. (§3.4)
6. **Is pdf-craft already good enough?** No. It cannot run its OCR locally on a Mac, its footnote linking is off by default and its careful mode depends on a proprietary hosted scoring service, it deletes hyphens and dashes at line ends without checking, it drops printed page numbers, and it has no second reading or review step. Nothing else found is good enough either. (§6)
7. **What does a well-made EPUB contain?** A hand-built container that passes EPUBCheck and Ace, a real contents list and landmarks, a page list tied to the printed page numbers, footnotes linked both ways and marked up so readers show them as pop-ups, honest metadata, a restrained stylesheet that leaves font and size to the reader, and language tags on foreign phrases. Report 04 turns this into a 70-item checklist. (§5)
8. **How should quality be measured?** Against page-by-page transcriptions tied to the same scan, which exist on English Wikisource for good stand-in books. Two of the books suggested in the brief have no usable reference at all and need hand-keyed sample pages. One number is not enough: report word errors, omissions, unsupported insertions, moved blocks, wrong-but-real words, and footnote and heading scores separately. (§7)
9. **What shape and language?** Python: a library, a worker that runs books, an HTTP API over them, and a small command line. A web page later uses only the API. (§8, reports 08, 09 and 12)
10. **What does a book cost?** About $2 for 400 pages with the recommended engines, up to about $3 when the readings differ a lot, and nothing when everything runs locally. (Plan, section 11)
11. **What are the legal traps?** Three libraries that must never be imported (ebooklib, PyMuPDF, the Standard Ebooks toolset), one family of model weights whose licence reaches the output (Datalab's Surya and Chandra), source-site terms (CCEL, Project Gutenberg, the Internet Archive's rules for bots), and UK copyright in translations, which runs 70 years after the translator's death. (§10)

---

## 1. What I measured

All of this is reproducible from [`experiments/pilot/`](../experiments/pilot/README.md), which also lists the caveats in full. The important ones are repeated in §1.9.

### 1.1 The machine

MacBook Pro (Mac16,8), Apple M4 Pro, 12 cores, 24 GB of memory, macOS 27.3.1, 164 GB free. Already installed: Python, uv, pandoc 3.15, Calibre 9.21.0, Marker 2.2.1, Poppler, Node, Go, Rust, Swift. Not installed system-wide: Tesseract, Java, OCRmyPDF. For the pilot I put a Java runtime, EPUBCheck 5.4.0, Tesseract (through the `tesserocr` wheel) and Kraken 7.3 inside the repo's ignored folders.

### 1.2 Clean 1920s print with footnotes: four pages, 1,424 words

The book is the one named in the brief: *Summa Contra Gentiles*, book 1, 1924, Internet Archive `summacontragenti01thomuoft`. I checked the item: 240 leaves at 400 ppi, scanned in 2008, with ABBYY text from 2008. 140 of the 240 leaves have a footnote line holding two or more notes side by side.

| Reading | Word errors | Footnote markers found (of 24) | Seconds per page |
|---|---|---|---|
| Claude Fable 5.2, Opus 5.6, Sonnet 5.6, Haiku 5.5 (each) | 0.07% | 24 | not timed |
| Marker 2.2.1 in VLM mode (Surya 2.5) | 0.35% | 24 | about 7.5 |
| ABBYY 2008, as published by the Archive | 0.70% | 23 | none |
| Kraken 7.3 with PP-OCRv6 | 1.90% | 12 | 11.4 |
| Tesseract 5.5.4 `eng` | 2.81% | 1 | 2.0 |
| Tesseract 5.5.4 `eng+lat` | 2.95% | 0 | 2.4 |
| Apple Vision | 3.09% | 2 | about 0.1 |
| Kraken 7.3 with CATMuS-Print | 3.09% | 1 | 9.5 |
| Tesseract 5.5.4 `script/Latin` | 3.65% | 0 | 2.7 |
| Marker 2.2.1 in fast mode (Indra) | 5.48% | 13 | about 10 |

- The Claude figure is one extra token per reading: a printed signature mark that the answer key leaves out. No word was misread.
- Tesseract, Apple Vision and Kraken with CATMuS lose most of their points on superscript footnote numbers, which they drop or read as `°` and `®`. Among engines that return word positions, only ABBYY reliably saw them.
- Surya's five errors were all numerals. ABBYY's ten errors were all words that Surya read correctly. **On these pages the two best independent readings shared no error.**
- **The footnote reordering reported in the brief reproduced.** Marker's fast mode read side-by-side footnotes down the columns on two of the four pages and scrambled a chapter heading. Its VLM mode did not.
- **The dropped last line did not reproduce** in the 21 pages I compared. That does not clear Marker: its issue tracker records the same fault (§6).
- Apple Vision's "language correction" option removed text without any signal. It should be off.

### 1.3 Engines against each other: 21 pages

About 345 words a page. Any two readings disagree in 5 to 11 places a page, after folding quotes, dashes and ligatures: ABBYY against Surya 5.3, ABBYY against Apple Vision 10.0. All four agree on 94 to 95% of words. The share of each engine's words that no other engine confirms: Surya 0.53%, ABBYY 1.10%, Indra 1.81%, Apple Vision 2.07%.

**What this means.** A review queue built from raw disagreements would hold several items a page. Most are trivial (a footnote marker, a line-end hyphen, punctuation), so disagreements have to be sorted by kind before anyone looks at them.

### 1.4 Type from 1757 with the long s: four pages, 702 words

Burke's *Philosophical Enquiry*, London 1757 (`enqphilosophical00burkrich`). 106 of the 702 words are printed with a long s (ſ). The comparison treats ſ and s as the same letter, so the error figures are about words, and a separate column says what was done with the long s.

| Reading | Word errors | The 106 long-s words |
|---|---|---|
| Claude Opus 5.6 | 0.0% (see §1.9) | all kept as ſ |
| Claude Sonnet 5.6 | 0.1% | all kept as ſ |
| Claude Haiku 5.5 | 0.4% | all kept as ſ |
| Kraken 7.3 with CATMuS-Print | 2.1% | 105 written with s, 1 misread |
| Tesseract 5.5.4 `enm` | 8.0% | 92 kept as ſ, 14 misread |
| Apple Vision | 18.1% | all misread as f |
| The Archive's published text (Tesseract 5.3.0 `eng`) | 19.7% | all misread as f |
| Tesseract 5.5.4 `eng` | 20.4% | all misread as f |
| Tesseract 5.5.4 `script/Latin` | 23.8% | all misread as f |

- One page prints `ima-giue it amouuts` for "imagine it amounts", two turned letters. **Every reading kept the misprint**, the three Claude models included.
- Kraken with CATMuS-Print wrote a plain s for every long s. The model's record says its transcriptions drop letter variants "except the long s" (<https://zenodo.org/records/10592716>), so this is a case where the measurement and the documentation differ.
- The `script/Latin` Tesseract model has ſ in its character set (<https://github.com/tesseract-ocr/langdata_lstm>) and still never produced one.

**What this means.** For books printed before about 1800, ordinary Tesseract cannot be the second reader: it would disagree on one word in five and bury the real problems. The Archive's own text for such scans has the same fault. Kraken with a model trained on early print is the conventional engine to pair with a model reading.

### 1.5 Latin in two columns with margin notes: two pages, about 2,180 words

Leonine edition of Aquinas, volume 4, Rome 1882 (`operaomniaiussui04thom`). There is no answer key for these pages, so the numbers are differences between readings.

- The three Claude readings differ from each other in at most 4 words a page. Opus and Sonnet do not differ at all on one page.
- Tesseract `lat` differs from them in 16 to 21 words a page, about 1.4% to 2%. Those I looked at are Tesseract errors: `mihil` for *nihil*, `lamen` for *tamen*, `xix` for *xlix*.
- **Haiku wrote *aeternum* where the page prints *aeviternum*.** A common word replaced a rare one. Opus, Sonnet and Tesseract all read *aeviternum*, so any second reading exposes it.
- Haiku read the small Greek letters that key the critical apparatus as `0` and `×`.
- All readings kept the columns in order. Tesseract's layout analysis placed the margin notes after the body.

### 1.6 Ten finished EPUBs, and the validator

I ran EPUBCheck 5.4.0 on ten EPUBs made with the current Marker and pandoc workflow. Six have no errors. Four have one or two (codes NCX-001, RSC-005, RSC-007, RSC-011, RSC-012). The *Summa* EPUB among them has a contents list, landmarks and 743 linked footnotes, and lacks a page list, a translator role, a source statement and language tagging.

The Internet Archive's own derived EPUB of the same book fails with 8 errors and contains 42 characters of text.

### 1.7 What an Internet Archive item gives you for free

For the *Summa* item I downloaded and parsed: `_hocr.html` (every word with its box and a confidence), `_abbyy.gz` (per-character detail, including 1,467 runs marked italic), `_djvu.txt`, `_page_numbers.json` (which leaf carries which printed page number) and single page images at `https://archive.org/download/<id>/page/n<N>.jpg`. The page-number file is exactly what an EPUB page list needs.

Scans made before 2021 usually carry ABBYY text; later ones carry Tesseract 5 text. A scan uploaded on 30 December 2026 was still processed with Tesseract 5.3.0. In eight items printed between 1740 and 1790 that I sampled, the Archive's text contained no ſ at all.

### 1.8 Checks of other people's code

I downloaded the published source of pdf-craft 2.7.1 and its EPUB writer and confirmed three claims made in §6: the hyphen rule, the Chinese language tag in the EPUB templates, and the hosted footnote scorer. I also re-read the Datalab model licence (§10.2).

### 1.9 Limits of these measurements

- **Ten pages with a checked key, from three books.** This is enough to choose what to test next and to rule a few things out. It is not a ranking.
- **I wrote the answer keys.** For the 1920s pages I aligned all readings, looked at the image wherever any two disagreed, and recorded what is printed. For the 1757 pages the key is the text the three Claude models agreed on, which I then read against the images. Opus's 0.0% there is therefore partly true by construction. The independent facts are that three models agreed on all but three of 702 words, and that Kraken and Tesseract, which share nothing with those models, confirm the same text wherever they read it correctly.
- **Text every reading agrees on was not audited.**
- **The Claude readings did not use the API.** They were made by subagents of the research session, one per model, restricted to opening the page images. The session log names the answering model and shows no other file was read. Images were shown at 1,568 pixels on the long side (2,576 for the 1757 pages). Speed and cost through the API are estimates (§9).
- **Aquinas and Burke are famous.** A model might be recalling the words. Against that: printed line breaks were reproduced, two misprints were kept, and a page of Cajetan's commentary was read as consistently as the rest. Obscure books still need testing.

### 1.10 The second round: real APIs, more engines, new scans

Done on 31 December 2026. Full tables, scripts and limits: [`experiments/pilot/README.md`](../experiments/pilot/README.md). Two obscure books in scans newer than the models were added, so there are now sixteen pages with an answer key, from four books, and two Latin pages without one.

| Reader | 1920s | 1876 | 1757, long s | 1743, long s | Cost of 400 pages |
|---|---|---|---|---|---|
| Claude Haiku 5.5, default effort | 0.07% | 0% | 2.3%, 4.5% | 1.1%, 0.4% | $0.41 |
| **Claude Haiku 5.5, high effort** | 0.63% (word order) | 0% | 0.6%, 1.0%, 1.3% | 0.2%, 0.2%, 1.3% | $0.55 to $0.62 |
| Claude Sonnet 5.6 | not run through the API | not run | 0.4% | 0% | $5.53 |
| GPT-6.2 Sol | 0.07% | 0% | 0.4% | 0% | about $9.40 |
| GPT-6 Luna | 0.91% | 0% | 1.2% | 0.19% | $0.76 |
| Mistral 5 Flash, low effort | 0.28% | 0.08% | 1.5% | 0.38% | about $0.60; fails on dense pages |
| Gemini 3.5 Flash-Lite | 0.28% | 0.40% | 1.3%, one page refused | 0.38% | $0.63 |
| LightOnOCR-3-4B, local | 0.07% | 0% | 1.2%, writes s for ſ | 0.38% | free |
| Mistral OCR 4.1 | 4.28% (footnote order) | 0% | 5.0% | 7.4% | $1.60 |

Several figures in a cell are separate runs. Much of what is left for the best readers is page furniture, not misread words.

- **Settling.** Given the picture of a line and two readings, Claude Sonnet chose the printed text in 51 of 51 cases at high effort and 49 at default. GPT-6.2 Sol got 49, Haiku 26, Gemini Flash-Lite 20.
- **Thinking must stay on** for Haiku: without it, most of one dense page was dropped and the reply looked normal.
- **Cut-off replies are a real failure:** two Mistral models spent the whole allowance thinking and returned nothing.
- **Not measured:** punctuation, italics, headings, paragraphs, poor scans, and the whole chain run together.

---

## 2. OCR engines

### 2.1 What the public leaderboards do and do not say

The brief noticed that rankings disagree. Both claims it found are true at different dates. On OmniDocBench v1.6 PaddleOCR-VL-1.8 scored 97.43 and now sits fourth, behind DT-OCR-1.0 at 97.74; TeleOCR was first earlier and is now ninth (<https://github.com/opendatalab/OmniDocBench>). The benchmark has no historical category, so its top places say little about old books.

olmOCR-Bench is more useful because it has an "old scans" section, and every model does worst there. The best published score on it is 52.5 out of 100 (LightOnOCR-3-4B, <https://huggingface.co/blog/lightonai/lightonocr-3>); Chandra 2 scores 51.1 (<https://huggingface.co/datalab-to/chandra-ocr-2>), Surya 2.5 scores 44.3 (<https://huggingface.co/datalab-to/surya-ocr-2.5>), Tesseract 4 scores 18.4 (<https://github.com/datalab-to/indra/blob/main/docs/benchmarks.md>). The section is letters and typescripts, not books, and the benchmark contains 38 tests that a faithful transcription cannot pass (<https://github.com/allenai/olmocr/issues/485>).

Three benchmarks test old print directly:

| Benchmark | Material | Result |
|---|---|---|
| CHURRO (<https://arxiv.org/pdf/2509.19768>) | 99,491 historical pages; printed English and Latin subsets | Gemini 2.5 Pro 93.3 / 87.5; CHURRO's own 3B model 91.0 / 92.0; Azure 86.1 / 82.6; Mistral 79.3 / 79.8 |
| Clifford et al. (<https://working-papers-in-critical-search.github.io/paper-004-ocr-benchmark/>) | 100 pages of English print, 1612 to 1807 | Gemini 3.5 Flash 2.15% character errors and 0.40% invented words; Chandra 2 2.58%; Tesseract 20.90% |
| InkBench 2.0 (<https://github.com/nealcaren/InkBench>) | 200 printed pages, late 1700s to early 1900s | Gemini 4 Hydrogen 0.952; Gemini 3.8 Flash 0.941; Gemini 3.5 Flash-Lite 0.927; Claude Haiku 5.5 0.923; GPT-6 Luna 0.919; Chandra 2 0.914; Tesseract 5.5.5 0.753 |

Tesseract's 20.90% on early English print in the second row matches what I measured on 1757 pages (§1.4).

**What this means.** Leaderboards built on modern documents cannot pick the engine. The few tests on old print all say the same thing: general vision-language models and the newest OCR-specialised models read old print far better than Tesseract, and the differences between the good ones are small next to the differences between kinds of book. The engine has to be chosen by measuring on Rebind's own books, and it has to be replaceable.

### 2.2 Hosted services

Detail and further sources: [`research/01-hosted-ocr.md`](research/01-hosted-ocr.md).

**Mistral OCR 4.1** (`mistral-ocr-4-1`, general release 31 August 2026: <https://docs.mistral.ai/models/model-cards/ocr-4-1>).

- Price: $4 per 1,000 pages on the pricing page, which I re-checked on 31 December (<https://docs.mistral.ai/inference/pricing>). The launch post gives $2 through the batch API (<https://mistral.ai/news/ocr-4>); the pricing page does not show a batch row.
- Output: Markdown with block-level boxes. Confidence is reported for pages, blocks and words, but positions stop at blocks, and the block types have no footnote type (<https://docs.mistral.ai/capabilities/document_ai/basic_ocr/>).
- The same documentation page says PDFs are rendered at about 1,024 pixels on the long side, that the model can produce text on blank pages, and that "The model can be wrong with high confidence".
- "170 languages" are claimed; Latin is not named.
- Evidence on old print: 79.3 on printed historical English and 79.8 on Latin in CHURRO, behind Azure and well behind Gemini (<https://arxiv.org/pdf/2509.19768>); 73.4% character errors on German newspapers of 1868 and 1877 in METATR, where Gemini had 5.7% (<https://arxiv.org/html/2605.26712>); 57.4 on old scans in an independent rerun of olmOCR-Bench for OCR 4 (<https://github.com/ukanwat/ocr4-structure-benchmark>). The first two predate version 4.
- One published pipeline pinned to OCR 4.1 runs Tesseract beside it to catch invented text (<https://zenodo.org/records/25255219>).
- On pay-as-you-go, opting out of training is not the default (<https://help.mistral.ai/en/articles/323757-do-you-use-my-user-data-to-train-your-artificial-intelligence-models>).

**Google Document AI.** Enterprise OCR $1.50 per 1,000 pages, Layout Parser $10 (<https://cloud.google.com/document-ai/pricing>). Returns boxes and confidence down to single symbols (<https://docs.cloud.google.com/document-ai/docs/enterprise-document-ocr>). Latin is not in its language list (<https://docs.cloud.google.com/document-ai/docs/processors-list>).

**Azure Document Intelligence.** Read $1.50, Layout $10, no batch discount. Word polygons with confidence, and the only documented `footnote` role among the hosted services (<https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/prebuilt/layout>). Latin is listed (<https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/language-support/ocr>). Best conventional service in CHURRO.

**Amazon Textract.** $1.50, or $4 with layout (<https://aws.amazon.com/textract/pricing/>). Latin is not listed and its character set lacks æ and ſ (<https://docs.aws.amazon.com/textract/latest/dg/limits-document.html>). It uses inputs for training unless you opt out (<https://aws.amazon.com/textract/faqs/>). Not worth testing for this material.

**Gemini.** Strongest published results on old print (§2.1). Two cautions. Its measured cost is far above its list price because thinking is billed as output: InkBench measured $22.09 per 1,000 pages for Gemini 3.8 Flash and $1.49 for 3.5 Flash-Lite (<https://github.com/nealcaren/InkBench>), and 3.8 Flash doubles in price on 1 January 2027 (<https://aistudio.google.com/docs/pricing>). And it sometimes refuses public-domain text with a `RECITATION` block: Clifford et al. report three refusals, and a user reports "6 of 18 pages" of a public-domain book refused (<https://discuss.ai.google.dev/t/recitation-blocks-ocr-of-a-public-domain-text/213664>).

**OpenAI.** GPT-6 Luna is mid-table on InkBench. A router's own test found that "16 of 45 transcripts 'corrected' a deliberate misspelling" across models, and that GPT-6 invented values (<https://openrouter.ai/blog/insights/best-ocr-model/>). Prices: <https://developers.openai.com/api/docs/pricing>.

**Others.** Datalab's hosted Marker and Chandra cost $0.50 to $10 per 1,000 pages, $4 for the balanced mode, plus $2 for word boxes (<https://www.datalab.to/pricing>). ABBYY no longer has a self-serve cloud API (<https://www.abbyy.com/cloud-ocr-sdk/licensing-and-pricing/>). Transkribus's print model had 3.67% errors where Gemini 2.0 Flash had 1.27% (<https://arxiv.org/html/2504.00414>).

No hosted service has been independently tested on English long-s print, as far as I could find.

### 2.3 Claude

Facts from the current documentation, read on 31 December 2026 (<https://platform.claude.com/docs/en/build-with-claude/vision>, <https://platform.claude.com/docs/en/about-claude/pricing>, <https://platform.claude.com/docs/en/build-with-claude/pdf-support>):

- An image costs ⌈width ÷ 28⌉ × ⌈height ÷ 28⌉ tokens. Models from Claude 4.7 on accept up to 2,576 pixels on the long side, 4,784 tokens. A book page at that size is about 4,700 tokens.
- PDF input renders each page at the lower standard resolution and adds the PDF's text layer. For OCR it is better to render pages yourself and send images.
- Prices per million tokens, input and output: Haiku 5.5 $0.10 and $0.50; Sonnet 5.6 $2 and $10; Opus 5.6 $4 and $20; Fable 5.2 $8 and $40. The Batch API halves both.
- Thinking is billed as output and cannot be switched off on Sonnet 5.6 or Opus 5.6.
- No word positions and no confidence values are returned.
- The vision page warns that Claude "might hallucinate or make mistakes when interpreting low-quality, rotated, or very small images" and says not to use it "for tasks requiring perfect precision" without human oversight.

Evidence:

- Measured (§1.2 to §1.5): the most accurate reading on every page set, long s kept, misprints kept, footnote markers all found. One real-word substitution in Latin by the smallest model.
- InkBench 2.0: Haiku 5.5 at 0.923 on printed pages, fourth of the models listed above (<https://github.com/nealcaren/InkBench>).
- METATR: Claude Opus 4.5 ranked second on average across historical sets, behind Gemini 3 Pro (<https://arxiv.org/html/2605.26712>).
- Against: in a test that plants single-character misprints, Claude Opus 5.5 kept only 42.24% of them, and that was the best score reported; GPT-6 Astra kept 3.61% (the CHAOS-Bench run reported in <https://arxiv.org/html/2612.04209>).

**What this means.** The last result and my measurement do not contradict each other. My pages had two misprints and the models kept both; the benchmark plants thousands. A model that keeps most misprints will still change some, and a reader of a 100,000-word book cannot see which. That is the whole case for a second reading.

### 2.4 Open-weight models that run locally

Detail: [`research/02-open-ocr.md`](research/02-open-ocr.md).

| Model | Download | Licence (code, weights) | Returns word boxes | Evidence |
|---|---|---|---|---|
| PaddleOCR-VL-1.8 | 1.9 GB | Apache-2.0, Apache-2.0 | no, blocks | OmniDocBench 97.43; keeps 31% of planted misprints |
| LightOnOCR-3 (1B) | 2.0 GB | Apache-2.0, Apache-2.0 | no | old scans 48.3; the 4B version leads at 52.5 |
| Granite Docling V2 (2B) | 3.2 GB as MLX | MIT, Apache-2.0 | no, elements | vendor figures only |
| Surya 2.5 (inside Marker) | 1.4 GB | Apache-2.0, **restricted** | no, blocks | old scans 44.3; 0.35% word errors on my 1920s pages |
| Chandra 2 | 10.6 GB | Apache-2.0, **restricted** | no | old scans 51.1; 2.58% on English 1612 to 1807 |
| olmOCR-2 | 16.6 GB | Apache-2.0, Apache-2.0 | no | needs an NVIDIA card (§6) |
| Tesseract 5 | 15 MB a language | Apache-2.0 | yes, with confidence | §1 |
| Kraken 7.3 | 23 to 64 MB a model | Apache-2.0; CATMuS model CC BY 4.0 | yes, per character | §1 |
| Apple Vision | built in | macOS licence | yes, lines | §1; no Latin among its 33 languages (checked locally) |

- **No vision-language model returns word positions or word confidence.** Only the conventional engines do. Anything that needs to know where a word sits on the page (footnote geometry, checking that every inked line was read, showing a reviewer the right crop) has to get it from a conventional engine.
- PaddleOCR-VL leaves footnotes out of its Markdown by default (<https://www.paddleocr.ai/v3.8.0/en/version3.x/pipeline_usage/PaddleOCR-VL.html>). It has a documented Apple Silicon route (<https://www.paddleocr.ai/v3.8.0/en/version3.x/pipeline_usage/PaddleOCR-VL-Apple-Silicon.html>).
- Small models loop. A test on the 1771 *Britannica* found 20 runaway repetitions in 300 outputs (<https://github.com/davanstrien/ocr-bench>).
- Fidelity varies enormously between models that score alike. In the planted-misprint test PaddleOCR-VL-1.8 kept 31.41%, MiniCPM-OCR 30.83%, OvisOCR3 5.56% (<https://arxiv.org/html/2612.04209>). In a different test that scrambles words, Tesseract, docTR and Gemini 3 Flash rewrote 0.00% of them and olmOCR-2 rewrote 58.63% (<https://arxiv.org/abs/2607.21617>).
- **Datalab's weights (Surya, Chandra, Marker's models) carry a licence that matters.** §10.2.

### 2.5 Summary table

Accuracy columns give the best evidence found for old print. "Mine" means §1. Price is per 1,000 pages.

| Engine | Old-print evidence | Price | Word boxes and confidence | Footnotes, columns, Latin | Licence or terms |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | mine: 0.07%, 0.4% (long s); InkBench 0.923 | about $0.90, $0.45 batch (estimate) | neither | found every marker; kept columns; one Latin substitution | API terms; no training on inputs by default |
| Claude Sonnet 5.6 / Opus 5.6 | mine: 0.07%, 0.1% / 0.0% | about $18 / $36, half in batch (estimate, before thinking) | neither | as above, no substitution seen | as above |
| Gemini Flash family | best published results | $1.49 to $22 measured | neither | untested here | refuses some public-domain text |
| Mistral OCR 4.1 | weak (79 on CHURRO; 57 on old scans) | $4, $2 batch | blocks only; confidence yes | no footnote type; Latin not named | training opt-out not default |
| Azure Read / Layout | 86.1 English, 82.6 Latin (CHURRO) | $1.50 / $10 | both | `footnote` role; Latin listed | cloud terms |
| Google Document AI | not found for old print | $1.50 / $10 | both, to symbols | Latin not listed | cloud terms |
| Internet Archive text (ABBYY, pre-2021 scans) | mine: 0.70% | free | both, plus italics | saw 23 of 24 markers | public |
| Internet Archive text (Tesseract, newer scans) | mine: 19.7% on long s | free | both | long s lost | public |
| Kraken + CATMuS-Print | mine: 2.1% on long s, 3.1% on 1920s | free, about 10 s a page | both | misses superscripts | Apache-2.0, CC BY 4.0 |
| Kraken + PP-OCRv6 | mine: 1.9% on 1920s | free, about 11 s a page | both | sees half the superscripts | Apache-2.0 |
| Tesseract 5 | mine: 2.8% on 1920s, 20% on long s; differs from the Claude readings in under 2% of Latin words | free, 2 to 4 s a page | both | misses superscripts; kept columns | Apache-2.0 |
| Surya 2.5 via Marker | mine: 0.35% | free locally, 7.5 s a page | blocks | found every marker | weights restricted (§10.2) |
| PaddleOCR-VL-1.8, LightOnOCR-3, Granite Docling V2 | modern-document scores only | free locally | blocks or none | untested here | Apache-2.0 |

### 2.6 What this means for the engine choice

- Use **a vision-language model as the first reading** and **a conventional engine as the second**. The first brings accuracy, footnote markers and old letterforms. The second brings word positions, confidence, a different way of failing, and no ability to invent fluent text.
- The second reader depends on the book. Scans with ABBYY text on the Archive already have a good one for free. Books before about 1800 need Kraken with an early-print model. Otherwise Tesseract or Kraken with PP-OCRv6.
- The first reader is Claude Haiku 5.5, at high effort for old print, with Claude Sonnet 5.6 for hard pages and for settling differences (§1.10). A fully offline mode works for clean modern print.
- The same pages have now been run through the real APIs (§1.10). A larger answer key, about 260 pages, is step 6 of the plan.

---

## 3. Faithfulness: how these systems go wrong and how to catch it

Detail: [`research/03-faithfulness.md`](research/03-faithfulness.md).

### 3.1 The failure modes

- Gardella et al. catalogue what vision models do to historical text while scoring well: they leave out the start, end or middle of a page, normalise spelling, add text, and swap words for words that change the meaning. Mean error is far above median error, because a few pages go badly wrong (<https://arxiv.org/abs/2607.24077>).
- Vesalainen et al. give examples from 18th-century English: "Antient" became "Ancient", "Cæsar" became "Caesar" (<https://arxiv.org/abs/2602.14524>).
- Karamolegkou et al. found that a Kraken model trained on the right material matched or beat every vision model, and that refusing to answer on pages of unusual length improved no median result (<https://arxiv.org/abs/2605.27750>).
- Lee et al. showed the rewriting directly by scrambling words on the page (figures in §2.4) (<https://arxiv.org/abs/2607.21617>).
- Marker's own issue tracker has a 58-word invention on a page with show-through, and a document cut off after about 57 pages with a success exit code (§6).

Conventional engines fail differently. Their errors are local and usually visible: a non-word, a missing superscript, `f` for `ſ`. They do not write fluent sentences that are not on the page.

### 3.2 Does reading twice work?

- Ren Yi had two readers transcribe the same fields and found no error in 60 sampled fields where they agreed. Error fell from between 4 and 14% to under 1%. The errors that survived were ones both readers made, an accent and a line-break hyphen (<https://arxiv.org/abs/2605.25781>).
- Boschetti et al. aligned three OCR engines on classical editions and gained 2.49 points of accuracy. They note that the critical apparatus stays worse than the main text, and warn: "Even if all the engines are in agreement, the most probable character could be another one" (<https://static.perseus.tufts.edu/publications/ecdl2009-preprint.pdf>).
- Using several models' disagreement as an uncertainty signal is established for OCR (<https://arxiv.org/abs/2504.11101>).
- The second reading must stay independent. olmOCR feeds the PDF's existing text to the model as a hint (<https://arxiv.org/abs/2502.18443>). For a cross-check that would be self-defeating: a model shown the other reading will tend to copy it.
- Measured (§1): zero shared errors between the two best independent readings on four pages. Every error by a model reader that I found was exposed by another reading.

**Not found anywhere:** how often a vision model and a conventional engine make the same mistake on old book pages; a tested method for confirming that no line was skipped; a study of a language model limited to choosing between two readings.

**What this means.**

- Two readings are the right backbone, and the gap in the literature is exactly the number Rebind needs. The plan measures it first.
- Flag words, not lines. At 2% character error about two lines in three contain an error, so a line-level flag marks most of the page (my arithmetic from line length).
- Agreement is strong evidence, not proof. Agreed text should be spot-checked by sampling, and the report should say how much text rests on two readings and how much on one.
- Positions from the conventional engine allow a coverage check: every inked line it found must correspond to text in the output or to something deliberately dropped. That is the check for a silently skipped last line.

### 3.3 Footnotes can be checked without reading

A printed page constrains its own footnotes. The markers in the text and the numbers on the notes must match one to one. Numbers rise without gaps. A marker is small and raised; a note sits in smaller type below the body. When several notes share a line, their numbers rise along the row. These can be tested mechanically, and the reordering fault in §1.2 fails them.

### 3.4 Should a language model correct the text afterwards?

- Boros et al.: "LLMs mostly degrade the input text" (<https://aclanthology.org/2024.latechclfl-1.14.pdf>).
- Kanerva et al.: an apparent 58.1% improvement from GPT-4o fell to 34.9% once changing ſ to s stopped counting as a correction (<https://arxiv.org/abs/2502.01205>).
- The HIPE-OCRepair 2026 shared task: "abstaining from any edits is a competitive strategy" (<https://arxiv.org/abs/2607.08143>).
- Karamolegkou et al.: LLM correction made six of seven Arabic systems worse (<https://arxiv.org/abs/2605.27750>).
- Humanist, a Mac app very close to this idea, removed its own LLM clean-up pass on 29 December 2026 (<https://github.com/tcarmody/ocr>).

**What this means.** The brief's proposal holds: the model labels and chooses, and never retypes. A choice between two candidate readings, made from the image, is a different task from free correction and is not covered by these results, so it needs its own measurement.

---

## 4. Recovering structure

No single source covers this, so this section draws on how the existing tools do it (§6), what the engines return (§2) and the pilot.

- **Running heads and page numbers.** The Internet Archive's own converter was reworked in late 2026 to detect running heads, keep page-break markers and write a page list (<https://github.com/internetarchive/archive-hocr-tools>). Docling separates "body" from "furniture" in its data model (<https://github.com/docling-project/docling>). Running heads repeat across pages in the same position, which is a test a program can apply without a model. The Archive's `_page_numbers.json` supplies printed page numbers directly (measured, §1.7).
- **Hyphens at line ends.** pdf-craft deletes them unconditionally and the Archive's converter always removes them (§6). Calibre's rule is better: use the document itself as the dictionary, joining a broken word only if the joined form appears elsewhere in the book (<https://manual.calibre-ebook.com/conversion.html>). Old books have many legitimately hyphenated words ("to-day"), so each decision should be recorded.
- **Footnotes.** Marker labels footnote blocks and does not link them. pdf-craft links them only in a mode that calls a paid service (§6). Wikisource's convention for a note that continues on the next page is a `follow` reference (<https://en.wikisource.org/wiki/Help:Footnotes_and_endnotes>), which is the model to copy. Notes should be matched to markers page by page and checked as in §3.3.
- **Headings and contents.** The printed contents page is a second witness: its entries and page numbers should match the headings found in the text. The ICDAR book-structure competitions scored exactly this (<https://arxiv.org/abs/2409.05137> describes a current scoring suite).
- **Paragraphs across page breaks.** pdf-craft joins them with a punctuation rule taken from MinerU, and Marker uses line geometry plus a line-end hyphen (report 05, from their source). The signal is the same in each: a page that ends without sentence-final punctuation, followed by a page that starts without an indent, continues a paragraph.
- **Italics.** The Archive's ABBYY file marks italic runs (measured, §1.7). I did not test italic detection in any other engine; the pilot's prompts told the models not to mark italics.
- **Tables.** Kobo's own guidance is that "tables wider than four columns may not be readable in reflowable EPUB files, particularly on eInk devices" (<https://github.com/kobolabs/epub-spec>). Old theology has few tables, so they can wait.
- **What human projects check.** Distributed Proofreaders runs three proofreading rounds and two formatting rounds, then automated checks with long-lived tools: bookloupe, jeebies (he/be confusions), pptxt, scannos lists, and a comparison tool (<https://github.com/DistributedProofreaders/guiguts-py>). These are GPL and cannot be imported, but their check lists are a ready source of tests.

**What this means.** Most structure can be found by rules over geometry and repetition. A language model is useful for the judgement calls (is this centred line a heading or a quotation?), and it should answer by labelling numbered lines so that it cannot alter them. Its labels need their own guard: nothing labelled "running head" is dropped unless it also repeats across pages.

---

## 5. What a well-made EPUB 3 contains

Detail, including the full checklist: [`research/04-epub-craft.md`](research/04-epub-craft.md).

**Standards and validators.** Write to EPUB 3.3 (<https://www.w3.org/TR/epub-33/>). Validate with EPUBCheck 5.4.0 (<https://github.com/w3c/epubcheck>) and with Ace 1.4.6 for accessibility (<https://daisy.github.io/ace/docs/cli/>). Kindle Previewer has no command line and is a manual check (<https://kdp.amazon.com/en_US/help/topic/G202131170>).

**How Standard Ebooks does it.** Their templates, stylesheet and build script are public (<https://github.com/standardebooks/tools>, <https://github.com/standardebooks/manual>). The templates are CC0 and can be reused; the tools are GPL and cannot be imported (§10). They start from Project Gutenberg transcriptions and deliberately modernise spelling (<https://standardebooks.org/contribute/producing-an-ebook-step-by-step>), which is the opposite of Rebind's aim, so their markup is the model and their editorial policy is not.

**The parts.**

- **Navigation.** A contents list in plain text, no more than three levels, each entry meaningful alone; landmarks including where the body starts; a page list. Keep the old NCX file and the legacy cover entry for older readers.
- **Page list.** Invisible page-break markers in the text, a page list in the navigation file, and metadata naming the print source. This lets a reader cite the printed page.
- **Footnotes.** There is no specification for pop-up notes, only reader behaviour. Apple Books needs `epub:type="noteref"` on the link and a footnote `aside`. Kindle needs links in both directions. Kobo uses heuristics (<https://github.com/kobolabs/epub-spec>). KOReader has its own in-page notes. The pattern that satisfies all of them: notes collected at the end of each chapter, each in an `aside` with a back-link, the reference a bare number. The same pattern serves screen readers (<https://kb.daisy.org/publishing/docs/html/notes.html>).
- **Stylesheet.** Set no font family, size, line height, colour or justification on the body. Indent paragraphs. Keep margins small. Kobo's e-ink readers do not support page-break CSS and flatten nested contents (<https://github.com/kobolabs/epub-spec>); Kindle ignores widow and orphan control (<https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf>), and Standard Ebooks flattens contents to two levels for it.
- **Fonts.** Embed none for body text. Supply a fallback only for Greek and Hebrew, chosen by language tag, from a font with no reserved name (<https://openfontlicense.org/ofl-faq/>).
- **Metadata.** A stable identifier derived from the source, title and subtitle separated, sort names, roles for author, translator and editor, two source statements (the scan and the printed edition), series information in both the EPUB 3 form and Calibre's. Calibre splits subjects on commas and ignores the source and rights fields (<https://github.com/kovidgoyal/calibre/blob/master/src/calibre/ebooks/metadata/opf3.py>).
- **Accessibility.** Claim only what is true. pandoc claims alternative text by default whether or not images have any (tested with pandoc 3.15 in report 04).
- **Language.** Tag Latin, Greek and Hebrew phrases so that hyphenation, fonts and text-to-speech behave.

**Why not pandoc.** Tested in report 04: pandoc 3.15 writes notes with no back-links, forces a font, line height and colours, and makes the accessibility claim above. It is a fine tool for other jobs. For this one, writing the container directly with a zip library and an XML library is about the same amount of code as fighting pandoc's defaults, and gives reproducible files.

**Three editorial choices** the tool cannot make for its owner: whether `dc:date` holds the ebook's date (as the specification says) or the book's (as Calibre displays it); whether ſ becomes s; whether æ and œ are kept. The plan recommends defaults.

---

## 6. Existing tools

Detail: [`research/05-existing-tools.md`](research/05-existing-tools.md).

**Nothing found is already good enough.** The closest tools and why each falls short:

**pdf-craft 2.7.1** (MIT, <https://github.com/oomol-lab/pdf-craft>). The brief asked for a plain verdict. It is not good enough for these books, for reasons I confirmed in its README and published source:

- Local OCR needs an NVIDIA card. Its README lists "Python + local OCR" for "Developers with their own NVIDIA GPU". On a Mac every page goes to a remote OCR service.
- Its OCR models are DeepSeek OCR, DeepSeek OCR 2, Unlimited OCR and MiniCPM-OCR. No conventional engine, no second reading. DeepSeek-OCR scores 33.3 on old scans (<https://github.com/allenai/olmocr>).
- Footnote refinement is a separate option that routes pages through a scoring service at `api.typesafe.ai` and then a language model (`pdf_craft/footnote.py`, `pdf_craft/jev.py` in the 2.7.1 package).
- It joins any word that ends a block with one of six characters from U+2010 to U+2015, which includes en and em dashes, to the next word, with no dictionary check (`LINK_FLAGS` in `pdf_craft/extractor/chapter/mergeable.py`).
- Printed page numbers are discarded; the request to keep them has been open since June 2025 (issue 206).
- Its EPUB writer's templates hard-code `<dc:language>zh</dc:language>` and `xml:lang="zh"` (`epub-generator` 0.1.7, `data/*.jinja`). I did not build a book to see whether a later step overrides this.

It is a capable general converter for modern PDFs. It was not designed for fidelity to old print.

**Marker 2.2.1** (<https://github.com/datalab-to/marker>). No EPUB output. Footnotes are labelled, not linked. Open issues record a 58-word fabrication on a page with show-through (1081), a document truncated after about 57 pages with a success exit (1069), and a short last line deleted by a blank-line filter (1071), which is the fault the brief reported. Its `--use_llm` option rewrites text. Weights under the Datalab licence.

**MinerU 4.5.8.** Its EPUB is one XHTML file with no cover, NCX or page list. Issues record silent replacement of correct text (5705) and deleted blocks (5565).

**olmOCR 0.4.27.** NVIDIA only, no release since March 2026, and an issue where it wrote text from *The Art of War* on a blank page (292).

**Docling 2.159.2** (MIT). No EPUB output. Good data model, supports Apple Vision, has hyphenation bugs (6276).

**The Internet Archive's hocr-to-epub** (AGPL-3.0). Improved in late 2026 but always removes hyphens and has no footnote handling. Its output for the *Summa* is unusable (measured, §1.6).

**Calibre.** Its manual says "PDF documents are one of the worst formats to convert from" (<https://manual.calibre-ebook.com/conversion.html>). It remains the right tool for converting a finished EPUB to Kindle and Kobo formats.

**Near-duplicates.** scan2epub (one star, no release) and Humanist (<https://github.com/tcarmody/ocr>), a Mac app with a two-engine "Proofread Against Scan" feature. Humanist reports Surya 2.5 at 3.7% character errors against Apple Vision's 36% on 45 pages. It is the nearest thing to Rebind and is an app for interactive proofreading, not a pipeline that produces a checked book file.

**What is left for Rebind.** A record of where every word came from, with a short ranked review queue. Old print. Footnotes linked across a whole book and checked. Hyphen decisions made from evidence and recorded. A contents list checked against the printed one, and a page list. A well-made book file. A fidelity-first tool that runs on a Mac under a clean licence.

---

## 7. Evaluation: test books, references, metrics

Detail: [`research/06-testset-eval.md`](research/06-testset-eval.md).

### 7.1 References are the hard part

- **Two of the books suggested in the brief have no usable reference.** No proofread text of Faber's translation of *True Devotion* was found; the one web text is unproofed and all-rights-reserved, and EWTN's is a different translation. No open text of the 1924 *Summa Contra Gentiles* translation exists. Both need sample pages keyed by hand.
- **The best references are English Wikisource page transcriptions**, because each is tied to a named scan and each page has a status: "proofread" means one reader, "validated" two (<https://en.wikisource.org/wiki/Help:Page_status>). Unproofread pages are raw OCR and must be filtered out.
- **CCEL's edition of the Nicene and Post-Nicene Fathers volume 3 is usable**: structured XML with 2,776 inline notes and 508 page markers (<https://ccel.org/ccel/s/schaff/npnf103.xml>), matching scan `aselectlibrary03unknuoft`. CCEL's terms limit use to personal, educational or non-profit purposes (<https://ccel.org/about/copyright.html>), so fetch it at test time and do not commit it.
- **Project Gutenberg's Douay-Rheims and the Clementine Vulgate text match no particular printing.** They can support a word-accuracy score after normalisation, and nothing stricter.
- **No 18th-century Challoner scan with a matching transcription exists.** ECCO-TCP has no Challoner among 2,473 texts (<https://www.textpartnership.net/pages/ecco-tcp.html>). Hume (1779), Voltaire (1733) and Epictetus (1759) on Wikisource cover the long s instead.
- **Catalogue data is unreliable.** One Archive item catalogued "1886-1890" is a 1956 reprint; three Google scans of Newman catalogued 1989 are from 1878, 1845 and 1846. Every pairing has to be confirmed from the scanned title page.
- **Wikisource transcribers write s for ſ.** Right for a reading edition, no use for testing a keep-ſ option.

### 7.2 Proposed test set

Tier A is transcribed page by page from this exact scan, B the same edition, C the same text in another printing, D no reference.

| Book | Archive identifier | Year | Exercises | Reference | Tier |
|---|---|---|---|---|---|
| *Ante-Nicene Christian Library* vol. 3 | `antenicenechrist03robe` | 1867 | dense footnotes, single column | Wikisource, 485 of 504 pages proofread or validated | A |
| Augustine, *On the Trinity* (NPNF1 vol. 3) | `aselectlibrary03unknuoft` | 1887 | two columns with footnotes | CCEL XML | B |
| Hume, *Dialogues* | `dialoguesreligio00humeuoft` | 1779 | long s | Wikisource | A |
| Voltaire, *Letters Concerning the English Nation* | `lettersconcerni01conggoog` | 1733 | poor Google scan, long s | Wikisource | A |
| Epictetus, tr. Carter | `allworksofepicte00epic` | 1759 | long s, Greek and Hebrew in notes | Wikisource | A |
| à Kempis, *Imitation of Christ* | `ofimitationofchr1901thom` | 1901 | plain devotional prose | Wikisource | A |
| Chesterton, *St. Francis of Assisi* | `francisofassisi00chesuoft` | 1923 | clean modern type, the easy baseline | Wikisource | A |
| Liguori, *The Glories of Mary* | `gloriesofmary00ligu` | 1852 | long plain prose | Gutenberg 72411 | B |
| Baring-Gould, *Lives of the Saints* vol. 1 | `livesofsaints01bari` | 1897 | plates, captions, footnotes | Gutenberg 46947 | B |
| Douay-Rheims Bible | `holybibletransla00balt` | 1914 | two-column Scripture, verse numbers | Gutenberg 1581 | C |
| Clementine Vulgate | `bibliasacravulga00helzuoft` | 1914 | Latin | Clementine text project copy | C |
| Montfort, *True Devotion*, tr. Faber | `treatiseontruede00grig` | 1904 | a target book | hand-keyed pages | D |
| Aquinas, *Summa Contra Gentiles* bk 1 | `summacontragenti01thomuoft` | 1924 | footnotes side by side | hand-keyed pages (four exist in the pilot) | D |

Every identifier above was opened by the research pass; the page counts are a snapshot of 31 December 2026.

### 7.3 Metrics

No existing scoring tool handles a whole book whose footnotes have moved. The recommendation is to build the aligner on `rapidfuzz` (MIT) and borrow dinglehopper's side-by-side report for human review (<https://github.com/qurator-spk/dinglehopper>).

- **Character and word error under three stated normalisations**, strict, reading (ſ as s, quotes and dashes folded) and words-only, reported per page with the median, the 95th percentile and the worst pages. OCR-D's specification explains why a book-level mean misleads (<https://ocr-d.de/en/spec/ocrd_eval>).
- **Omissions, unsupported insertions and moved blocks**, counted separately from substitutions. One global alignment punishes a moved footnote twice. Reporting ordinary word error beside an order-free version shows reading-order faults by the gap between them (<https://arxiv.org/abs/2301.05935>).
- **Wrong-but-real words.** Count output words that are real dictionary words and are not on the page, split into modernisations and fabrications, as Clifford et al. do. A garbled word is visible to a reader. A wrong real word is not.
- **Footnotes and headings scored on their own**: notes found, note text accuracy, attachment within a few words of the right place, links working both ways, contents entries landing on their headings.
- **Generated pass/fail tests** in the manner of olmOCR-Bench (<https://huggingface.co/datasets/allenai/olmOCR-bench>): this running head is absent, this sentence comes before that one across the column break, this line is a heading. They can be generated from validated Wikisource pages.
- **A hard gate**: a page with any fabricated insertion fails whatever its error rate, following ParseBench-2's idea of capping the score by the worst error (<https://arxiv.org/abs/2611.17400>).

---

## 8. Shape and language

This section is judgement, updated after the owner asked for an API first and a web page later.

- **Python.** Every engine worth using has Python bindings or a Python reference implementation: Tesseract, Kraken, PaddleOCR, Docling, the MLX model runners, the Anthropic and Mistral SDKs. The scoring libraries are Python. Nothing in the pipeline is limited by the speed of the glue; the time goes in OCR.
- **Library first, with a worker and an API around it.** The work is a sequence of stages with expensive, cacheable results (page images, readings, decisions). A library with a per-book working folder makes each stage re-runnable and inspectable.
- **The API stays thin.** FastAPI, a jobs table in SQLite and one worker process (reports 08 and 09). All state stays in the working folder, so the API and the worker can be replaced without touching it. Hosting it for other people would need accounts and stronger limits, and is a separate decision.
- **Hosted or local models.** Both, behind one interface. Hosted reading is currently the most accurate and cheap enough. Local reading is free, private and unproven on this material.

---

## 9. Cost and hardware

### 9.1 Cost of one 400-page book

**Superseded by the measured costs in §1.10 and section 11 of the plan.** The table below was calculated before any API was called and is kept because it covers models that were not tested. About 4,700 image tokens and 300 prompt tokens in, 800 tokens out per page, without thinking tokens.

| First reading | Standard | Batch |
|---|---|---|
| Local model, or the Archive's text alone | $0 | $0 |
| Claude Haiku 5.5 | $0.36 | $0.18 |
| Azure or Google OCR | $0.60 | |
| Mistral OCR 4.1 | $1.60 | $0.80 |
| Gemini 3.5 Flash-Lite, as measured by InkBench | $0.60 | |
| Claude Sonnet 5.6 | $7.20 | $3.60 |
| Gemini 3.8 Flash, as measured by InkBench | $8.84 | |
| Claude Opus 5.6 | $14.40 | $7.20 |
| Claude Fable 5.2 | $28.80 | $14.40 |

Added to that:

- The second, conventional reading is free: already on the Archive, or 13 to 70 minutes of laptop time (Tesseract at 2 seconds a page, Kraken at 10).
- Labelling structure from text alone, about 400,000 tokens in and 100,000 out: Haiku $0.09, Sonnet $1.80, Opus $3.60.
- Settling disagreements from small image crops, at about three per page: Haiku about $0.10, Sonnet about $1.80.

A book read by Haiku in batch, labelled and adjudicated by Sonnet, comes to roughly $4. Read by Sonnet in batch it is roughly $7. All-local it is free and slower.

Those two totals are superseded too: the plan now puts the recommended setup at about $2 to $3.

The API has no free tier and a $5 minimum purchase. Max, Ultra and Team plans include monthly API credits that can be claimed (<https://platform.claude.com/docs/en/about-claude/pricing>).

### 9.2 What this Mac can run

- Comfortably: Tesseract, Kraken, Apple Vision, Marker with Surya 2.5 (7.5 seconds a page, measured), and by size PaddleOCR-VL-1.8 (1.9 GB), LightOnOCR-3-1B (2.0 GB) and Granite Docling V2 (3.2 GB), none of which I downloaded because each is over the brief's 1 GB limit.
- Doubtful in 24 GB: Chandra 2 (10.6 GB), olmOCR-2 (16.6 GB, or 9.5 GB in a community 8-bit build).
- A 400-page book through a local vision model at Surya's measured speed takes about 50 minutes.

---

## 10. Licences and law

Detail: [`research/07-licences-law.md`](research/07-licences-law.md). This is research, not legal advice.

### 10.1 Software

- **Never import**: `ebooklib` (AGPL: <https://raw.githubusercontent.com/aerkalov/ebooklib/master/LICENSE.txt>; I confirmed the licence field on PyPI), PyMuPDF (AGPL or commercial: <https://artifex.com/licensing>), the Standard Ebooks tools (GPL-3.0, with CC0 templates: <https://raw.githubusercontent.com/standardebooks/tools/master/LICENSE.md>). Importing a GPL or AGPL library makes the combined program a derivative work (<https://www.gnu.org/licenses/gpl-faq.html#IfInterpreterIsGPL>), and the AGPL extends that to use over a network (<https://www.gnu.org/licenses/agpl-3.0.en.html>).
- **Calling a separate program is fine**: pandoc, Calibre, Poppler, EPUBCheck, Ace (<https://www.gnu.org/licenses/gpl-faq.html#MereAggregation>). The output of a GPL program is not covered by its licence (<https://www.gnu.org/licenses/gpl-faq.html#GPLOutput>).
- **Use instead**: pypdfium2 (Apache or BSD) to read PDFs; a zip library and lxml to write EPUBs; Tesseract and Kraken (Apache-2.0).

### 10.2 Model weights

- **Datalab (Surya, Chandra, Marker's models).** The licence (<https://raw.githubusercontent.com/datalab-to/marker/master/MODEL_LICENSE>, re-read on 31 December) bars use by anyone with more than $5 million in revenue or funding, bars any use by someone who "provides or otherwise makes available any product or service that competes with any product or service offered by" Datalab, with no exception for personal use in that clause, and in clause 8 requires the licensee to apply the licence "to the Output" as well as to the model. Clause 6 says the licensor "claims no rights in the Output". How clauses 6 and 8 fit together is unclear. A public Rebind would arguably compete with Datalab's hosted product. Keep these weights out of the product.
- **Apple Vision.** The macOS licence forbids "service bureau" use (<https://www.apple.com/legal/sla/docs/macOSTahoe.pdf>). Fine on your own Mac; not as the engine of a hosted service.
- **dots.ocr** has a clause against "unauthorized digitization of publications". Nanonets-OCR2 states no licence. MinerU has its own licence (<https://raw.githubusercontent.com/opendatalab/MinerU/master/LICENSE.md>). Avoid all three.
- PaddleOCR-VL, LightOnOCR-3, Granite Docling, olmOCR-2, Tesseract and Kraken's PP-OCRv6 model are Apache-2.0. CATMuS-Print is CC BY 4.0, which asks for attribution.

### 10.3 APIs

Anthropic, OpenAI, Google and Mistral all leave ownership of outputs with the customer and make the customer responsible for having the right to submit the input (<https://www.anthropic.com/legal/commercial-terms>, <https://openai.com/policies/services-agreement/>, <https://aistudio.google.com/docs/terms>, <https://legal.mistral.ai/terms/commercial-terms-of-service>). Anthropic's terms say it "may not train models on Customer Content from Services". Google's unpaid tier does use submitted content. Mistral's terms allow training unless the customer has opted out, which is the default noted in §2.2.

### 10.4 The books

- **United States**: published before 1931 is public domain today, and before 1932 from 1 January 2027 (<https://guides.library.cornell.edu/copyright/publicdomain>, <https://web.law.duke.edu/cspd/publicdomainday/2027/>).
- **United Kingdom**: life plus 70 years, for every contributor, the translator included (<https://www.legislation.gov.uk/ukpga/1988/48/section/12>). A 1924 translation is public domain in the UK only if its translator died before 1957. The source sites judge US status only (<https://www.gutenberg.org/help/copyright.html>).
- **Scans and plain OCR carry no new copyright** in the US (<https://www.law.cornell.edu/supremecourt/text/499/340>) or, after a 2023 Court of Appeal decision, in the UK (<https://creativecommons.org/2024/01/18/uk-court-clears-path-for-open-culture-to-flourish/>). The UK also has a 25-year right in a published edition's typography, so work from the old printing, not a modern reprint.
- **Copy protection must never be removed** (17 U.S.C. §1201; UK CDPA sections 296ZA and 296ZB). Refuse encrypted input.

### 10.5 The source sites

- **Internet Archive.** Automated clients must send a descriptive User-Agent naming the tool and version, and AI agents are asked to name their model; add delays; honour 429 responses (<https://archive.org/developers/bots.html>, re-read on 31 December). The pilot sent a generic tool name. What Rebind sends is its owner's decision.
- **Project Gutenberg.** The website is for human readers and automated access goes through mirrors (<https://www.gutenberg.org/policy/robot_access.html>). The texts are free to reuse once every Project Gutenberg reference is removed (<https://www.gutenberg.org/policy/license.html>).
- **CCEL.** Personal, educational or non-profit use; permission needed to republish.
- **Wikisource.** Contributions are CC BY-SA.

### 10.6 If Rebind becomes a public service

Outside this plan's scope, and worth knowing now: terms that put the rights question on the uploader, quick deletion of uploads, a notice-and-takedown process, and data-protection duties in the UK. Report 07 lists them.

---

## 11. What was checked twice, and what could not be verified

**Re-checked by me against the primary source on 31 December 2026:**

- Claude's vision limits and prices.
- Mistral's OCR price.
- The Internet Archive's rules for automated clients.
- The Datalab model licence, clauses 6 and 8 and the revenue and competition limits.
- pdf-craft's README (NVIDIA for local OCR, supported models, MIT) and source (hyphen rule, footnote service, language tag in the EPUB templates).
- The AGPL licence of ebooklib and MIT licence of pdf-craft, from PyPI.
- The Marker footnote reordering, which I reproduced (§1.2).

**Not done or not verifiable:**

- No paid API was called. Claude, Mistral, Gemini, Azure and Google have not been run on these books through their APIs.
- No model over 1 GB was downloaded, so PaddleOCR-VL-1.8, LightOnOCR-3 and Granite Docling V2 are untested here.
- pdf-craft was not run on a book. The verdict rests on its documentation and source.
- The dropped last line was not reproduced.
- No reference text was collated against its scan beyond spot passages, so the tiers in §7.2 are provisional.
- Several datasets and pages refused automated access; report 06 lists them under "Not done".
- Quotations in the appendices came through a fetch tool that summarises pages. Check wording against the source before quoting it elsewhere.
- UK and EU rights were examined only in outline.
- The shared-error rate of a vision model and a conventional engine on old books is unknown. It is the most important number this research could not find, and the first thing the plan measures.
