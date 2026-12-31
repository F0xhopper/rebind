# Rebind: plan

This is the plan for building Rebind. It rests on [`RESEARCH.md`](RESEARCH.md), and section references such as "R§3.2" point there. Nothing here is built yet. The decisions that need the owner's answer are collected in [section 14](#14-decisions-for-the-owner).

## 1. Summary

Rebind takes a scanned book and produces an EPUB a careful reader can trust, with a report saying how far to trust it.

- **Shape.** A Python library with a command line. Each book has a working folder; each stage reads and writes files there, so work is cached, resumable and open to inspection. A job service for a website can wrap the same library later.
- **Method.** Every page is read twice by readers that fail in different ways: a vision-language model, and a conventional OCR engine that also supplies the position of every word. Where they agree the text is accepted. Where they disagree the difference is sorted by kind, settled by a constrained choice made from the page image, or put in a short review queue. No model ever retypes or "cleans" the text.
- **Structure.** Rules over geometry and repetition find running heads, footnotes, headings and paragraphs. A language model handles the judgement calls by labelling numbered lines. Footnotes are checked against the numbering the page itself prints.
- **Output.** An EPUB 3 written directly by Rebind, validated with EPUBCheck and Ace, with a real contents list, a page list tied to the printed pages, linked footnotes that pop up on e-readers, honest metadata and a restrained stylesheet. Beside it, a quality report: how much of the text two readings confirm, what was decided and by whom, and what still needs a human eye.
- **First step.** Not the pipeline. A measuring harness and a proper comparison of engines on about 260 hand-checked pages from 13 books, because the one number the method depends on, how often two different readers make the same mistake on old print, has not been measured by anyone (R§3.2).
- **Cost.** Nothing if everything runs locally; about $4 for a 400-page book with the recommended settings; about $9 with the careful ones (section 11).

## 2. What Rebind is, and is not

**It is** a fidelity-first converter for public-domain and user-owned books: scanned PDFs, PDFs with a poor text layer, and Internet Archive items. Its promise is that the words in the EPUB are the words on the page, and that it tells you where it is unsure.

**It is not** a general PDF converter, a proofreading app, or an OCR engine. It uses other people's engines and will swap them as they change. It does not correct the author, the translator or the printer. It refuses copy-protected files and does not handle comics or fixed-layout books.

**Is something else already good enough?** No. pdf-craft is the nearest popular tool and it cannot run its OCR locally on a Mac, has no second reading, joins words across dashes without checking, discards printed page numbers and leaves footnote linking off by default (R§6). Marker, MinerU, olmOCR and Docling either do not produce EPUB or have recorded cases of invented, altered or dropped text. The gap Rebind fills is the part between OCR and packaging: showing that the words are the source's words, and assembling a whole book with its notes, contents and page numbers intact.

## 3. Where the research changed the brief's proposals

| Proposal in the brief | Verdict | What changes |
|---|---|---|
| Make the OCR engine swappable, chosen by measurement | **Confirmed** | The second reader must also be chosen per book. Ordinary Tesseract gets one word in five wrong on long-s print and cannot serve there (R§1.4). |
| Read every page twice and flag lines where the readings disagree | **Confirmed, with four changes** | Flag words, not lines: at typical error rates most lines contain a difference (R§3.2). Sort differences by kind before anyone sees them: most are footnote markers, hyphens and punctuation (R§1.3). Treat agreement as strong evidence, not proof, and sample it. Keep the readings independent: never show one reader the other's text. |
| Use the Internet Archive's own text as one reading | **Confirmed for older scans** | Its ABBYY text was the best conventional reading tested (0.70% word errors). Its Tesseract text on long-s books is unusable as a check (19.7%) (R§1.2, R§1.4). |
| Have an LLM label lines without retyping them | **Confirmed** | Three studies and one neighbouring tool show LLM correction makes historical text worse (R§3.4). Labels need a guard of their own (section 6.6). |
| Score against a clean reference (Gutenberg, CCEL) | **Changed** | Two of the suggested books have no usable reference, and the Douay-Rheims and Vulgate texts match no printing (R§7.1). Use Wikisource page transcriptions tied to the same scan, hand-key sample pages for the target books, and grade every reference by how closely it matches. |
| Inputs: scanned PDF, text-layer PDF and Archive link first | **Confirmed, Archive link first of the three** | An Archive item brings a free second reading, printed page numbers, italics and catalogue data (R§1.7). |
| Outputs: EPUB 3 and a quality report first, Markdown second, Kindle and Kobo through Calibre, no MOBI | **Confirmed** | The report is part of the product, not a log. |
| Test books suggested | **Mostly replaced** | See section 9. Stand-ins with trustworthy references cover each kind of difficulty; the two target books stay in, scored on hand-keyed pages. |

