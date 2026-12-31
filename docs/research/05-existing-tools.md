# 05 — Existing tools and workflows: scanned public-domain books → reflowable EPUB 3

Research slice written 31 December 2026. All pages were accessed on 2026-12-31; the date given on each line is the date of the source itself (release date, issue date, "last edited" stamp), where the source shows one.

## How to read the source markers

- **OPENED** = I opened the page or file and read it. **SNIPPET** = I saw only a search-result snippet; treat as a lead, not a fact.
- `raw:` is short for `https://raw.githubusercontent.com/` (the file as stored in the repository, read directly).
- "source read, not run" = I read the code but ran nothing. No tool in this report was installed or run, and no model was downloaded. Every statement about output quality is therefore from documentation, source code, benchmarks published by the projects, or issue reports — never from my own test.
- Star and issue counts are as shown on 2026-12-31.

## Short answer

**Nothing is already good enough for this job.** The closest thing with real traction is pdf-craft, and it falls short on the points that matter here: it cannot run its OCR locally on a Mac, its footnote linking is off by default and its best footnote tier calls a proprietary hosted service, its hyphen joining is unconditional, and none of its testing or tuning is aimed at old English print. The big parsers (Marker, MinerU, Docling, olmOCR) are page-to-Markdown tools built to feed language models: they label footnotes and running heads but do not link notes, and each has open or recent issues describing text silently invented, dropped or replaced. Every published score on old scans is poor (about 30–50% on the one benchmark that has an "old scans" category). The only routes that reliably produce a faithful text are the human ones (Distributed Proofreaders, Wikisource, Standard Ebooks), and they take weeks to years per book.

What is left for a new tool is not OCR and not EPUB packaging. It is the part between: **proving that the words are the source's words** (cross-checking readings, keeping a link from every word back to the scan, refusing to rewrite), **book structure that holds across pages** (linked footnotes with continuation, printed contents page checked against real headings, page markers), and **running locally on Apple Silicon**.

---

## 1. pdf-craft (oomol-lab/pdf-craft)

**What it is.** A Python library that turns scanned PDFs into Markdown or EPUB. It is the only widely used open tool that names scanned books and EPUB as its target.

- "PDF Craft is a Python library for scanned books, research papers, and technical documents. It converts scanned PDFs into editable Markdown or reader-friendly EPUB… It recognizes body text, chapters, tables of contents, footnotes, tables, formulas, and images" — raw:oomol-lab/pdf-craft/main/README.md · OPENED · repo last pushed 2026-12-30.
- 6,977 stars; 9 open issues and pull requests; created 2025-02-12 — https://api.github.com/repos/oomol-lab/pdf-craft · OPENED · 2026-12-31.
- Latest release **v2.7.1, 2026-12-12**; v2.7.0 on 2026-12-01; 78 releases on PyPI since 0.0.1 on 2025-02-19; classifier "Development Status :: 4 - Beta"; Python >=3.11,<3.14 — https://pypi.org/pypi/pdf-craft/json and raw:oomol-lab/pdf-craft/main/pyproject.toml · OPENED · 2026-12-12.
- "Results depend on scan quality, page layout, and the OCR model. Check a representative document before processing a larger collection." — README, same URL · OPENED.

**Inputs and outputs.** PDF in; Markdown or **EPUB 3** out, plus its own intermediate archive (`.pcex`). EPUB is written by a separate small library, `epub-generator` (pinned `==0.1.7`) — pyproject, same URL · OPENED.

**OCR and layout models.** "PDF Craft supports **DeepSeek OCR, DeepSeek OCR 2, Unlimited OCR, and MiniCPM-OCR**. DeepSeek OCR, DeepSeek OCR 2, and Unlimited OCR offer local and remote configurations; MiniCPM-OCR uses a remote service." — README · OPENED. These are whole-page vision-language models; there is no classical OCR engine and no second reading to compare against.

**Hardware.** Local OCR is NVIDIA-only.
- README lists three ways to run it: the hosted pdfcraft.ai service (paid credits), Python with a remote OCR API (needs an API key), and "**Python + local OCR** | Developers with their own NVIDIA GPU | Python, Poppler, CUDA, sufficient VRAM, and model files" — README · OPENED.
- "The new version requires a CUDA environment to run" — raw:oomol-lab/pdf-craft/main/docs/changelog/v1.0.0.md · OPENED · v1.0.0 (December 2025).
- Apple Silicon request, opened 2025-09-13 and still open; maintainer says GPU support is CUDA only and on 2026-01-02 pointed to an outside MLX port — https://github.com/oomol-lab/pdf-craft/issues/246 · OPENED.
- **Consequence:** on a Mac, pdf-craft only works by sending page images to a remote OCR service.

**Licence.** "PDF Craft uses the MIT license. Third-party dependencies and selected OCR models retain their own licenses." — README · OPENED. History: v1.0.0 was "a complete rewrite based on DeepSeek OCR, eliminating the dependency on LLM for text correction" and moved the whole project to MIT, dropping an AGPL-3.0 dependency — docs/changelog/v1.0.0.md · OPENED. A leftover AGPL dependency (PyMuPDF) was reported and removed in v1.0.3 — https://github.com/oomol-lab/pdf-craft/issues/277 · OPENED · 2025-12-10/11. Model weight licences: not checked by me.

**Use of a language model.** None is needed for the basic conversion (the OCR model itself is of course a model). Optional, opt-in uses — raw:oomol-lab/pdf-craft/main/docs/en/API_REFERENCE.md · OPENED:
- `toc_llm`: works out the heading levels of the contents; "A TOC LLM failure falls back to statistical analysis… EPUB output alone never enables LLM requests: supply `toc_llm` explicitly".
- `metadata_llm`: book metadata; "accepts only values it can verify against OCR evidence".
- Footnote refinement (below) and translation.
- So the LLM classifies and structures; I found no step where an LLM rewrites body text in v1.0 and later. Before v1.0 (v0.2.8) there was LLM text correction; it was removed — docs/changelog/v1.0.0.md · OPENED.

**Footnotes.** Present, linked, but off by default, and the careful tier depends on a hosted proprietary service.
- `ExtractionOptions.footnotes` defaults to `None` = footnotes disabled. `FootnoteOptions()` turns on the "traditional algorithm". `FootnoteRefinement(jev=JEV(...), llm=LLM(...))` sends uncertain pages (risk threshold 0.70) through a scoring service, JEV, hosted at api.typesafe.ai, and then to an LLM — docs/en/API_REFERENCE.md · OPENED.
- The traditional algorithm splits the footnote area by leading marks. A code comment (in Chinese) says that text before the first mark "may be a cross-page footnote continuation from the previous page, or content that must be ignored", and that the code cannot tell which — raw:oomol-lab/pdf-craft/main/pdf_craft/extractor/chapter/reference.py · OPENED · source read, not run.
- A refactor note dated 2026-10-19 describes separate records for definitions, occurrences and marks, a `continues_from_previous` flag for notes that run on to the next page, and an LLM repair step limited to classifying and linking (it may not rename note identifiers or drop members shared across pages). It was tested on one 26-page PDF with 22 references and 22 definitions — raw:oomol-lab/pdf-craft/main/docs/verification/footnote-788.md · OPENED · 2026-10-19.
- The EPUB writer emits `epub:type="noteref"` links and `<aside epub:type="footnote">` — raw:oomol-lab/pdf-craft/main/pdf_craft/renderer/epub/render.py and the epub-generator 0.1.7 source archive from https://pypi.org/project/epub-generator/ · OPENED · source read, not run.
- Complaint: "部分脚注缺失以及错位" (some footnotes missing or misplaced), opened 2025-07-01, closed 2026-09-16 with no stated fix — https://github.com/oomol-lab/pdf-craft/issues/218 · OPENED.
- **Blunt view:** the design is the most serious attempt at footnotes in any open tool, but the evidence that it works is one 26-page test document. How it behaves on a 500-page Victorian book with symbol marks (*, †, ‡) restarting on every page: cannot tell without running it.

**Table of contents.** Uses the printed contents page when told the book has one (`toc_assumed=True`), with an LLM or a statistical fallback to assign levels; otherwise builds from detected headings. Printed contents pages are removed from the body — raw:oomol-lab/pdf-craft/main/pdf_craft/extractor/toc/analysing.py · OPENED · source read, not run.

**Running heads and page numbers.** Dropped from EPUB: page furniture is kept in the intermediate archive, but "convert_pdf_to_markdown() and convert_pdf_to_epub() … deliberately override this option to False" — raw:oomol-lab/pdf-craft/main/docs/en/PDF_TRANSLATION.md · OPENED. Original page numbers are not carried into the EPUB: request open since 2025-06-14 — https://github.com/oomol-lab/pdf-craft/issues/206 · OPENED.