One finding was not anticipated by the brief: among engines that return word positions, only ABBYY reliably saw superscript footnote numbers (R§1.2). Footnote markers therefore come from the model reading and from page geometry, and are checked by numbering, not by a second reading.

## 4. Principles

1. **Words come only from readings of the page.** Every word in the output can be traced to a page, a position and the readings that support it.
2. **Models read, choose and label. They never rewrite.** The one place a model produces text is the first reading, and that reading is checked.
3. **Nothing is fixed silently.** Printer's errors stay. Every automatic decision is recorded. Editorial changes (such as writing s for ſ) are stated policies in the book's settings, applied uniformly and reversible.
4. **Uncertainty is reported, not hidden.** A book with forty doubtful words says so and lists them.
5. **Every stage can be re-run alone.** Changing an engine or a rule does not mean paying for OCR again.
6. **Engines are replaceable parts.** The comparison harness is kept and re-run when a new model appears.
7. **A human correction is never lost.** Corrections live in a file beside the book and are re-applied on every rebuild.

## 5. Architecture

```mermaid
flowchart TD
    S[Source: Archive item or PDF] --> I[1 Ingest]
    I --> P[2 Page images and page map]
    P --> A[3a First reading: vision-language model]
    P --> B[3b Second reading: conventional engine with word boxes]
    A --> R[4 Reconcile: align, sort differences by kind]
    B --> R
    R --> J[5 Adjudicate: constrained choice from the image]
    J --> C[6 Coverage and footnote checks]
    C --> L[7 Label lines: rules, then a model for judgement calls]
    L --> M[8 Assemble the book model]
    X[Corrections file] --> M
    M --> E[9 Write EPUB, validate]
    M --> Q[10 Quality report and review queue]
    Q -.human edits.-> X
```

### 5.1 The working folder

One folder per book. Everything Rebind knows about a book is in it.

```
work/<book-id>/
  book.toml               settings: source, metadata, editorial policy, engines
  source/                 the input as given, plus Archive side files
  pages/0001.png ...      normalised page images
  pages/pages.json        per page: size, resolution, rotation, printed page number, kind
  readings/<engine>/0001.json    one file per page per engine
  reconcile/0001.json     aligned readings and classified differences
  decisions/0001.json     how each difference was settled, and by what
  text/0001.json          settled page text: tokens with provenance
  labels/0001.json        a label for every line
  book.json               the assembled book
  corrections.tsv         human overrides, re-applied on every build
  out/<slug>.epub
  out/report.html, out/report.json
```

Each stage writes a small manifest with a hash of its inputs and settings. A stage is skipped when its manifest still matches. `book.toml` and `corrections.tsv` are the only files a person edits.

### 5.2 A reading

```json
{
  "engine": "kraken", "model": "catmus-print-fondue-large", "version": "7.3",
  "image_sha256": "…", "seconds": 8.3,
  "lines": [
    { "id": "l017", "box": [212, 1480, 1640, 1532],
      "words": [ { "text": "ſuffers", "box": [398, 1484, 540, 1530], "conf": 0.97 } ] }
  ]
}
```

A model reading has the same shape without boxes or confidence. It gets positions by alignment with the conventional reading (stage 4).

### 5.3 A settled token

```json
{ "text": "aeviternum", "page": 120, "line": "l044", "box": [1310, 2204, 1466, 2240],
  "support": ["claude-sonnet-5-6", "tesseract-lat"], "status": "agreed" }
```

`status` is one of `agreed`, `format-only`, `rule`, `adjudicated`, `single-reading`, `human`. The report's headline figures are counts of these.

### 5.4 The corrections file

Tab-separated, one row per override, keyed by page, the original text and its position so that a row still applies after the page is read again by a different engine:

```
page  box                    was         now          note
120   1310,2204,1466,2240    aeternum    aeviternum   checked against scan
```

This is the per-book fixes file of the existing `pdf2epub` workflow, with positions added.

## 6. The stages

### 6.1 Ingest

- **Internet Archive item**, by identifier or URL. Fetch the catalogue record, `_hocr.html`, `_abbyy.gz` when present, `_page_numbers.json`, and page images one at a time. Use a configurable User-Agent, a pause between requests, retries that honour `Retry-After`, and a local cache so nothing is fetched twice (R§10.5).
- **PDF.** Render pages with pypdfium2 at the scan's native resolution. If the PDF has a text layer, extract it with positions and treat it as one more reading, never as truth.
- **Refuse** encrypted or password-protected files with a clear message.
- Record edition facts from the scanned title page, not only from the catalogue, which is wrong often enough to matter (R§7.1).

### 6.2 Page preparation

- Detect and fix rotation. Keep greyscale for the model reading; binarise only for conventional engines that want it (report 05).
- Classify each page: text, blank, plate, title, contents, index. Blank and plate pages are where models invent text (R§2.2, R§6), so they are not sent for transcription. A plate becomes a figure.
- Build the page map: leaf number to printed page number, from the Archive's file when present, otherwise from the page-number lines found in stage 7.

### 6.3 First reading: a vision-language model

- One page image per request, at up to 2,576 pixels on the long side, with a fixed prompt that asks for the page line by line exactly as printed: printed line breaks kept, hyphens kept, nothing corrected or completed, `[?]` for the unreadable, superscript note numbers marked, columns in order, margin notes last. The pilot's prompt is the starting point (`experiments/pilot/README.md`).
- Keeping printed line breaks is deliberate. It makes alignment with the second reading robust and lets the coverage check work line by line.
- Dense two-column pages may need splitting into column crops so that small type is large enough. Phase 0 tests this.
- The reader never sees any other reading of the page.
- Use the Batch API where waiting a few hours is acceptable; it halves the price.
- Record the model identifier with every reading. A reading made by a different model version is a different reading.

### 6.4 Second reading: a conventional engine

Chosen per book by these rules, which Phase 0 will confirm or adjust:

| Situation | Second reader |
|---|---|
| Archive item with ABBYY text (most scans made before 2021) | The Archive's hOCR. Free, and the best conventional reading measured. |
| Printed before about 1800, or the long s is detected on sample pages | Kraken with CATMuS-Print. |
| Anything else | Kraken with PP-OCRv6 or Tesseract 5, whichever Phase 0 favours. PP-OCRv6 was more accurate and saw more footnote markers; Tesseract is five times faster. |

A third conventional reading is cheap and is used as a free tie-breaker in stage 5 when two are available.

### 6.5 Reconcile and adjudicate

**Align.** Match the first reading's lines to the second reading's lines, then words within lines, on a comparison key that folds quotes, dashes, ligatures and ſ. Each first-reading word inherits the box of the word it aligns with.

**Sort every difference into a class:**

| Class | Example | Handling |
|---|---|---|
| Format only | curly or straight quote, `ﬁ` or `fi`, spacing | Settled by the editorial policy. Not queued. |
| Line-end hyphen | `un-` / `derstood` | Left for stage 8, which has the whole book as evidence. |
| Footnote marker | `above.¹` against `above.` | Handed to the footnote check (6.7). |
| Second reading is a non-word, first is a near word that occurs elsewhere in the book | `mihil` / `nihil` | Accept the first reading. Sample a share of these for audit. |
| Both are real words | `aeternum` / `aeviternum` | **Adjudicate.** Highest risk. |
| Old and modern spelling pair | `Antient` / `Ancient` | **Adjudicate**, with the printed form expected. |
| Numbers, names, citations | `xlv` / `xiv` | **Adjudicate.** Models are weakest here (R§1.2). |
| Text in the first reading with nothing under it in the second | a possible invention | **Adjudicate** from the image region. If the region has no ink, delete and record. |
| Inked line in the second reading with nothing in the first | a possible omission | **Adjudicate.** This is the dropped-line check. |