**Paragraphs across pages, and hyphenation.** Rule-based, with one real defect.
- Paragraph joining uses a punctuation rule taken from MinerU — raw:oomol-lab/pdf-craft/main/pdf_craft/extractor/chapter/mergeable.py · OPENED · source read, not run.
- Hyphen joining: when a fragment ends in any of U+2010 to U+2015 between Latin letters, the mark is **always deleted** and the halves joined. That range includes the en dash, em dash and horizontal bar, so a line that ends in a real dash can be fused into one word. The plain ASCII hyphen-minus (U+002D) is not in the list. There is no dictionary check, so "well-|known" style compounds lose their hyphen whenever the OCR emits U+2010 — raw:oomol-lab/pdf-craft/main/pdf_craft/extractor/chapter/jointer.py · OPENED · source read, not run (I printed the code points to confirm).
- Related reports: hyphenated-word bug, opened 2025-12-16, closed 2026-09-16 as "cannot reproduce" — https://github.com/oomol-lab/pdf-craft/issues/296 · OPENED. Paragraph ending in a closing quote merged into the next, closed 2026-12-12 — https://github.com/oomol-lab/pdf-craft/issues/676 · OPENED.
- A punctuation pass converts ASCII `, ; ? ! :` to full-width forms in Chinese text. This is a silent change to characters; it should not fire on English, but it shows the project's stance on normalising text — raw:oomol-lab/pdf-craft/main/pdf_craft/extractor/chapter/punctuation.py · OPENED · source read, not run.

**Tables, formulas, images.** Tables as HTML, formulas as MathML, images cropped from the page — docs/en/API_REFERENCE.md · OPENED. Quality on old ruled tables: cannot tell without running it.

**Multi-column.** Left to the OCR model. An old report of two-column text coming out in the wrong order (April 2025, closed) — https://github.com/oomol-lab/pdf-craft/issues/125 · OPENED.

**EPUB quality.**
- `epub-generator` 0.1.7 (MIT, released 2026-02-06): "A simple Python EPUB 3.0 generator with a single API call" — https://pypi.org/pypi/epub-generator/json · OPENED.
- Its templates hard-code Chinese as the book language: `<dc:language>zh</dc:language>` in the package file and `xml:lang="zh" lang="zh"` on every content page. The only language switch (`lan`, `zh` or `en`) changes fixed labels such as "Contents", not the declared language. I found no override in the pdf-craft renderer files I read. If this reaches the finished file, an English book is declared Chinese, which breaks hyphenation, text-to-speech and font choice in reading apps — epub-generator 0.1.7 source archive (`data/content.opf.jinja`, `data/part.xhtml.jinja`) from https://pypi.org/project/epub-generator/ · OPENED · source read, not run. **Not verified on a real output file.**
- An issue "Add EPUB input preflight and output validation" was closed 2026-10-24 — https://github.com/oomol-lab/pdf-craft/issues/533 · OPENED. Whether output passes epubcheck: not verified.

**Maintenance.** Very active (releases every week or two). 127 issues in total, mostly installation and runtime problems reported in Chinese — https://api.github.com/search/issues (repo-scoped query) · OPENED · 2026-12-31. Old-English-print issues: not found.

---

## 2. Marker 2.x (datalab-to/marker)

**What it is.** A document-to-Markdown/JSON/HTML converter. It does not write EPUB.

- 41,381 stars; 120 open issues; last push 2026-12-28 — https://api.github.com/repos/datalab-to/marker · OPENED · 2026-12-31.
- Versions: **2.0.0 on 2026-07-20** ("rewrite focused on speed, full CPU support, and accuracy… built on Surya OCR 2, a 20M-param fast layout model, and a rebuilt (3× faster) pdftext"); **2.1.0 on 2026-10-29** (moves to Surya 2.5); **2.2.0 on 2026-11-12** ("4 Conversion Modes, In-Process Indra ONNX Engine, Interactive Web Viewer"); **2.2.1** on PyPI 2026-11-27 — raw:datalab-to/marker/master/CHANGELOG.md and https://pypi.org/pypi/marker-pdf/json · OPENED.

**Inputs and outputs.** PDF, images, office files, HTML and EPUB in. Markdown, JSON, HTML and "chunks" out. **No EPUB output** — raw:datalab-to/marker/master/README.md · OPENED. EPUB and MOBI output existed long ago and was removed — https://github.com/datalab-to/marker/issues/126 · OPENED · 2024-05.

**Models and modes** — README · OPENED:
- `no_ocr`: uses the PDF's own text layer plus layout detection; CPU.
- `fast` (the default on CPU and on Apple Silicon): a small in-process engine, Indra, for layout, reading order and line OCR; about 29 MB of weights.
- `balanced` (the default on a GPU): text layer plus Indra on clean pages; sends equations, tables, non-Latin and scanned or garbled pages to the Surya 2.5 vision-language model.
- `vllm`: Surya 2.5 reads every page whole.
- The vision-language model runs behind an auto-started server: vLLM (NVIDIA, Docker) or **llama.cpp on CPU or Apple Silicon** ("Works on GPU, CPU, or MPS").

**Licence.** Two licences, and the second one matters.
- "Our code is licensed under **Apache 2.0** — free to use, including commercially. Our model weights use a modified AI Pubs Open Rail-M license (free for research, personal use, and startups under $5M funding/revenue)." — README · OPENED.
- The weights licence is titled "AI PUBS OPEN RAIL-M LICENSE (MODIFIED)". It bars use by anyone with more than USD 5,000,000 revenue or funding (personal and research use excepted), and by anyone offering a competing product. Clause 8, "Share-a-Like": "You agree to apply this License (to the exclusion of all others) to any and all copies of the Model, Derivatives of the Model… **and to the Output and any derivatives, changes or improvements to or of the Output**." — raw:datalab-to/marker/master/MODEL_LICENSE · OPENED. Read literally, text produced by the model would carry this licence. That is awkward for a tool whose output is meant to be freely shared public-domain books. This needs a proper reading before Surya weights are relied on.
- Indra is published separately as `indra-ocr` 1.3.1 (2026-12-15), licence field "Apache-2.0" — https://pypi.org/pypi/indra-ocr/json · OPENED. Whether its weights are also Apache-2.0: not verified.

**Structured output worth reusing.** The JSON output is a tree of pages and blocks, each with a block type, HTML, a four-corner polygon and bounding box, and its place in the heading hierarchy. Block types include Footnote, PageHeader, PageFooter, SectionHeader, TableOfContents, Table, Caption, Reference and Bibliography — README and raw:datalab-to/marker/master/marker/schema/__init__.py · OPENED. Limitation: boxes are per block. Line and character boxes exist "digital PDFs only – pages that go through the VLM return block-level HTML without character boxes" — README · OPENED. So on scanned pages read by the vision model there is no word-level position to check against the image.

**Footnotes.** Detected and labelled; **not linked**. The footnote processor only moves footnote blocks to the bottom of their page and marks a leading number as superscript. No link from the marker in the text to the note, and nothing for notes that continue on the next page — raw:datalab-to/marker/master/marker/processors/footnote.py · OPENED · source read, not run. Recent bug: superscript wrapping splits HTML entities in footnotes — https://github.com/datalab-to/marker/issues/1190 · OPENED · 2026-12-14, open.

**Table of contents.** Built only from detected section headings. A printed contents page is just a table-like block of type TableOfContents. With `--use_llm`, a language model can correct heading levels — README and processors source · OPENED.

**Running heads.** Removed by default (`--keep_headers_footers` keeps them). Published score for this on olmOCR-bench: 90.9–95.9 depending on mode — README · OPENED.

**Paragraphs across pages and hyphens.** A text processor marks a block as continuing when line geometry and a line-end hyphen pattern say so (the pattern matches `-`, `—` and `¬`). It skips blocks that have no line structure. Blocks read by the vision model have none, so on scanned pages in `vllm` mode this joining probably does not apply — raw:datalab-to/marker/master/marker/processors/text.py · OPENED · source read, not run; the last sentence is my inference, not verified.

**Use of a language model.** Optional, with `--use_llm` (default model `gemini-3.5-flash`; also Claude, OpenAI-compatible, Ollama and others). The processors cover tables, merging tables across pages, forms, complex regions, image descriptions, equations, handwriting, heading levels and, if a prompt is given, whole-page correction that may reorder blocks and "Make edits to block content by changing the HTML" — README and raw:datalab-to/marker/master/marker/processors/llm/ · OPENED. **This is rewriting**, not just labelling. It is off unless asked for.

**Quality on old scans.**
- olmOCR-bench "Old scans" category: `vllm` **44.3**, `balanced` 43.2, `fast` 43.2, `no_ocr` 14.3 (out of 100) — README · OPENED.
- On the project's own benchmark (OmniParseBench), the old-scans subset: `balanced` 70.5, `fast` 53.4, Docling 31.3 — README · OPENED. This benchmark is the vendor's own.