**Adjudicate.** Cut the line out of the page image at full resolution. Show it to an adjudicator with the candidate readings in random order and unlabelled, and ask which is printed: the first, the second, or neither. The answer is a fixed choice, not text. Where a third conventional reading exists, use it first: if it sides with one candidate, accept that without a model call. Use a different model from the first reader as adjudicator. "Neither", or a split, goes to the review queue.

**Audit what agreed.** Draw a random sample of agreed lines for the same adjudication. The report states how many were sampled and how many were wrong, which gives an honest upper bound on what two agreeing readers both missed.

### 6.6 Label lines

Every line gets one label: body, heading (with level), running head, page number, footnote, margin note, block quotation, verse, caption, table, signature mark, catchword, contents entry.

- **Rules first.** Running heads and page numbers repeat in the same band across pages. Footnotes sit at the foot in smaller type, often under a rule or a gap. Signature marks and catchwords sit alone on the last line. Headings are centred, spaced or in capitals, with space around them.
- **A model for what rules leave open.** Give it the lines of a chapter with their identifiers, sizes and positions, and ask for a label per identifier through a fixed schema. It returns identifiers and labels only, so it cannot change a word.
- **Guards on the labels.** Nothing is dropped as a running head unless it also repeats. Nothing is a footnote unless it is in the foot zone. A label the rules contradict goes to the review queue.

### 6.7 Footnote and coverage checks

- Per page: markers in the body and numbers on the notes match one to one; numbers rise without gaps from the previous page or restart at 1 in a consistent way; notes that share a printed line are ordered along the row. A page that fails is queued with the reason.
- A note that runs on to the next page is joined to its start.
- Coverage: every inked line the conventional engine found is accounted for, as output text or as something labelled and deliberately left out. Page length is compared between readings, and a repeated-phrase run at the end of a page fails it (report 06, section 2.6).

### 6.8 Assemble the book

- **Paragraphs.** Join lines. Join across a page break when the page ends without closing punctuation and the next begins without indent.
- **Hyphens.** For a word broken at a line end, look in the whole book: if the joined form occurs elsewhere, join; if the hyphenated form occurs within a line elsewhere, keep the hyphen; otherwise fall back to a word list. Record each decision. List the undecided in the report.
- **Footnotes.** Attach each note to its marker. Collect notes at the end of their chapter.
- **Headings and contents.** Build the heading tree. Compare it with the printed contents page: titles and page numbers there should match headings found. Differences are queued.
- **Front and back matter.** Title page, dedication, preface, contents, index, each marked for the EPUB's landmarks.
- **Language.** Tag runs of Latin, Greek and Hebrew.
- **Editorial policy** from `book.toml` is applied here and only here: ſ, æ and œ, typographic ligatures, quotation marks.
- **Corrections** are applied last, by position.

### 6.9 Write the EPUB

Rebind writes the container itself with a zip library and lxml. No pandoc and no ebooklib (R§5, R§10.1).

- One XHTML file per chapter. Navigation with contents, landmarks and a page list; an NCX file for older readers.
- Footnotes as `aside` elements at the end of each chapter, with `noteref` links and back-links, the pattern that works in Apple Books, Kindle, Kobo and KOReader (R§5).
- Invisible page-break markers carrying the printed page numbers.
- A stylesheet that sets no font, size, line height or colour on the body.
- Metadata: stable identifier, title and subtitle, author and translator with roles and sort names, source statements for the scan and the printed edition, language, series.
- Accessibility metadata that claims only what is true.
- Deterministic output: the same inputs give the same bytes.
- Validate every build with EPUBCheck and Ace. A build with errors fails.
- The 70-item checklist in [`research/04-epub-craft.md`](research/04-epub-craft.md) is the specification for this stage, and most of its items become automated tests.

### 6.10 The quality report

An HTML file and the same data as JSON.

- **Headline.** Words in the book. Share confirmed by two independent readings. Share settled by rule, by adjudication, by a human. Words resting on one reading. Items awaiting review.
- **Review queue**, ranked by risk: possible inventions and omissions first, then real-word disagreements, then numbers and names. Each item shows the line image and the candidates, and the row to paste into the corrections file.
- **Audit result** for agreed text.
- **Structure checks.** Footnote numbering page by page, contents against headings, hyphen decisions, pages classified as blank or plate.
- **Validation.** EPUBCheck and Ace output.
- **Provenance.** Engines, model identifiers, settings, dates, cost.

The report is a static file. It is not the web interface the brief rules out.

## 7. Command line and library

```
rebind new <archive-id | file.pdf>     create the working folder and book.toml
rebind read                            both readings, cached
rebind check                           reconcile, adjudicate, footnote and coverage checks
rebind build                           label, assemble, write EPUB and report
rebind run <archive-id | file.pdf>     all of the above
rebind review                          open the report; list the queue
rebind eval <test-set>                 score against reference pages
rebind engines                         list engines and what each needs
```

Each command is a thin wrapper over a library function that takes a working folder and returns a result object. A later job service calls the same functions. Settings that differ between a laptop and a server (where the cache lives, which engines are allowed, the spending cap) come from the environment, not from code.

A spending cap per book is enforced before any paid request: Rebind estimates the cost, prints it, and stops if it exceeds the cap in `book.toml`.

## 8. Technology and licence rules

- **Python 3.12 or later**, packaged with `uv`. One package, `rebind`, with subpackages for ingest, engines, reconcile, structure, epub, report and eval.
- **Libraries**: pypdfium2 (PDF), Pillow (images), lxml (XML), rapidfuzz (alignment), the `anthropic` SDK, `tesserocr`, `kraken`. EPUBCheck and Ace are called as separate programs.
- **Never imported**: ebooklib, PyMuPDF, the Standard Ebooks tools, any GPL or AGPL library (R§10.1). A test in CI fails the build if one appears among the dependencies.
- **Never shipped**: Datalab's model weights (Surya, Chandra, Marker's models), dots.ocr, Nanonets, MinerU (R§10.2). Marker may still be run locally as a comparison baseline.
- **Apple Vision** is allowed as a local-only engine and is excluded from any hosted mode.
- **Rebind's own licence**: Apache-2.0 recommended (section 14).
- Engines sit behind one interface: `read(page_image, settings) -> Reading`, plus a declaration of what the engine returns (boxes, confidence), what it costs, and whether pages leave the machine.

Proposed package layout:

```
src/rebind/
  cli.py
  workdir.py        the working folder, manifests, caching
  ingest/           archive.py, pdf.py
  pages.py          rotation, page classification, page map
  engines/          base.py, archive_hocr.py, tesseract.py, kraken.py, claude.py, ...
  reconcile/        align.py, classify.py, adjudicate.py, coverage.py
  structure/        labels.py, footnotes.py, hyphens.py, assemble.py
  model.py          the book model
  epub/             writer.py, nav.py, opf.py, css/
  report/
  eval/             normalise.py, metrics.py, references.py
tests/
```

The pilot's `readings.py` and `score.py` are the seed of `reconcile/align.py` and `eval/metrics.py`; they should be rewritten, not imported.

## 9. The test set

Thirteen books, about 20 checked pages each. Full table with sources and terms: R§7.2.