**Fidelity failures reported.**
- "deterministic 58-word fabrication on a bleed-through page" (a repetition loop that wove show-through text from the other side of the leaf into the output) and "title + final paragraph silently dropped on a clean page", plus six more pages; v2.0.0, `balanced` mode with forced OCR on a Mac; no maintainer reply — https://github.com/datalab-to/marker/issues/1081 · OPENED · 2026-08-16, open.
- The Markdown writer silently discards the rest of a 219-page document after about 57 pages when the model emits malformed HTML, and exits with success — https://github.com/datalab-to/marker/issues/1069 · OPENED · 2026-07-27, open.
- A blank-line filter silently deletes a paragraph's short last line — https://github.com/datalab-to/marker/issues/1071 · OPENED.
- Images silently lost on about 14% of pages — https://github.com/datalab-to/marker/issues/1091 · OPENED. Embedded images lost in `fast` and `balanced` modes — https://github.com/datalab-to/marker/issues/1181 · OPENED · 2026-12-11.
- **Blunt view:** Marker is the best-engineered free layout and reading engine that runs on a Mac, and its block labels are useful. As a source of trusted words from old scans it is not safe on its own: it can invent and drop text with no warning, and under half of the old-scan tests pass.

---

## 3. MinerU (opendatalab/MinerU)

**What it is.** A document parser from the OpenDataLab organisation aimed at preparing documents for language models. As of version 4 it also renders to several formats, including a minimal EPUB.

- 90,257 stars; 13 open issues; last push 2026-12-31 — https://github.com/opendatalab/MinerU · OPENED · 2026-12-31.
- Latest **4.5.8, 2026-12-30** (4.5.5 to 4.5.7 between 26 and 29 December); 127 releases since 2.0.0 on 2025-06-13 — https://pypi.org/pypi/mineru/json · OPENED.

**Licence.** No longer AGPL.
- "MinerU is licensed under Apache License 2.0 and is subject to the additional terms below": a separate commercial licence is needed above 100 million monthly active users or USD 20 million monthly revenue, and online services built on it must say prominently that MinerU is used — raw:opendatalab/MinerU/master/LICENSE.md · OPENED · © 2026. PyPI names it `LicenseRef-MinerU-Open-Source-License`.
- 3.0.0 (2026-03-29): "Completely removed the use of two AGPLv3 models" and one CC-BY-NC-SA model. 3.1.0 (2026-04-18): licence changed to the MinerU Open Source License — https://opendatalab.github.io/MinerU/reference/changelog/ · OPENED.

**Models and tiers** — raw:opendatalab/MinerU/master/docs/en/usage/tiers.md and https://github.com/opendatalab/MinerU/discussions/5709 · OPENED · 2026-11-02:
- `flash`: rules and the PDF's own text; OCR only when needed; "no guarantee of layout or content accuracy".
- `basic`: small classical models (PP-OCRv6 for text, others for formulas and tables); runs on CPU; no vision-language model.
- `standard` (recommended): small-model layout, then a vision-language model (MinerU 2.5-Pro, 1.2 billion parameters) reads each text, formula and table region.
- `advanced`: the vision-language model also does layout; "significantly increases inference cost".
- **Apple Silicon:** supported. "macOS defaults to llama.cpp"; small models use Torch on Apple's GPU; "at least 16 GB of unified memory" recommended; an MLX engine also exists (added in 2.6.3, 2025-10-31) — tiers page and changelog · OPENED.
- 4.5 "automatically rectifies skew and perspective distortion in scans and photos" — raw:opendatalab/MinerU/master/README.md · OPENED.

**EPUB output (new, and minimal).** MinerU can now render its intermediate format to EPUB — raw:opendatalab/MinerU/master/docs/en/reference/output_files.md and raw:opendatalab/MinerU/master/docs/next/middle-json/rendering.md (in Chinese) · OPENED:
- One package file, one navigation document, static CSS, images, and **a single `content.xhtml`**. The spec says it does not split by page or by heading, and writes no EPUB 2 table of contents, no cover and no page list ("不按 PageInfo 或标题拆章，也不生成 EPUB 2 NCX、封面或 page-list").
- Metadata is only title, identifier, language, modified date and creator. Title is the first document title found, else "MinerU Document"; language defaults to `und` (undetermined).
- Navigation **prefers the printed contents block** when at least one of its entries points to a real heading; otherwise it is built from heading levels.
- Running heads, footers, page numbers and marginal text are hidden; page footnotes are kept; text, lists and tables that continue across a page are merged.
- "脚注链接增加 EPUB noteref 语义": footnote links are given the EPUB note-reference marking *where a link already exists*. Whether MinerU actually links a marker in scanned body text to its note: **not found; not verified.**
- The EPUB renderer is reachable only from the Python rendering API, not from the command line or the web API's output formats.
- **Blunt view:** this is an export checkbox, not a book. A 600-page book as one XHTML file is slow or unusable in many reading apps, and there are no chapters, cover or page markers.

**Intermediate format worth knowing.** "Middle JSON" 2.1: pages of blocks with normalised bounding boxes; block types include text, reference text, document title (level 1), paragraph title (levels 2–6), list, index (a printed contents), table, image, chart, code, equation, and page furniture types header, footer, page number, aside text and **page footnote**; a `continues_prev` flag on blocks that carry on from the previous page; inline spans carry bold, italic, superscript and so on but **no position** (no line or word boxes) — raw:opendatalab/MinerU/master/docs/next/middle-json/ · OPENED.

**Fidelity failures reported.**
- "Born-digital PDFs: correct text-layer content is silently replaced by model output, with no provenance or disagreement marker": for example "(n = 210)" became "(n = 2 7 0)"; 13 misread places in 144 pages. A partial fix was planned; the request for provenance was not taken up — https://github.com/opendatalab/MinerU/issues/5705 · OPENED · 2026-11-02 (v4.1.2).
- The `advanced` tier silently deleted text blocks (regression in 4.0.0–4.0.5, fixed in 4.0.6) — https://github.com/opendatalab/MinerU/issues/5565 · OPENED · 2026-09-21.
- `advanced` labelled first-page footnotes as ordinary text — https://github.com/opendatalab/MinerU/issues/5844 · OPENED · 2026-12-04, closed.
- A line-end hyphen mapped to a bad code point gave "mo mentum" — https://github.com/opendatalab/MinerU/issues/5636 · OPENED · 2026-10-12.
- Old scans: MinerU 2.5.4 scored 33.7 on olmOCR-bench "Old scans" (overall 75.2) — raw:allenai/olmocr/main/README.md · OPENED. A current-version figure for old scans: not found.
- Issues about old or historical books: none found (one search, 0 hits; the query may have been too narrow).

---

## 4. olmOCR (allenai/olmocr)

**What it is.** A page-by-page PDF-to-text toolkit built on a 7-billion-parameter vision-language model.

- "A toolkit for converting PDFs and other image-based document formats into clean, readable, plain text format" — raw:allenai/olmocr/main/README.md · OPENED.
- 19,884 stars; 108 open issues; Apache-2.0; **last push 2026-03-25**; latest PyPI release **0.4.27, 2026-03-12** — https://api.github.com/repos/allenai/olmocr and https://pypi.org/pypi/olmocr/json · OPENED. **No release in nine months: development looks stalled.**
- Model: `allenai/olmOCR-2-7B-1025-FP8` (introduced with v0.4.0, 2025-10-21), — README · OPENED. The README's training section lists fine-tuning code for Qwen2.5-VL — same URL · OPENED.

**Outputs.** Markdown and a JSON-lines format. No EPUB, no bounding boxes, no block types, no book-level features. "Automatically removes headers and footers"; reading order including multi-column — README · OPENED. Because output is plain Markdown per page, a later stage cannot tell a footnote from body text except by guessing.

**Hardware.** "Based on a 7B parameter VLM, so it requires a GPU": a recent NVIDIA card with at least 12 GB memory, or a remote server — README · OPENED. macOS: request open since 2025-02-26 — https://github.com/allenai/olmocr/issues/33 · OPENED; "does not support Apple's M-series chips" — https://github.com/allenai/olmocr/issues/125 · OPENED.

**Use of a language model.** The OCR *is* a general vision-language model asked to transcribe. No separate rewriting step, but the model is free to produce fluent text that is not on the page.
- "Blank Page causes hallucinated text from 'Art of War'" — https://github.com/allenai/olmocr/issues/292 · OPENED · 2025-08, closed.

**The benchmark, and what it shows.** olmOCR-bench is the only public test with an "Old scans" category. That column, from the project's own table — README · OPENED:

| System | Old scans (of 100) |
|---|---|
| Chandra OCR 0.1.0 | 50.4 |
| Infinity-Parser 7B | 47.9 |
| olmOCR v0.4.0 | 47.7 |
| Marker 2.x `vllm` (from Marker's README) | 44.3 |
| Nanonets-OCR2-3B | 40.9 |
| PaddleOCR-VL | 37.8 |
| MinerU 2.5.4 | 33.7 |
| Marker 1.10.1 | 33.5 |
| DeepSeek-OCR | 33.3 |
| Mistral OCR | 29.3 |

Every system fails about half or more of the old-scan tests. DeepSeek-OCR, the model pdf-craft is built on, is near the bottom.

**A warning about the benchmark itself.** "olmOCR-bench: 38 verified tests that a faithful transcription cannot pass (expected text differs from the page)" — https://github.com/allenai/olmocr/issues/485 · OPENED · 2026-11-10, open. In other words the benchmark in places rewards a tidied reading over the exact one. Scores from it are a rough guide, not a fidelity measure.

---

## 5. Docling (docling-project/docling)

**What it is.** A document conversion library, "hosted as a project in the LF AI & Data Foundation" (README; it began at IBM Research — my prior knowledge, not re-checked). Strong data model, many input formats, no EPUB output.

- 72,633 stars; 1,635 open issues; MIT; last push 2026-12-31; latest **2.159.2, 2026-12-23** — https://api.github.com/repos/docling-project/docling and https://pypi.org/pypi/docling/json · OPENED.
- "The Docling codebase is under MIT license. For individual model usage, please refer to the model licenses" — raw:docling-project/docling/main/README.md · OPENED.

**Outputs.** HTML, Markdown, JSON (lossless), plain text, LaTeX and others. **No EPUB export**; EPUB is an input format — raw:docling-project/docling/main/docs/usage/supported_formats.md · OPENED.

**OCR engines, and the Mac.** EasyOCR, Tesseract, RapidOCR (default), an NVIDIA-only engine, and **OcrMac, which uses Apple's built-in Vision text recognition**; also a small vision-language pipeline (GraniteDocling, 258 million parameters). "Works on macOS, Linux and Windows… x86_64 and arm64" — raw:docling-project/docling/main/docs/getting_started/installation.md and docs/concepts/OCR.md · OPENED. Docling is the easiest way to get classical, position-bearing OCR on a Mac.

**Data model worth reusing.** The document object separates **body** from **furniture** (running heads and footers), keeps bounding boxes and page provenance for items, and labels items as footnote, page header, page footer, section header, title, document index, caption, list item, table, picture, formula and more — raw:docling-project/docling/main/docs/concepts/docling_document.md and raw:docling-project/docling-core/main/docling_core/types/doc/labels.py · OPENED.

**Footnotes.** Labelled. Linking a note to its marker in the text for PDF input: not found.

**Table of contents.** From detected headings. Printed contents pages are labelled "document index" but not used to build navigation: nothing found that does so.

**Use of a language model.** Optional picture description and the optional vision pipeline. No text-rewriting step in the standard pipeline.

**Quality problems reported** (titles read from the issue list — https://api.github.com/search/issues, repo-scoped · OPENED):
- "compounds that break at their own hyphen lose it ('well-developed' becomes 'welldeveloped')" — https://github.com/docling-project/docling/issues/6276 · 2026-12-25, open.
- A soft hyphen leaves a space inside the word — issue #6201. A paragraph split by a page break is not joined after an accented letter — issue #6125. A page that fails joins text across it — issue #6310. A text page labelled as a picture and its text left out — issue #5891. Reading-order problems — issues #6100, #5745, #5690.
- On Marker's benchmark Docling scores 31.3 on the old-scans subset — raw:datalab-to/marker/master/README.md · OPENED (a competitor's measurement).
- **Blunt view:** good plumbing, weak reading of old pages with its default engines. Useful as a framework and for Apple Vision access, not as the reader of record.

---

## 6. Smaller tools, EPUB wrappers and 2026 book-to-EPUB projects

None of these has both traction and the right design. Two groups: popular tools that let a language model rewrite the text, and unpopular tools that share this project's goal.

### 6a. Popular, but the model rewrites or free-transcribes

**llm_aided_ocr** (Dicklesworthstone/llm_aided_ocr)
- About 3.0k stars, 213 forks, 75 commits; MIT with an added rider about OpenAI/Anthropic — https://github.com/Dicklesworthstone/llm_aided_ocr · OPENED · 2026-12-31 (latest commit date not shown).
- Pipeline: Tesseract (after Otsu binarisation and dilation) → text cut into chunks → **a language model corrects OCR errors and reformats to Markdown**. Page numbers and repeating running heads are stripped by rule. Output is Markdown or plain text; **no EPUB** — README, same URL · OPENED.
- It does have an after-the-fact check, `verify_content_conservation()`: recall of numbers, footnote retention, joins at chunk seams, word-count conservation, plus n-gram and embedding similarity — README · OPENED. This measures drift in bulk; it does not stop a single reworded sentence.
- Verdict: rewriting by design. The worst error named in the brief is this tool's main mechanism.

**zerox** (getomni-ai/zerox)
- 12.3k stars; MIT; 450 commits — https://github.com/getomni-ai/zerox · OPENED · 2026-12-31. Latest Python package `py-zerox` 0.0.7, 2024-10-21 — https://pypi.org/pypi/py-zerox/json · OPENED (the Python side looks dormant).
- Method, in the README's words: "Pass each image to GPT and ask nicely for Markdown" — raw README · OPENED.
- No structure, no footnote handling, no EPUB, no checks. Cloud vision model free-transcribes each page.

**pdf2epub-cli** (ahpxex/pdf2epub)
- v0.1.0, 2026-03-22; **AGPL-3.0-or-later** — https://pypi.org/pypi/pdf2epub-cli/json · OPENED. 2 stars, 24 commits, no releases — https://github.com/ahpxex/pdf2epub · OPENED · 2026-12-31.
- "can call a local or self-hosted OpenAI-compatible model for OCR cleanup and Markdown structuring"; works in batches of five pages — PyPI description · OPENED. Footnotes and contents handling: not described. Whether the model is constrained from rewording: not stated.

**pdf2epub** (porfanid/pdf2epub)
- 0.1.2, 2025-08-09; MIT — https://pypi.org/pypi/pdf2epub/json · OPENED. Marker → Markdown → EPUB, with "AI Postprocessing" by a cloud model. No release in 16 months.

**mistral_converter** (e-lie/mistral_converter)
- Cloud OCR service → a language model fixes the heading hierarchy → EPUB "with chapters, table of contents, images and footnotes" — https://github.com/e-lie/mistral_converter · OPENED. Cloud only. Stars and dates: not checked.

**pdf-book-ocr** (Joffoo/pdf-book-ocr)
- Cloud multimodal agents transcribe 10–15-page slices; Pandoc builds EPUB 3 with popup footnotes; MIT; 7 stars, 21 commits — https://github.com/Joffoo/pdf-book-ocr · OPENED · 2026-12-31.

### 6b. Same goal as this project, almost no users

**scan2epub** (WassimAarab08/scan2epub) — the nearest in stated intent.
- "Turn scanned public-domain books into clean, reflowable EPUB 3 — with AI when you want it, fully offline when you don't"; Apache-2.0; Python 3.12+; aimed at Spanish books of the 18th and 19th centuries — https://github.com/WassimAarab08/scan2epub · OPENED · 2026-12-31.
- Design claims: Tesseract by default; "Deterministic cleaning first" (running heads, page numbers, hyphens, long s, ligatures, paragraphs across pages); "Safe LLM post-correction. Corrections that drift too far from the original (normalized edit distance) are rejected… Every diff is stored" — README · OPENED.
- Reality: **1 star, 35 commits, no releases, 22 open issues**; roadmap shows local models 25% done, remote models 0%, web interface 0%; the benchmark table reads "TBD" — same page · OPENED.
- Verdict: a plan and an early build, not a usable tool. Worth reading for its edit-distance guard idea. Quality: cannot tell; nothing published.

**Humanist** (source at tcarmody/ocr) — the nearest in function for a Mac user.
- A native app for **macOS 26 and later on Apple silicon**; MIT; **2 stars, 779 commits**; the public beta build dates from May 2026 and the README says it is "well behind this README" — https://github.com/tcarmody/ocr · OPENED · 2026-12-31.
- Reads pages on the device with Apple Vision and a bundled Tesseract (English, Greek, Latin, Hebrew); optional whole-page readers are Surya 2.5 run locally through llama.cpp, or two cloud models at roughly 4 cents and half a cent per page — README · OPENED.
- Book features claimed: EPUB 3 with navigation; popup footnotes (`<aside epub:type="footnote">` with `noteref`); printed-contents-page parsing (one cloud model call); anchors per page and paragraph; an epubcheck wrapper; "Early Print mode" that modernises long s, u/v and i/j; and "Proofread Against Scan — reads each page… with two engines, and steps through the words they dispute" — README · OPENED.
- It removed its own model clean-up pass: a post-OCR LLM cleanup "has since been removed" (2026-12-29) — README · OPENED. A second project reaching the conclusion that model clean-up is the wrong tool.
- Its own figures: "On 45 scanned test pages [Surya 2.5] got 3.7% of characters wrong, against 36% for Apple Vision on its own. It can write a wrong digit or repeat a passage without warning." — README · OPENED. Self-reported, 45 pages, not independent.
- Verdict: one developer has already built most of the feature list as a closed-loop Mac app. It is not a command-line tool or library, it modernises spelling (the opposite of fidelity, though optional), it has no users to speak of, and its quality is unverified. It is the project to look at most closely before building, both to avoid duplicating it and to learn from the two-engine dispute view.

**pdf2epub MCP server** (mehmettoplu-rs/pdf2epub)
- Eight fixed tools (page info, render page, split, merge, build footnotes, build EPUB, validate EPUB) plus instructions for a coding agent that reads page images and types out the text; chapters are split using the printed contents page and a constant page offset checked on three chapters; footnotes linked both ways; needs a printed contents page; tuned for Turkish; MIT; **0 stars, 5 commits** — https://github.com/mehmettoplu-rs/pdf2epub · OPENED · 2026-12-31.
- Its README records a failure mode worth remembering: when the agent's context overflows it "keeps writing from a summary, producing fluent text that does not match the page" — same page · OPENED.

### 6c. Search for anything else

- Extended searches for 2026 "scanned book to EPUB" projects turned up comparison blog posts but no further tool with meaningful traction — themenonlab.blog "Best Open-Source PDF-to-Markdown Tools in 2026" and a 2026-10-06 article on pdf-craft at blog.brightcoding.dev · SNIPPET (not opened).
- A separate, widely used "OCR → clean EPUB" wrapper around Marker, MinerU or olmOCR: **not found.**

---

## 7. Internet Archive: derived EPUBs and "full text"

**Full text.** The Archive's OCR has been Tesseract since 2020.
- "This transition to Tesseract was completed near the end of 2020"; Tesseract 5.3.0 as of early 2023; outputs include hOCR (word boxes and confidence), a text-layer PDF, and `_djvu.txt`, the plain "full text" — https://archive.org/developers/ocr.html · OPENED · page dated 2020-01-29, updated 2023-02-23.
- The same page says the long s may be misread as "f", and that one mode "does not reconstruct the reading order" — OPENED.
- The plain full text is raw OCR page by page: running heads, page numbers, line-end hyphens and footnotes are all left in the flow. That is the "badly OCR'd" input this project starts from.

**Derived EPUB.**
- Generated on the fly, "(currently epub v2)" in 2016 — https://blog.archive.org/2016/04/14/upcoming-changes-in-epub-generation/ · OPENED · 2016-04-14.
- An older generator described itself as producing "primitively accessible ePub 3" from the commercial OCR's output — https://abbyy-to-epub3.readthedocs.io · OPENED · © 2017.
- The current code is `bin/hocr-to-epub` in internetarchive/archive-hocr-tools (**AGPL-3.0**; 59 stars) — raw:internetarchive/archive-hocr-tools/master/bin/hocr-to-epub and https://github.com/internetarchive/archive-hocr-tools/commits/master/ · OPENED. **It was heavily reworked between 2026-10-19 and 2026-11-19**: commit titles include "running-head furniture pass", "one file per section, joining pass, pagebreak markers inline", "pagebreak number as text, NCX pageList, Kobo nav", "report low-confidence pages in the notice", "recognise the chapters that are only a number".
- What that code does (source read, not run): removes running heads and page numbers by spotting repeats in the top and bottom 12% of the page; finds headings by font size against body size; builds the contents from top-level headings; joins a paragraph across a page when the first part has no end punctuation and the next starts in lower case; writes page-break markers and a page list.
- What it does badly or not at all: **hyphens at line ends are always removed** (`hyphens = ['-', '¬']`, no dictionary), so real compounds are fused; **no footnote detection or linking** (the word appears only in comments); no table reconstruction; no OCR correction.
- It opens every book with its own warning: "The book pages were scanned and converted to EPUB format automatically. This process relies on optical character recognition, and is somewhat susceptible to errors. The book may not offer the correct reading sequence, and there may be weird characters, non-words, and incorrect guesses at structure. Some page numbers and headers or footers may remain from the scanned page…" — same source file · OPENED.
- Whether the November 2026 code is what archive.org serves today: **not verified.**
- Verdict: honest, improving, and still a raw Tesseract text poured into an EPUB. Footnotes land in the middle of paragraphs. Useful to this project as (a) a free source of word-level hOCR for millions of books and (b) a baseline to beat.

---

## 8. Mainstream converters

**Calibre (PDF input and heuristics).**
- "PDF documents are one of the worst formats to convert from"; "Complex, multi-column, and image based documents are not supported"; "Extraction of vector images and tables from within the document is also not supported" — https://manual.calibre-ebook.com/conversion.html · OPENED · calibre 9.21.0 documentation, updated 2026-12-19.
- Calibre does no OCR. It uses whatever text layer the PDF has, so its result on an Archive PDF is the Archive's raw OCR re-wrapped. Running heads and page numbers end up in the text unless the user writes search-and-replace patterns — same page · OPENED.
- Heuristics available: unwrap lines (a "line un-wrap factor", default 0.45); detect unformatted chapter headings; delete blank lines; italicise common patterns; and "Remove unnecessary hyphens… **The document itself is used as a dictionary**" — same page · OPENED. That last idea is sound and reusable: only join a hyphenated word if the joined form appears elsewhere in the same book.
- Contents built from detected chapters or user-supplied patterns. Footnotes: not mentioned on the page.
- Verdict: fine container tooling (and a good EPUB editor), not a solution for scans.

**ABBYY FineReader (EPUB export).**
- FineReader PDF 16 can save to EPUB. Options on the EPUB settings page: layout "Formatted text" ("Retains the paragraphs but does not retain the exact positions of the objects and line spacing") or "Plain text"; retain fonts and sizes; embed fonts; use the first page as cover; picture quality; choice of EPUB version; keep metadata — http://help.abbyy.com/en-us/finereader/16/user_guide/epub_settings/ · OPENED · no date shown.
- That page has **no options for running heads, page numbers, footnotes, line breaks or hyphens** — same page · OPENED. Whether such controls exist elsewhere in the product for EPUB: not found.
- FineReader Server 14 "supports saving documents to EPUB version 2.0.1 and 3" — https://help.abbyy.com/en-us/finereaderserver/14/help/idd_formatsettingsepub · SNIPPET.
- Commercial, closed desktop software. Quality of footnote linking in its EPUB: cannot tell without running it; nothing in the documentation claims linked notes.

**Kindle (Send to Kindle PDF conversion).**
- Amazon's own pages returned errors to me (HTTP 503 on https://www.amazon.com/sendtokindle and the help page), so **nothing here is from a primary source.**
- Third-party guides say a PDF is kept as fixed pages unless "Convert" is put in the email subject, that the service does no OCR ("if your PDF is a scan, Kindle sees it as one big image"), and that reflow does poorly with columns and complex layout — smallpdf.com, pdfexpert.com and blog.the-ebook-reader.com guides · SNIPPET · dates unclear.
- Verdict: not a route for scanned books unless they already carry a text layer, and then it inherits that text's faults.

**Google Books and Google Play Books.**
- Google's help page confirms only that some free books can be downloaded as PDF or EPUB ("hover over eBook - Read at no cost… click PDF or EPUB"). It says nothing about how the EPUB is made or how accurate it is — https://support.google.com/books/answer/43729 · OPENED · no date shown.
- Reports that the EPUB is raw OCR "flowing text", that the option has been disappearing as the old viewer is replaced since 2021, and that downloads trigger a captcha — https://wiki.archiveteam.org/index.php/Google_Books · SNIPPET. A 2015 post describes Play Books silently dropping apostrophes from scanned text — scienceblogs.com "Google Play Books Ate My Apostrophes" · SNIPPET · 2015-04-06.
- Current quality of Google's public-domain EPUBs: **not verified**; I did not download one.

---

## 9. Human-in-the-loop gold standards

These are the only workflows whose output people trust word for word. They matter here for two reasons: they define what "right" looks like, and they have already written the checks a machine can run.

### 9a. Distributed Proofreaders (source texts for Project Gutenberg)

**Scale.** Founded 2000; 50,000th title posted 2025-12-07 — https://en.wikipedia.org/wiki/Distributed_Proofreaders · OPENED. About 2,000 books a year from thousands of volunteers.

**The rounds.** Read from the site's own code, since the project wiki now sits behind a login "to protect the server from internet scrapers" (https://www.pgdp.net/wiki/ · OPENED, blocked). Source: raw:DistributedProofreaders/dproofreaders/master/pinc/stages.inc · OPENED:
- **P1** — "The page-texts are the output from OCR software and need to have the text carefully compared to the image."
- **P2** — "The page-texts have already been proofread, and now need to have the text WordChecked and carefully compared to the image." Entry needs 300 P1 pages, 21 days and quizzes.
- **P3** — "…now need to be examined **closely** for small errors that may have been missed." Entry needs 150 P2 pages, 50 F1 pages, 42 days, and an evaluator checking at least 50 of the volunteer's pages.
- **F1** — "…now need to be formatted with markup which may be specific to the project."
- **F2** — "The page-texts in this round need to be carefully checked to remove any remaining formatting errors." Entry needs 400 F1 pages, 91 days, and an evaluation of 150 pages.
- **PP** (post-processing) — "Each book listed below has gone through multiple rounds of proofreading and formatting, and now needs to be massaged into a final e-text."
- **SR** (smooth reading) — a stage where volunteers read the finished text as a book.
- **PPV** (verification) — "experienced volunteers verify texts that have already been Post-Processed, and mentor new Post-Processors."
- So every page is compared with its scan by three different people, formatted by two more, assembled by a sixth, read through, and verified.

**Tools.**
- **Guiguts 2** (`guiguts` 2.1.13, 2026-12-19; GPL-2.0-or-later; Python and Tk; runs on macOS) — https://pypi.org/pypi/guiguts/json and raw:DistributedProofreaders/guiguts-py/master/README.md · OPENED. The post-processor's editor. Its source tree has modules for footnotes (pairing anchors with notes, renumbering, moving notes to "landing zones", joining a note to the previous one), spell check, word frequency, HTML conversion, and the checkers below — https://github.com/DistributedProofreaders/guiguts-py/tree/master/src/guiguts · OPENED.
- **Post-Processing Workbench** (web front end to pptext, pphtml, ppcomp and a smart-quote tool) — raw:DistributedProofreaders/ppwb/master/README.md · OPENED.
- **ebookmaker** (`ebookmaker` 0.14.10, 2026-12-23; GPL-3.0-or-later): "the tool used for format conversion at Project Gutenberg. It builds HTML5, EPUB2, EPUB3 and Kindle files (including KF8) from HTML." — https://pypi.org/pypi/ebookmaker/json and raw:gutenbergtools/ebookmaker/master/README.md · OPENED. Note the direction: the human-made HTML is the master, and the EPUB is derived from it.
- **ppgen** (a markup-to-text-and-HTML generator): described on SourceForge as MIT-licensed, with source said to be at github.com/wf49670/ppgen — https://sourceforge.net/p/ppgenerator and the project wiki · SNIPPET. I could not open a README at that repository (not found at the default locations). Current status: **not verified.**

**The checks, all of which a machine can run** (function names read from Guiguts source; source read, not run):
- **bookloupe** (successor to gutcheck): odd characters; hyphen and dash oddities; over-long and over-short lines; a line starting with punctuation; missing paragraph break; a lone stray character; "pling" scanno (! for I or l); extra full stop; comma or full stop after a word that cannot take one; common typos; misspaced punctuation; doubled punctuation; full stop where a comma belongs; miscased genitive ('S); unspaced bracket; closing quote with no punctuation before it; stray HTML tags and entities — raw:DistributedProofreaders/guiguts-py/master/src/guiguts/tools/bookloupe.py · OPENED.
- **jeebies**: the "he"/"be" confusion check. It scores each "he" or "be" by how common the surrounding phrase is in a reference list, with three sensitivity levels (C version 2005, Go 2020, Python 2024) — raw:DistributedProofreaders/guiguts-py/master/src/guiguts/tools/jeebies.py · OPENED.
- **pptxt / pptext**: spacing; repeated words; words that appear both hyphenated and unhyphenated in the book; unusual characters; ellipsis and dash forms; curly-quote balance; adjacent spaces; and a **scanno check** against a list of common OCR misreadings (`scannos.txt`), plus spelling against aspell and a per-book list of accepted words (`good_words.txt`) — raw:DistributedProofreaders/guiguts-py/master/src/guiguts/tools/pptxt.py and raw:DistributedProofreaders/pptext/master/USAGE.md · OPENED.
- **ppcomp**: compares two versions of the same book (for example the proofread text and the final HTML) while ignoring formatting, with options to "Extract and process footnotes separately" and "Regroup split wo-* *rds" — raw:DistributedProofreaders/ppcomp/master/README.md · OPENED. The same idea compares two OCR readings.
- A "Levenshtein edit distance check tool" for near-identical spellings, useful for catching one-off misreadings of names — raw:DistributedProofreaders/guiguts-py/master/src/guiguts/tools/levenshtein.py · OPENED (header only).

**What the people do that the checks cannot.**
- Decide whether an odd spelling is the author's, the printer's or the OCR's, by looking at the scan and knowing the period.
- Keep printer's errors or correct them, and record which in a transcriber's note.
- Read for sense. Smooth reading catches a wrong but valid word (a real word in the wrong place) that no list flags.
- Judge structure: what is a heading, a quotation, a poem, a sidenote, a note to a note.
- Handle Greek, Hebrew and unusual symbols by eye.
- The cost is time: a book usually spends months to years in the rounds (general knowledge of the queue lengths; exact current figures not found because the wiki is closed).

### 9b. Standard Ebooks

**What it is.** A volunteer project that makes carefully typeset EPUBs. Its step-by-step guide has 27 steps — https://standardebooks.org/contribute/producing-an-ebook-step-by-step · OPENED · undated living page.

- **It does not start from OCR.** A production starts from a Project Gutenberg transcription (`se create-draft --pg-id`); page scans are found only to check against and to cite as the source — same page · OPENED.
- Mechanical steps done by tool: split into chapter files; clean markup; `se typogrify` (curly quotes, dashes, spacing); `se semanticate` (semantic markup of common patterns); footnotes moved into one endnotes file with popup references; build the title page, manifest, spine and contents (`se build-toc`); `se lint`; `se build --check-only` (epubcheck, plus the DAISY accessibility checker if installed) — same page and raw:standardebooks/tools/master/README.md · OPENED.
- Finder tools that are pure checks: `se find-unusual-characters`, `se find-mismatched-diacritics`, `se find-mismatched-dashes`, `se interactive-replace` — same sources · OPENED.
- Editorial steps: `se modernize-spelling` ("Modernize spelling of some archaic words, and replace words that may be archaically compounded with a dash to a more modern spelling. For example, replace `ash-tray` with `ashtray`") and `se british2american` — README · OPENED. **These deliberately change the author's words** and are recorded as their own commit. A fidelity-first tool must not copy this step, or must keep it strictly optional and logged.
- Then a full human read: "proofread, proofread, proofread!"; an experienced producer needs "just an hour or two" to reach a draft, before proofreading — step-by-step guide · OPENED.
- Toolset: `standardebooks` **4.1.2, 2026-12-26; GPL-3.0-or-later**; needs Python 3.14.4 or later — https://pypi.org/pypi/standardebooks/json and tools README · OPENED.
- What is unique: a written house style (the Manual of Style), semantic markup far richer than any converter emits, original public-domain cover art, hand-written metadata. This is the benchmark for "good typography" in the brief.

### 9c. Wikisource (the ProofreadPage extension)

- Scan image beside the text, one wiki page per book page; pages are stitched into chapters by transclusion; five quality levels (0 to 4); GPL-2.0-or-later — https://www.mediawiki.org/wiki/Extension:Proofread_Page · OPENED · last edited 2026-11-29. The top level, "validated", means a second person has checked the page against the scan (my prior knowledge of Wikisource practice; not re-checked).
- Built-in joining of a word hyphenated across a page break, and a configurable page separator — same page · OPENED.
- **Footnotes across pages**: "On Wikisource all footnotes should be implemented with <ref> tags"; a note that continues on the next page gives its first part a `name` and marks the rest with `follow`, and "The separate parts will be rejoined… in the main namespace" — https://en.wikisource.org/wiki/Help:Footnotes_and_endnotes · OPENED · last edited 2025-12-05. This is the cleanest existing data model for cross-page notes: the continuation names the note it belongs to.
- OCR offered to volunteers: "There are currently three OCR engines available: Tesseract, Google and Transkribus." — https://www.mediawiki.org/wiki/Help:Extension:Wikisource/Wikimedia_OCR · OPENED · last edited 2026-05-22.
- EPUB export from Wikisource exists as a separate service (my prior knowledge; **not re-checked**).
- What is unique: every page is permanently tied to its scan, so any reader can check any word. That page-to-scan link is exactly what the automatic tools throw away.

### 9d. What to take from the humans

- A machine can run all of DP's and SE's *checks*. No existing automatic converter runs any of them.
- A machine cannot yet replace the *judgement*, but it can narrow where judgement is needed: list the doubtful words with their scan crops, instead of asking a person to read every page three times.
- Both DP and Wikisource keep text aligned to page images until the very end. Both treat rewording as forbidden and record every deliberate change. Both are the proof that the fidelity bar in the brief is reachable, at a cost in human hours that a good tool could cut but not remove.

---

## 10. Image preprocessing

**OCRmyPDF.**
- "OCRmyPDF adds an OCR text layer to scanned PDF files, allowing them to be searched or copy-pasted." Engine: Tesseract. Output: PDF (PDF/A by default), with an optional plain-text sidecar — raw:ocrmypdf/OCRmyPDF/master/README.md and https://ocrmypdf.readthedocs.io/en/latest/cookbook.html · OPENED.
- **17.16.1, 2026-12-30; licence MPL-2.0** — https://pypi.org/pypi/ocrmypdf/json · OPENED. Installs with Homebrew on macOS — README · OPENED.
- Image steps: `--rotate-pages` ("attempts to determine the correct orientation for each page"), `--deskew`, `--remove-background`, `--clean` ("uses unpaper to clean up pages before OCR, but does not alter the final output"), `--clean-final`, `--oversample` — cookbook · OPENED. It warns that the last three "may leave undesirable visual artifacts".
- A RapidOCR engine was added in 17.14.0 — cookbook · OPENED.
- Use here: not an EPUB tool. Worth reusing as a well-tested way to run orientation fixing, deskew and a Tesseract pass over a PDF. Not needed if page images are handled directly.

**unpaper.**
- "a post-processing tool for scanned sheets of paper, especially for book pages that have been scanned from previously created photocopies"; removes dark edges, deskews; "the automatic processing will sometimes fail. It is always a good idea to manually control the results" — raw:unpaper/unpaper/master/README.md · OPENED.
- "The entire `unpaper` project is licensed under GNU GPL v2" (SPDX: GPL-2.0-only) — same file · OPENED.
- Use here: as an optional external program at most. Designed for bitonal photocopy scans, not for greyscale library scans.

**ScanTailor Advanced.**
- An interactive desktop program: split facing pages, deskew, select the content area, set margins, output with dewarping and adaptive binarisation (Sauvola, Wolf). "This software is licensed under GNU GPLv3." 370 stars — https://github.com/ScanTailor-Advanced/scantailor-advanced · OPENED · 2026-12-31.
- Still maintained: latest commits 2026-05-24, including "release: bump version to 1.2.1" — https://github.com/ScanTailor-Advanced/scantailor-advanced/commits/master/ · OPENED.
- Use here: ignore as a dependency (GUI-first, GPL-3). Recommend it to users who photograph their own books. Whether it has a usable batch command line: not verified.

**Dewarping libraries.**
- `page-dewarp` 0.3.4, 2026-05-12, MIT: "Page dewarping and thresholding using a cubic sheet model." — https://pypi.org/pypi/page-dewarp/json · OPENED. Small, pure Python and OpenCV; suited to camera photos of curved pages.
- Learned dewarping models (for example those bundled with document-OCR toolkits): not researched in this slice.
- MinerU 4.5 now has its own built-in step: it "automatically rectifies skew and perspective distortion in scans and photos" — raw:opendatalab/MinerU/master/README.md · OPENED.

**Do modern vision-language OCR models still benefit from deskew, dewarp and binarisation?** The evidence is thin and I found no controlled study on old book scans. What there is:
- **Orientation: yes, clearly.** "Seeing Straight: Document Orientation Detection for Efficient OCR": correcting rotation before OCR improves results "by up to 14% for closed-source models and up to 4x for open-weights models" — https://arxiv.org/abs/2511.04161 · OPENED · v2 2026-03-15.
- **Small skew: weak or mixed.** One 2026 conference paper found skew correction gave the best average for one model and no preprocessing the best for another, and says its results "support no universal pre-processing policy" — https://sol.sbc.org.br/index.php/eniac/article/view/46889 · OPENED · 2026. Marker reports 84.6–89.1 on its rotation-and-skew test set without any external preprocessing — raw:datalab-to/marker/master/README.md · OPENED.
- **Binarisation: probably harmful for these models.** The same paper found binarisation "often had lower field-level F1 scores" — same URL · OPENED. Binarising was invented for classical engines (the Archive applies Otsu thresholding for Tesseract — https://archive.org/developers/ocr.html · OPENED); vision models are trained on colour and greyscale pages.
- **Dewarping: unclear.** One vendor claims its model reads crumpled, photographed pages with no dewarping — a write-up of TeleOCR · SNIPPET (vendor's own figures). Flatbed library scans are rarely warped enough to matter; camera captures of tight bindings are.
- **Show-through is a real hazard.** Marker issue #1081 (above) is a case of ink from the reverse side triggering a 58-word fabrication. That argues for either suppressing show-through before a vision model reads the page, or — safer — detecting the damage by comparing against a second, classical reading. No tool does either. Whether suppression actually helps: untested.
- **My reading of this:** do the cheap geometric fixes (orientation, splitting two-page spreads, cropping to the page). Keep greyscale or colour for vision models. Binarise only the copy sent to a classical engine. Treat dewarping as optional for camera captures. This is a recommendation from weak evidence, not an established result.

---

## Comparison table

Sources for every cell are in the tool's section above. "Not verified" means I could not establish it from documents and did not run the tool. "Claimed" means the project says so and I have no independent evidence.

| Tool (version, date) | Makes EPUB | Footnotes linked | Contents built from | Language-model role | Runs on Apple Silicon | Licence |
|---|---|---|---|---|---|---|
| **pdf-craft** 2.7.1 (2026-12-12) | Yes, EPUB 3 | Yes, but off by default; cross-page handling in code; tested on one 26-page file | Printed contents page if flagged, else detected headings | OCR is a vision model. Optional: contents levels, metadata, footnote classifying. No body rewriting since v1.0 | **No for local OCR** (NVIDIA only). Only via remote OCR service | MIT (code); model licences separate |
| **Marker** 2.2.1 (2026-11-27) | No | No (labelled only) | Detected headings | Optional `--use_llm`: edits tables, forms, equations, heading levels, optionally whole pages (rewrites) | Yes (small engine on CPU; vision model through llama.cpp) | Apache-2.0 (code); weights "AI Pubs Open RAIL-M (Modified)" with USD 5M cap and share-alike on output |
| **MinerU** 4.5.8 (2026-12-30) | Yes, minimal: one XHTML file, no chapters, cover or page list; Python API only | Not verified | Printed contents block if it resolves to headings, else heading levels | OCR is a vision model in the standard and advanced tiers; no rewriting step | Yes (llama.cpp or MLX; 16 GB advised) | MinerU Open Source License (Apache-2.0 plus terms) |
| **olmOCR** 0.4.27 (2026-03-12) | No | No | None | A 7B vision model transcribes each page | No (NVIDIA or remote server) | Apache-2.0 |
| **Docling** 2.159.2 (2026-12-23) | No | No (labelled only; linking not found) | Detected headings | Optional (picture descriptions, vision pipeline) | Yes, including Apple's Vision OCR | MIT (code); model licences separate |
| **llm_aided_ocr** | No | No | None | **Corrects and reformats the text** | Not verified | MIT plus rider |
| **zerox** | No | No | None | Cloud vision model transcribes each page | Cloud only | MIT |
| **pdf2epub-cli** 0.1.0 (2026-03-22) | Yes | Not described | Not described | OCR clean-up and structuring (rewording not ruled out) | Not verified | AGPL-3.0-or-later |
| **scan2epub** (no release) | Yes, EPUB 3 (claimed) | Not verified | Not verified | Optional correction, rejected if edit distance too large (claimed) | Not verified | Apache-2.0 |
| **Humanist** (beta, May 2026) | Yes, EPUB 3 (claimed) | Yes, popup notes (claimed) | Printed contents page via one cloud call, or headings (claimed) | Optional whole-page readers; its clean-up pass was removed | **Yes, Apple Silicon only** | MIT |
| **pdf2epub MCP server** | Yes (claimed) | Yes, both directions (claimed) | Printed contents page plus page offset | A coding agent types out each page from the image | Cloud agent | MIT |
| **pdf-book-ocr** | Yes, via Pandoc (claimed) | Yes (claimed) | Not verified | Cloud agents transcribe slices | Cloud only | MIT |
| **Internet Archive `hocr-to-epub`** (Nov 2026 code) | Yes | **No** | Headings found by font size | None | Server-side; not tested locally | AGPL-3.0 |
| **Calibre** 9.21 | Yes | No (not mentioned) | Detected chapters or user patterns | None | Yes | Not re-checked |
| **ABBYY FineReader PDF 16** | Yes | Not documented | Not documented | None | Not checked | Proprietary |
| **Send to Kindle** | Own format | No (snippets only) | — | None | Cloud | Proprietary |
| **Google Books EPUB** | Yes, for some free books | Not verified | Not verified | None known | Cloud | Proprietary |
| **Distributed Proofreaders → ebookmaker** 0.14.10 | Yes, from human-made HTML | Yes, by hand | By hand | None | Tools run on macOS | GPL-2.0-or-later (Guiguts), GPL-3.0-or-later (ebookmaker) |
| **Standard Ebooks toolset** 4.1.2 (2026-12-26) | Yes | Yes (endnotes, tool-assisted, human-checked) | `se build-toc` from marked-up headings | None | Yes | GPL-3.0-or-later |
| **Wikisource ProofreadPage** | Through a separate export (not re-checked) | Yes, including across pages (`follow`) | By hand | None | Web | GPL-2.0-or-later |
| **OCRmyPDF** 17.16.1 (2026-12-30) | No (PDF) | — | — | None | Yes | MPL-2.0 |

---

## What is already solved and reusable

Each item is a thing a new tool should take rather than rebuild. Sources are in the sections named.

1. **Finding the parts of a page.** Marker, MinerU and Docling all label blocks as body text, heading, footnote, running head, page number, table, figure, caption and printed contents, with boxes (§2, §3, §5). A new tool should accept one or more of their outputs as input, not train a layout model.
2. **Removing running heads and page numbers.** All tools do this; published scores are 90–96 on olmOCR-bench (§2, §4). The Archive's repeat-detection rule is a simple fallback (§7). The only improvement needed is to keep what was removed, so page numbers can become page markers.
3. **Reading pages locally on a Mac.** Several working routes exist: Marker's small CPU engine; the Surya 2.5 vision model through llama.cpp; MinerU through llama.cpp or MLX; Docling with Apple's Vision OCR; plus Tesseract everywhere (§2, §3, §5).
4. **Word positions and confidence.** Tesseract hOCR and Apple Vision give a box and a confidence per word. The Archive publishes hOCR for its scans, so for those books a positioned reading is free (§7). Vision-language models give no word positions (§2, §3).
5. **EPUB 3 packaging and checking.** Writing a valid EPUB with navigation, `noteref` links and footnote asides is routine; `epub-generator` (MIT) shows the shape but hard-codes Chinese as the language (§1). epubcheck is the standard validator and both Standard Ebooks and Project Gutenberg's ebookmaker call it; Standard Ebooks also runs the DAISY accessibility checker (§9).
6. **Text checks from the proofreading world.** bookloupe, jeebies, pptxt, scanno lists and ppcomp exist as readable Python in Guiguts 2 (§9a). `se lint`, `se typogrify` and the `se find-…` tools exist as a command-line program (§9b). Licences are GPL, so the safe ways to reuse them are to run them as separate programs on the output or to write new checks from the published descriptions.
7. **Ideas already proven by others.**
   - Join a line-end hyphen only when the joined word occurs elsewhere in the book (Calibre, §8).
   - A cross-page footnote continuation names the note it belongs to (Wikisource `follow`, §9c).
   - A model may classify and link footnotes but may not rename or drop them (pdf-craft's refactor note, §1).
   - Reject a correction whose edit distance from the OCR is too large, and store every difference (scan2epub's stated design, §6b).
   - Read each page with two engines and show a person only the words they dispute (Humanist's stated design, §6b).
   - Use the printed contents page with a constant page offset checked on a few chapters (the MCP server, §6b). Prefer the printed contents only when its entries resolve to real headings (MinerU, §3).
   - Inline page-break markers plus a page list (the Archive's generator, §7).
8. **Geometric clean-up.** Orientation detection and deskew through Tesseract or OCRmyPDF; `page-dewarp` (MIT) for camera captures (§10).

---

## What nobody does well yet

This is the gap. Items are ordered by how much they matter to the brief.

1. **Proof that the words are the source's words.** No converter keeps a link from each output word to its place on the scan, compares independent readings, or tells the user which words are doubtful. Marker, MinerU and olmOCR each have reports of text invented, dropped or silently replaced, with a clean exit code (§2, §3, §4). A MinerU user asked for exactly this ("no provenance or disagreement marker") and it was not taken up (§3). The human workflows have it and take months. **A tool whose output comes with a per-word audit trail and a short list of disputed readings would be new.**
2. **Old print.** Every published old-scan score is about 50 or lower out of 100, and the one benchmark with that category contains tests a faithful transcription cannot pass (§4). No mainstream tool has a considered policy for the long s, ligatures, Latin and Greek passages or period spelling; the two small projects that do handle the long s modernise it (§6b). Nobody publishes results on 18th- or 19th-century English books.
3. **Footnotes as a whole-book problem.** Symbol marks that restart on every page, notes that run over the page, notes inside quotations, and a check that every marker has exactly one note. Only pdf-craft attempts it; its evidence is one 26-page document, its default is off, and its careful tier needs a hosted proprietary scorer (§1). Marker, MinerU, Docling and the Archive label or ignore notes (§2, §3, §5, §7).
4. **Hyphen and paragraph joining with evidence.** pdf-craft and the Archive delete the hyphen unconditionally; pdf-craft also treats dashes as hyphens; Docling and MinerU have open or recent bugs here (§1, §3, §5, §7). Nobody records the decision so it can be reviewed. This is a common, visible error in every automatic EPUB of an old book.
5. **A contents page that is checked.** Pieces exist in four tools, but none reconciles the printed contents, the detected headings and the printed page numbers into navigation plus a page list. pdf-craft's request for original page numbers has been open for 18 months (§1).
6. **A real book file.** MinerU writes one giant XHTML file (§3). The Archive's has no notes (§7). pdf-craft's may declare the wrong language (§1, not verified on output). None runs Standard Ebooks–style checks on what it produces. Typography of the standard the brief asks for is, today, only made by hand (§9b).
7. **A fidelity-first tool that runs locally on a Mac under a clean licence.** pdf-craft needs NVIDIA or a remote service (§1). olmOCR needs NVIDIA (§4). Marker runs, but its weights licence caps commercial use and claims share-alike over output (§2). MinerU runs and its licence is workable (§3). Docling runs but reads old pages poorly with default engines (§5).
8. **The middle ground between "no human" and "every page three times".** Converters give the user nothing to review. Proofreading projects make people read everything. No tool produces a ranked queue of the few hundred places in a book that need a human eye, each with its scan crop (§9d).
9. **Tables in old books.** No tool publishes anything on ruled, multi-page or brace-grouped tables from old print. Cannot tell how good any of them is without running them.

---

## What I could not verify

- **Any output quality by my own test.** I ran no tool and downloaded no model. Everything about quality is from documents, source code, vendor benchmarks and issue reports.
- **pdf-craft:** whether finished EPUBs declare `zh` as the language (read in the template only); whether output passes epubcheck; how footnote linking behaves on a long English book with symbol marks; licences of the individual OCR model weights; behaviour on the long s.
- **Marker:** whether cross-page paragraph joining applies to pages read by the vision model (my inference from source); the legal effect of the weights licence's "Share-a-Like" clause on output text; the licence of the Indra weights; the earlier GPL history (prior knowledge only).
- **MinerU:** whether body footnote markers are linked to page footnotes on scanned PDFs; a current-version score on old scans; whether any issues concern old books (one narrow search).
- **olmOCR:** why development stopped after March 2026, and whether a successor exists elsewhere.
- **Docling:** whether any current pipeline links footnotes or uses the printed contents page.
- **Chandra OCR**, which has the best old-scans score in olmOCR's table (50.4 at version 0.1.0): current version, licence and Mac support were outside what I researched.
- **Small projects:** every quality claim by scan2epub, Humanist, the MCP server, pdf-book-ocr and mistral_converter is the author's own. Latest-commit dates for llm_aided_ocr and zerox were not shown on the pages I opened.
- **Internet Archive:** whether the November 2026 `hocr-to-epub` code is deployed in production.
- **ABBYY FineReader:** whether its EPUB export links footnotes or removes running heads (not in the documentation I opened); EPUB versions for the desktop product (the server figure is a snippet).
- **Kindle:** everything. Amazon's pages returned HTTP 503; only third-party snippets.
- **Google Books / Play Books:** how the EPUBs are made and how good they are today; whether the download option still exists for most public-domain books.
- **Distributed Proofreaders:** the wiki is behind a login, so guidelines, typical time per book and the current scanno lists were not read; round definitions come from the site's source code instead. ppgen's repository, licence and status (snippets only). The DP post-processing guidelines page I tried returned 404.
- **Wikisource:** EPUB export service; the meaning of each quality level (prior knowledge).
- **Calibre's licence** was not re-checked.
- **Preprocessing:** no controlled study of deskew, dewarp, binarisation or show-through removal for vision-language OCR on old book scans was found; the recommendation in §10 rests on two small papers, vendor statements and one bug report. ScanTailor Advanced batch use not verified. Learned dewarping models not researched.
- **Search coverage:** GitHub's unauthenticated API limit was hit partway through, so some repository facts came from the HTML pages and PyPI instead of the API. A 2026 project with real traction that I simply did not find remains possible, though my searches found none.