| Difficulty | Book and Archive identifier | Reference |
|---|---|---|
| Easy baseline | Chesterton, *St. Francis of Assisi*, 1923, `francisofassisi00chesuoft` | Wikisource |
| Plain devotional prose | à Kempis, *Imitation of Christ*, 1901, `ofimitationofchr1901thom` | Wikisource |
| Long plain prose | Liguori, *Glories of Mary*, 1852, `gloriesofmary00ligu` | Gutenberg 72411 |
| Dense footnotes | *Ante-Nicene Christian Library* vol. 3, 1867, `antenicenechrist03robe` | Wikisource |
| Footnotes side by side | Aquinas, *Summa Contra Gentiles* bk 1, 1924, `summacontragenti01thomuoft` | hand-keyed (4 pages exist) |
| A target book | Montfort, *True Devotion*, 1904, `treatiseontruede00grig` | hand-keyed |
| Two columns with footnotes | Augustine, *On the Trinity*, 1887, `aselectlibrary03unknuoft` | CCEL XML, fetched at test time |
| Long s | Hume, *Dialogues*, 1779, `dialoguesreligio00humeuoft` | Wikisource |
| Long s and a poor scan | Voltaire, *Letters*, 1733, `lettersconcerni01conggoog` | Wikisource |
| Long s, Greek and Hebrew | Epictetus, 1759, `allworksofepicte00epic` | Wikisource |
| Plates and captions | Baring-Gould, *Lives of the Saints* vol. 1, 1897, `livesofsaints01bari` | Gutenberg 46947 |
| Two-column Scripture | Douay-Rheims, 1914, `holybibletransla00balt` | Gutenberg 1581, words only |
| Latin | Clementine Vulgate, 1914, `bibliasacravulga00helzuoft` | words only |

Rules for the set:

- Confirm each pairing from the scanned title page before trusting it.
- Use only Wikisource pages marked proofread or validated.
- Wikisource writes s for ſ, so the long-s books test words, and a small hand-keyed set (the pilot's four 1757 pages to start) tests letterforms.
- Fetch references when the tests run. Do not commit CCEL or Wikisource text to the repository; commit the list of pages and the fetch script.
- Include pages that are easy to get wrong on purpose: blank pages, plates, pages of Latin quotation, pages of names and numbers, a page with a known misprint.
- Add two or three obscure books that are unlikely to be in any model's training data, to test whether the pilot's results depended on famous texts.

## 10. How quality is measured

Per page and per book, reported separately and never folded into one score (R§7.3):

1. **Word and character error** under three stated normalisations, with the median, the 95th percentile and the worst pages.
2. **Omissions**: reference words with no counterpart, per 10,000.
3. **Unsupported insertions**: output words with no counterpart, per 10,000, after running heads are excluded.
4. **Moved blocks**: text that is right but in the wrong place.
5. **Wrong-but-real words**: dictionary words in the output that are not on the page, split into modernised spellings and inventions.
6. **Footnotes**: notes found, note text accuracy, attached to the right place, links working both ways.
7. **Headings and contents**: found, at the right level, every contents entry landing on its heading.
8. **Generated pass/fail tests** per page: this running head is absent, this sentence precedes that one, this line is a heading.
9. **The method's own numbers**, which no reference-free tool can otherwise know:
   - of the first reading's true errors, the share exposed by disagreement with the second reading;
   - of adjudicated differences, the share decided correctly;
   - review-queue items per page.

**Proposed gates.** These are starting targets, to be reset once Phase 0 shows what is achievable.

| Gate | Target |
|---|---|
| Any invented sentence or dropped line in the final text | none, on any test page |
| First-reading errors exposed by the second reading | at least 95% |
| Adjudicator correct on known differences | at least 98% |
| Word errors in the built book before human review, clean print | at most 5 per 10,000 words |
| The same, long-s and poor scans | at most 20 per 10,000 words |
| Footnotes present and linked both ways | all |
| Footnotes attached to the right marker | at least 99% |
| Review queue on clean print | at most 1 item per page |
| EPUBCheck errors and warnings | none |

**Reading devices.** Automated checks cannot see a page as a reader does. Each phase ends with a pass on the owner's e-ink reader through Calibre, and a look in Apple Books and Kindle Previewer, against a short written checklist: contents, a pop-up footnote and its way back, a page jump, a Latin phrase, a block quotation, the cover.

## 11. Cost per book

For 400 pages. Claude figures are estimates from documented prices and exclude thinking tokens, which Phase 0 will measure (R§9.1).

| Setup | First reading | Labelling and adjudication | Total |
|---|---|---|---|
| All local | $0 | $0 with local models, or rules only | $0, about 1 to 2 hours of laptop time |
| **Recommended default**: Haiku 5.5 reads in batch; Sonnet 5.6 labels and adjudicates | $0.18 | about $3.60 | **about $4** |
| Careful: Sonnet 5.6 reads in batch; Sonnet labels; Opus adjudicates | $3.60 | about $5 | about $9 |
| Mistral OCR 4.1 reads, for comparison | $1.60 | about $3.60 | about $5 |

The second reading is free in every row. If the Haiku reading proves as good through the API as it was in the pilot, labelling and adjudication can drop to Haiku as well and a book costs well under a dollar.

## 12. Phases

Sizes are rough and assume one person with an assistant.

### Phase 0: measure (about one week). Built first.

The purpose is to replace the pilot's ten pages with evidence strong enough to fix the defaults.

1. Repository skeleton: package layout, the engine interface, the reading format, the working folder, tests, the forbidden-licence check.
2. Archive ingest with caching and a polite client.
3. The scorer: normalisation profiles, word alignment, and metrics 1 to 5 of section 10.
4. Reference pages: a fetch script for Wikisource page text with status filtering; hand-keyed pages for the two target books; title-page confirmation for every pair.
5. Engine adapters: Archive hOCR, Tesseract, Kraken with both models, Apple Vision. With approval (section 14): Claude Haiku 5.5, Sonnet 5.6 and Opus 5.6 through the API, Mistral OCR 4.1, a Gemini Flash model, and three local models.
6. Run everything on the test pages. Record accuracy, cost including thinking tokens, and time.
7. Measure the method: exposure rate for each pairing of first and second reader; queue size after sorting; adjudicator accuracy, by planting known differences.
8. Write `docs/BAKEOFF.md` with the tables and the chosen defaults.

**Exit:** a default first reader, a second reader per kind of book, measured values for the gates in section 10, and a measured cost per book. If no pairing exposes 95% of errors, add a third reading and measure again before building further.

### Phase 1: a first complete book (about three weeks)

An Archive link or scanned PDF in; an EPUB and report out; for single-column prose with footnotes.

Build order: page preparation, the two readings, reconcile, adjudicate, coverage check, line labels by rule, footnote check, assembly, EPUB writer, report, corrections loop, then the model labeller for what rules leave open.

Test books: *Imitation of Christ*, *Glories of Mary*, *Ante-Nicene Christian Library* vol. 3 and the *Summa Contra Gentiles*.

**Exit:** all four build with no validation errors and meet the gates; the *Summa*'s side-by-side footnotes come out in the printed order; the owner has read one of them on the e-reader and the device checklist passes.

### Phase 2: hard layouts

Two columns. Long s and the Kraken path. Latin and mixed-language books. Margin notes. Verse and Scripture with verse numbers. Plates and captions. Tables. Each arrives with its test book from section 9 and its own gates.

### Phase 3: review tooling and more formats

A better review page (still a static file). Clean Markdown output. PDFs with a text layer treated as a reading. Folders of page images. Repair of a badly made EPUB by re-reading its source scan. A recipe for Kindle and Kobo files through Calibre.

### Phase 4: a service, if wanted

A job queue and storage around the library, then a website. It brings the hosting duties in R§10.6 and a decision about which engines may run on a server. Not started without a separate decision.

## 13. Risks

| Risk | Why it matters | What the plan does |
|---|---|---|
| Both readers make the same mistake | The method cannot see it | Measured first in Phase 0. Agreed text is sampled in every book. A third reading is the fallback. |
| The pilot flatters the models | Ten pages, famous texts, not through the API | Phase 0 uses 260 pages, the real APIs and obscure books. |
| A model changes a word plausibly | The worst error for this reader, and invisible | Real-word differences are always adjudicated. The model never sees the other reading. Wrong-but-real words are a tracked metric. |
| A page or line is skipped | Reported in the tools this replaces | Coverage check against inked lines; page-length comparison; footnote numbering. |
| Thinking tokens multiply the cost | Seen with Gemini: measured cost many times the list price | Measured in Phase 0. Batch pricing. A spending cap per book. The cheapest adequate model is the default. |
| Review queue too long on poor scans | A queue nobody reads protects nothing | Differences sorted by kind and ranked by risk. A page that cannot be settled is marked uncertain in the book's report instead of being guessed. |
| A layout Rebind does not understand | Silent garbage | Pages are classified; an unsupported layout stops the build for that section with a message. |
| A model is withdrawn, repriced or starts refusing | Gemini already refuses some public-domain pages | Engines are swappable, model identifiers are recorded, and a local path exists. |
| A licence problem surfaces after release | Datalab's output clause; AGPL libraries | Excluded from the start and enforced by a test. |
| Reference text does not match the scan | Scores would measure the edition, not the tool | References graded by tier; strict scores only on tier A; title pages confirmed. |
| E-readers render it differently | Kobo and Kindle each ignore parts of CSS | Conservative markup, the checklist, a device pass every phase. |
| A user's own in-copyright book is sent to a hosted model | Privacy and terms | A local-only mode. The command line says which pages will leave the machine and to whom before sending. |

## 14. Decisions for the owner

Each has a recommendation. None blocks reading the plan; the first two block Phase 0's paid and large-download steps only.

1. **Paid API calls for Phase 0.** Recommended: approve up to $60, covering Claude Haiku 5.5, Sonnet 5.6 and Opus 5.6, Mistral OCR 4.1 and one Gemini Flash model on about 260 pages, plus adjudication trials. The expected spend is $30 to $50. It needs API keys for Anthropic, Mistral and Google. Some Claude plans include API credits that could cover the Anthropic share (R§9.1).
2. **Model downloads over 1 GB.** Recommended: approve PaddleOCR-VL-1.8 (1.9 GB), LightOnOCR-3-1B (2.0 GB) and Granite Docling V2 (3.2 GB), about 7 GB in all, so that an offline mode can be judged.
3. **Is sending page images to a hosted model acceptable as the default?** Recommended: yes for public-domain books, with local-only as an option that is always available.
4. **Rebind's licence.** Recommended: Apache-2.0, chosen before the repository is made public.
5. **Datalab's models.** Recommended: keep them out of Rebind and use Marker only as a local comparison.
6. **Editorial defaults.** Recommended: write s for ſ by default with a per-book switch to keep it; keep æ and œ; always decompose ﬁ and ﬂ; never correct a printer's error, and list suspected ones in the report.
7. **Footnote placement.** Recommended: at the end of each chapter, shown as pop-ups where the reader supports them.
8. **`dc:date`.** The specification gives this field to the ebook's own publication date, and Standard Ebooks follows that. Calibre shows the field as "Published" and sorts by it, so following the specification makes every book in the library read "Published: 2027". EPUBCheck accepts either. Recommended: a per-book setting that defaults to the original publication year, since the library is where these books live, with the build date always recorded in `dcterms:modified`. Say if you would rather follow the specification strictly (R§5, report 04 section 7).
9. **The User-Agent Rebind sends to the Internet Archive.** The Archive asks for a tool name and version and, for AI agents, the model name. Recommended: `rebind/<version>` with a project URL once the repository is public. The pilot sent a generic name.

## 15. What was done on this machine

For the record, since the brief set limits:

- Inside the repository's ignored folders: a Python environment of 1.0 GB (Kraken brings PyTorch; this is at the brief's download limit, as many packages), a Java runtime, EPUBCheck, Tesseract language files and two Kraken models, 0.4 GB together. Page images and engine outputs for 37 pages, 64 MB.
- Outside the repository: an earlier Marker run added about 100 MB of model files to the existing Hugging Face cache.
- No paid API was called. The Claude transcriptions in the pilot were made by subagents of the research session.
- No other repository, and nothing in the notes vault, was changed.
- The repository's visibility was not changed.
