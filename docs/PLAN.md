# Rebind: plan

How Rebind will be built. It rests on [`RESEARCH.md`](RESEARCH.md) ("R§3.2" points there), on the reports in [`research/`](research/README.md) and on the measurements in [`experiments/pilot/`](../experiments/pilot/README.md). The endpoints are in [`API.md`](API.md). Written on 31 December 2026, after the engines were tested through their real APIs. **Most of it is now built: [section 0](#0-where-it-stands-1-january-2027) says what works and where the build differs from the plan below.**

**To see what gets built and in what order, go to [section 12](#12-the-build-step-by-step).**

## 0. Where it stands (1 January 2027)

The library, the worker, the API and the command line work. Four books have been through them, and about 55 to 60 pages each of five more:

| Book | Kind | Words | Both readings agreed | Spent | Left to review |
|---|---|---|---|---|---|
| Chesterton, *St. Francis of Assisi*, 1923 | Plain modern prose, 200 images | 45,217 | 99.7% | $0.61 | 0 |
| Farmer, *Essay on the Learning of Shakespeare*, 1767 | Long s, footnotes, 70 images | 10,759 | 98.0% | $1.18 | 13 |
| Evans, *Bradwell: Ancient and Modern*, 1912 | Two columns, portraits, lists, worn type, 164 images | 101,865 | 99.1% | $4.93 | 194 |
| Aquinas, *Concerning Being and Essence*, tr. Leckie, 1937 | Numbered lists, long footnotes, Latin, 104 images | 24,914 | 99.5% | $0.45 | 9 |
| Britt, *Hymns of the Breviary and Missal*, 1922 | Latin and English verse side by side, 55 images | 13,426 | 98.4% | $0.97 | 29 |
| Dionysius, *Divine Names*, tr. Rolt, 1920 | Long footnotes that run over pages, 61 images | 17,639 | 99.3% | $0.52 | 17 |
| Teresa of Avila, *Interior Castle*, 1921 | Footnotes, long chapter titles, 42 images | 8,740 | 99.2% | $0.38 | 13 |
| *Catechism of the Council of Trent*, 1908 | Numbered questions, notes marked with signs, 42 images | 13,965 | 99.2% | $0.62 | 9 |
| Scupoli, *Spiritual Combat*, tr. Barns, 1909 | Footnotes in three languages, chapter summaries, 55 images | 11,821 | 99.3% | $0.45 | 29 |

The fourth is still in copyright in the United States, so it was a private test and none of its text is kept here. All nine pass EPUBCheck with no errors or warnings. Agreement between the readings is not the same as accuracy. Only the first book has been compared with a separate checked text: 0.14% of words differed.

**Proofreading by eye.** Random pages were read against the scans by a second model, which was not told where errors were likely. Each round used pages not read before:

| Round | Pages | Words | Wrong, missing or added words |
|---|---|---|---|
| 1. *St. Francis*, *Essay*, *Bradwell* | 3, 3, 6 | 773, 628, 4,092 | 0, 0, 5 |
| 2. *Bradwell* | 8 | 6,314 | 4 |
| 3. *Bradwell*, after the rules below | 8 | about 6,700 | 0, and one "æ" given as "ae" |
| 3. *St. Francis* and *Essay*, after the rules below | 2, 3 | 495, about 620 | 0 |
| 4. *Concerning Being and Essence*, as first built and then after its rules | 14, 12 | about 4,500, about 3,300 | 1, 1 (both a line-end hyphen wrongly kept, since fixed) |
| 5. Three unseen books, before any rule was changed for them | 24 | about 7,800 | one line of 3 words missing |
| 6. The same three, other pages, after the rules below | 18 | about 5,800 | 0 |
| 7. *Interior Castle*, unseen, with those rules already in place | 8 | about 2,360 | 0 |
| 8. The Trent catechism, unseen, same rules | 8 | about 3,450 | 1 |
| 9. All five, other pages, after the rules above | 22 | about 7,350 | 2 |

In round 3 the reading order was right on all 13 pages. Five punctuation marks were certainly wrong, at least three of them specks or stains in the paper read as print. None found in 6,700 words still allows a true rate of up to about 1 in 2,200. The same model family read the book and proofread it, so a mistake both make would not show.

**What a book nobody had prepared for showed.** The fourth book was run with no help, in under two minutes. Its words were right, but its structure was not: a numbered list became 21 false footnotes, a part title and two section titles were lost, a library's notice opened the book, and the translator and year were missed. Each was fixed by a general rule:

- Numbers that follow one another on a page with no raised mark are a list, not notes.
- A number alone over a title belongs to the title.
- A chapter with only a number over it takes its name in the menu from the printed contents.
- Notes numbered through the book keep their printed numbers, and the run corrects a misread figure (13 read as 18).
- Italics that run over the end of a line are kept. They used to stop there.
- Line-end hyphens in names are joined unless the book or a word list says otherwise. This also corrected ten words in the older books.

Still wrong: the level of an indented list entry is not shown, and italics sometimes take in the bracket or comma beside them.

**Three more unseen books.** They were run with the rules frozen (only a crash on reading part of a book was mended), and 24 random pages were proofread before anything else was touched. Again the words were right and the structure was not. The hymnal had 14 stanzas turned into footnotes on 5 pages, and every chapter opening read in the *Spiritual Combat* was wrong. The rules that came out of it:

- A raised number at the head of a stanza is not a footnote. Nor is "25." at the head of a paragraph where the notes have raised marks, nor a numbered remark in type as large as the text.
- "(1)", "(2)" inside a note are its points, not new notes.
- Where a chapter begins halfway down a page, each note at the foot goes to the chapter that has its mark. Before, marks at the end of a chapter lost their notes.
- The last check had turned the ends of long notes into text. It can no longer do that to a note that runs over a page or whose mark is in the text.
- Verse printed beside its translation takes its stanza breaks from the side where they are plain.
- Italics under a chapter's title are a summary with a place of its own.

| Certain faults in round 6 | Words | Accents, signs, stanza numbers | Notes | Italics | Structure |
|---|---|---|---|---|---|
| Hymnal, 6 pages | 0 | 11 | 2 | 0 | 5 |
| Dionysius, 6 pages | 0 | 1 | 0 | 2 | 0 |
| Spiritual Combat, 6 pages | 0 | 1 | 0 | 0 | 0 |

The faults of notes and structure in that table have since been mended, but no fresh pages have been read since. Still wrong: the tiny stanza numbers are often misread or unread, and a few accents and ligatures are lost ("undefilèd", "cœlestium").

**The fifth unseen book, with those rules in place.** The *Interior Castle* had no fault of headings, paragraphs or order on the 8 pages read. What it got wrong was small: one note mark lost and the next one numbered wrongly, and six titles in italics marked with asterisks instead. Both have been mended since. Where a page's notes and marks do not pair up, Sonnet is now shown that page in two larger halves and asked only which words each mark follows. The answer is used if it places every note in order. It mended all five such pages in this book, for about one or two cents a page.

**The sixth unseen book.** In the Trent catechism 11 of the 13 question headings on the pages read were taken for paragraphs, and a note marked ‖ ran into the one before it. The wrong word was "do" for "de", in broken type in a note, and is still there. Now a word that comes back with rising numbers and a space above it ("Question XX.", "Question XXI.") is taken for what it is, a run of headings: all of the book's questions are found. The same rule changed no heading in the older books.

**Other pages of all five.** Nothing was missing on 22 pages that nobody had read, and every note was there and linked. The two wrong words were "San-born" for "Sanborn" and "or" for "for", where the first letter is damaged; both have been mended since. The other faults were mostly of four kinds, and have been mended since: numbers of notes put into the text a second time and one running head left in a sentence (both came from the settling step, where the first reader had been right); æ and œ split on some pages of the hymnal and not on others; two lines of verse not joined to their last word; and titles in notes that lost their italics. The last check listed none of these for a person, so the target of nine faults in ten flagged is not met.

**Rebind settles its own doubts.** The reader of the book is not handed a list to work through. Three reviews of the code, the books and the spending found these faults, mended since: an older spelling (undefilèd, antient) could be tidied by a rule without anyone being asked; the judge could turn good words into broken ones (or for for, communieating); a page of text taken for a picture was lost on the first run; and the translator stood as the author in two books, which the book's own first pages now correct. A stanza number too small to read is left out. Still open: lists and tables that are half type and half picture, and two columns read across, mostly in Bradwell. Accuracy on fresh pages, 2 wrong words in 7,350, is a small sample: the true rate may be anywhere from 1 in 1,000 to 1 in 30,000.

**The last check.** Every finished page is now compared with its scan by Haiku, which may only report faults. It costs about $0.50 for 400 pages. A fault is mended only with a second witness: for the layout, a printed line that begins at the very words it names; for a word or italics, Sonnet looking at that strip. Mended pages are checked again, and a mend that did not help is taken back. The rest goes to review.

- On 45 pages with a fault put in on purpose it reported 36: all 20 with missing, wrong or misplaced words, and 16 of the 25 with a fault of layout or italics. On 56 pages left alone it spoke of 5.
- It mended 56 places in *Bradwell*, mostly verse and list entries run together, and restored the book's last page: a poem that had been left out because the page also holds a drawing. It mended 5 in Aquinas and 2 in the *Essay*, one of them a wrong word ("Te" for "Ye"). In *St. Francis* it found nothing.
- It took two of the printer's own mistakes for ours ("occasion of the occasion"). Sonnet refused to change them, which is why one witness is not enough.

**Looking at the page.** Until now no step of the layout saw the page: rules worked from measurements, and a model was sent the text of the lines they left open. Now Haiku is shown each page once with its lines numbered, and says which run of lines is a paragraph, heading, stanza, list entry, table or note (`structure/look.py`). It returns numbers and kinds only, so it cannot change a word, and an answer that leaves out a line is refused. The old question is gone.

- What was seen decides between text, heading, verse, list and dedication. The rules keep running heads, page numbers, notes, clear paragraph breaks and how a page follows the one before, because there they were right and the model was not.
- A list or a table is one thing: all of it text, or all of it a picture.
- It was tried on 250 pages of seven books and changed 21. The changes were compared by eye in the output, and the doubtful ones with the scan. The first six books were used to write the rules for putting the two together. On the seventh, 51 pages of the 1759 *Essay*, it changed one page, for the better; one fault seen there on the first try led to one more rule.
- It costs about $0.35 for 400 pages, less on the books tried than the question it replaces. Of *Bradwell* only three pages have been looked at in the final form, so its other lists are as they were.
- `tools/compare_books.py` keeps the layout of every book in `work/` and shows each block that a change to the rules alters.

**Layout.** All 135 text pages of *Bradwell* were labelled line by line by a model to make an answer key. Line faults fell from 3,119 to 676 of 15,955. The rules were written with that key in view, so a new book will do worse. What is left is mostly list entries taken for prose (about 240 lines), verse (85), and amounts lists shown as pictures.

**Cost.** The amounts spent include tests, repeats and mistakes since fixed. The three unseen books cost $2.45 to $4.20 for 400 pages on their first run. From a fresh start the first three would now cost about $0.30, $0.70 and $2.50 to $3. Those are worked out from the number of questions now asked, not from fresh runs. *Bradwell* reached its cap with only 3 batches of headings and verse checked, so the rest were told apart by rules alone.

**Where the build differs from the plan below**

- **Checker for modern print.** Kraken with PP-OCRv6 took 10 seconds or more a page. On a Mac the checker is now Apple's own recogniser (about 0.1 seconds a page), and elsewhere RapidOCR (about 2 seconds). Kraken is used only for old print with the long s.
- **A third reading.** Where the fast checker agrees with less than 97.5% of a page, RapidOCR reads it too. A word that either checker saw counts as agreed.
- **Finishing for free.** `"free": true` builds a book from what has already been paid for, with no paid call. Open doubts go to review.
- **Worn type.** In modern print, when the judge reads a broken letter literally ("mcors" for "moors"), the real word is kept and the place is listed for review. Names are always put to the judge.
- **The judge may not delete.** It used to drop real words when a strip was hard to read. Now the words stay and the place is listed for review. Words that only one reading has are not added if they are already in the book close by.
- **No questions about text the book leaves out.** Running heads, page numbers, catchwords and contents pages are labelled first and not paid for.
- **The printer's own misprints** ("hestitate") are no longer settled by a rule. The judge looks, and if it reads a word nobody knows, a person is asked.
- **Bold type, captions, lists and gutters** are found by measurement, at no cost.
- **Passages, not lines.** Verse and lists are recognised from several lines together. Where a picture is set across two columns, the order is the one whose sentences run on.
- **Pictures** are cut out one by one, with their own captions, and shown at their printed size. Pages printed sideways are turned upright. Two lists side by side in one column stay a picture, so that names are not read across.
- **Words from elsewhere on the page.** Lettering in a picture or a caption that only the checker saw is no longer put into a sentence. It is listed for review.
- **Review order.** Changed words and unreadable marks come first, structure last. A careful reading already paid for is used to question the text, at no cost.
- **Contents.** The contents page shows chapters only when there are more than 60 headings. The reading app's own menu has them all.
- **The judge's remarks.** An answer that is a comment, a scrap or a whole line is thrown away, and the place goes to review.
- **The judge runs at medium effort.** It gave the same answer as high effort on 59 of 60 places.
- **Two columns and pictures among the text** came forward from step 7. Tables still go in as pictures of the page.

| Step | State |
|---|---|
| 0, 1, 2, 4 | Built. The two footnote test books named in step 2 have not been run, and nobody has yet read a book on an e-reader. |
| 3 | Built. Corrections go in through the API or a file. There is no page for it. |
| 5 | Built: PDF, folder, ZIP. Kindle and Kobo files are made, but have not been opened on a device. |
| 6 | Not started. It needs about $60 and a decision. |
| 7 | Old print, two columns and pictures are done. Latin, margin notes, Scripture and tables have not been tested. |
| 8 | Internet Archive only. |
| 9 | Not started. |

## 1. Summary

You give Rebind a scanned book. It gives back a finished ebook and tells you how far to trust it.

- **In:** an Internet Archive link, a PDF, or a folder or ZIP of page images. Then library links (IIIF) and direct PDF links.
- **Out:** an EPUB with a cover, title page, contents, chapters, linked footnotes, pictures and printed page numbers; Kindle and Kobo files made from it; and a report.
- **Method.** Every page is read twice, by readers that fail in different ways. Claude Haiku reads the words. A conventional OCR engine reads them again and says where each one sits. Where they differ, Claude Sonnet chooses from the picture of that line. What is still unsure goes on a short list for you.
- **Structure.** Position, size and repetition say what each line is: body, heading, footnote, running head. A model then looks at the page and decides between text, heading, verse and list.
- **Rule above all others.** No model ever retypes or tidies the text.
- **Shape.** A Python library, a worker that runs books, an HTTP API over it, and a small command line. A web page comes later and talks only to the API.
- **Cost:** well under $1 for a clean modern book of 400 pages, and up to about $7 for a worn or crowded one (section 11).

## 2. What Rebind is, and is not

**It is** a fidelity-first converter for public-domain and user-owned books: Internet Archive items, scanned PDFs and sets of page images. Its promise is that the words in the EPUB are the words on the page, and that it tells you where it is unsure.

**It is not** a general PDF converter, a proofreading app, or an OCR engine. It uses other people's engines and will swap them as they change. It does not correct the author, the translator or the printer. It refuses copy-protected files and does not handle comics or fixed-layout books.

**Is something else already good enough?** No. pdf-craft is the nearest popular tool and it cannot run its OCR locally on a Mac, has no second reading, joins words across dashes without checking, discards printed page numbers and leaves footnote linking off by default (R§6). Marker, MinerU, olmOCR and Docling either do not produce EPUB or have recorded cases of invented, altered or dropped text. The gap Rebind fills is the part between OCR and packaging: showing that the words are the source's words, and assembling a whole book with its notes, contents and page numbers intact.

## 3. What the tests settled

| Question | Answer | Evidence |
|---|---|---|
| Who reads? | **Claude Haiku 5.5.** Default effort on modern print, **high effort on old print**, thinking never switched off. | No misread word on 2,688 modern words. On 1,212 old words, 0.2% to 1.3% error at high effort and up to 4.5% at default. With thinking off it dropped most of a page without a sign. |
| Is a second reading worth it? | **Yes.** | On the old pages Kraken flagged every word Haiku misread, in six runs. |
| Which second reader? | **Kraken** by default, with one model for old print and one for modern. **Google Cloud Vision** as a fast option for modern print. | Vision takes a second a page against Kraken's ten or so, but reads the long s as `f`. |
| Who settles? | **Claude Sonnet 5.6 at high effort.** | 51 of 51 cases, against 49 at default effort. Haiku got 26. |
| Is Mistral better? | **No.** | Mistral OCR read 62 of 170 long-s words with an `f`. Its best general model, 5 Flash, is close to Haiku but returned nothing for dense Latin pages. |
| Is there a spare from another maker? | **GPT-6.2 Sol**, as accurate as Sonnet, at about $9 a book. | Same pages. |
| Does it work offline? | On clean modern print: LightOnOCR and Kraken. | It writes `s` for the long s and corrects misprints. |

These rest on sixteen checked pages from four books. Step 6 repeats them on about 260. Punctuation, italics and structure have not been scored at all.

Kept from the first version of this plan: engines are replaceable; readings are independent and never shown each other; words are flagged, not lines; agreement is strong evidence and not proof; a model may label lines but not rewrite them; Internet Archive text made by ABBYY is a good free second reading for older scans (R§1.2).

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
    S[Source: link, PDF or page images] --> I[1 Ingest]
    I --> P[2 Page images and page map]
    P --> A[3a First reading: Claude Haiku]
    P --> B[3b Second reading: Kraken or Cloud Vision, with word boxes]
    A --> R[4 Reconcile: align, sort differences by kind]
    B --> R
    R --> J[5 Settle: Claude Sonnet chooses from the image]
    J --> C[6 Coverage and footnote checks]
    C --> L[7 Label lines: rules, then a model for judgement calls]
    L --> M[8 Assemble the book model]
    X[Corrections file] --> M
    M --> E[9 Draw the cover, write the EPUB, validate]
    M --> Q[10 Quality report and review queue]
    Q -.human edits.-> X
```

The library does all of this and knows nothing about HTTP. Around it:

```
command line ─┐
              ├─ HTTP API ── jobs table (SQLite) ── worker process ── rebind library ── book folder
web page ─────┘   (later)
```

- **The API process** answers requests and never reads a page. **The worker is a separate process**, so a crash on a huge PDF costs one job and not the service (report 12).
- **No queue library.** One worker loop over a jobs table, behind a narrow interface that a library can fill later (report 09). It survives a restart, because every finished stage is on disk.
- **The book folder is the truth.** The database holds only the list of books, job state and money spent. It could be rebuilt from the folders.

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
  events.jsonl            numbered progress events
  cover/                  cover.toml, cover.jpg
  out/<slug>.epub
  out/report.html, out/report.json
```

Each stage writes a small manifest with a hash of its inputs and settings. A stage is skipped when its manifest still matches. `book.toml`, `cover.toml` and `corrections.tsv` are the only files a person edits. Every raw reply from a paid engine is kept, so nothing is ever paid for twice.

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
  "support": ["claude-haiku-5-5", "kraken-catmus"], "status": "agreed" }
```

`status` is one of `agreed`, `format-only`, `rule`, `adjudicated`, `single-reading`, `human`. The report's headline figures are counts of these.

### 5.4 The corrections file

One tab-separated row per override. Each is tied to a page and a position, so it still applies after the page is read again by another engine.

```
page  box                    action      was         now          note
120   1310,2204,1466,2240    text        aeternum    aeviternum   checked against scan
84    402,310,1290,356       label       body        heading:2    chapter title missed
85    -                      join        break       join         sentence runs on
12    -                      split       join        break        new paragraph
-     -                      metadata    author      -            title page names none
```

Actions: `text`, `label` (with a heading level), `join`, `split`, `hyphen`, `metadata`. The first version of this plan could correct words only.

## 6. The stages

### 6.1 Take in the book

| Input | Build step | Notes |
|---|---|---|
| Internet Archive item, by link or identifier | 1 | Catalogue record, page images, and the Archive's own text when ABBYY made it. Slow and polite, cached (R§10.5). |
| PDF file; folder, ZIP or CBZ of images | 1 and 5 | Rendered at the scan's own resolution. Image order is shown before anything is spent. |
| IIIF manifest; links to MDZ and Bodleian viewers | 8 | One adapter for many libraries. |
| Direct PDF link | 8 | After the network guards in report 10. |
| Google Books, HathiTrust, Gallica, e-rara, British Library, any other web page | never fetched | Rebind says so and asks for the PDF. |

- **Details of the book.** Title, author, date and language come from the title page as read, set beside the catalogue record when there is one. The catalogue is wrong often enough to matter (R§7.1). Without a record, the details wait for you to confirm.
- **A text layer in a PDF** is one more reading and never the truth. A page that was made by software and never scanned needs no OCR: its text is used directly.
- **Refuse** copy-protected and password-protected files with a clear message.
- Rights statements are stored with the book.

### 6.2 Page preparation

- Detect and fix rotation. Keep greyscale for the model reading; binarise only for conventional engines that want it (report 05).
- Classify each page: text, blank, plate, title, contents, index. Blank and plate pages are where models invent text (R§2.2, R§6), so they are not sent for transcription. A plate becomes a figure.
- **Old or modern print.** Read a few sample pages first at high effort. If the reader writes a long s, the book is old: Haiku at high effort, Kraken with CATMuS-Print. The date is a second signal. When unsure, treat it as old, which works for both.
- Build the page map: leaf number to printed page number, from the Archive's file when present, otherwise from the page-number lines found in stage 7.

### 6.3 First reading: Claude Haiku

- One full-size page image per request, up to 2,576 pixels on the long side, with a fixed prompt: line by line exactly as printed, hyphens kept, nothing corrected or completed, `[?]` for the unreadable, note numbers marked, columns in order, margin notes last. The pilot's prompt is the starting point. The sentence about the long s is sent only for old print, because one model wrote ſ on modern pages when it was mentioned.
- Keeping the printed line breaks is deliberate: it lets the two readings be lined up and lets the coverage check work line by line.
- **A reply that stops early is a failure**, even with text in it. So is a page far shorter than the second reading. Both are read again by Sonnet, then queued.
- **Hard pages go to Sonnet:** dense columns, or a page where the two readings differ more than a set amount.
- The reader never sees another reading of the page.
- The Batch API halves the price when a few hours' wait is fine.
- The exact model and settings are stored with every reading.

### 6.4 Second reading: a conventional engine

| Situation | Second reader |
|---|---|
| Archive item with ABBYY text (most scans made before 2021), modern print | The Archive's own text with its positions. Free and already there. |
| Old print with the long s | Kraken with CATMuS-Print |
| Anything else (**changed**, see section 0) | Kraken with PP-OCRv6, on the machine; or Google Cloud Vision when speed matters and pages may leave the machine |

It does two jobs: it catches misread words, and **its word boxes are the only source of layout**. That is why it is in the first step of the build and is never optional.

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

**Adjudicate.** Cut the line out of the page image at full resolution. Show it to Claude Sonnet at high effort, with the candidate readings in random order and unlabelled, and ask which is printed: the first, the second, or neither. The answer is a fixed choice, not text. Where a third conventional reading exists, use it first: if it sides with one candidate, accept that without a model call. "Neither" goes to the review queue, and so does an answer that cannot be read. Haiku is never the judge: shown `cafe` and `case` beside a printed `caſe`, it chose the `f` in 22 of 30 cases.

**Audit what agreed.** Draw a random sample of agreed lines for the same adjudication. The report states how many were sampled and how many were wrong, which gives an honest estimate of what two agreeing readers both missed. This matters most for old print: in the pilot Kraken and five models all misread one italic letter the same way.

### 6.6 Label lines

Every line gets one label: body, heading (with level), running head, page number, footnote, margin note, block quotation, verse, caption, table, signature mark, catchword, contents entry.

- **Rules first.** Running heads and page numbers repeat in the same band across pages. Footnotes sit at the foot in smaller type, often under a rule or a gap. Signature marks and catchwords sit alone on the last line. Headings are centred, spaced or in capitals, with space around them.
- **A model that sees the page.** It is given the scan and the numbered lines, and returns runs of line numbers with a kind, through a fixed schema, so it cannot change a word. An answer that does not cover every line once is refused, and the rules stand.
- **Guards on the labels.** Nothing is dropped as a running head unless it also repeats. Nothing is a footnote unless it is in the foot zone. A label the rules contradict goes to the review queue.
- **What is removed.** Running heads, page numbers, signature marks and catchwords leave the text. Page numbers live on as invisible markers. Every removed line is listed on the structure page.
- **What Rebind does not understand** goes in as a picture cut from the page and is listed in the report. A table is never squeezed into prose. Until step 7 this covers tables and margin notes; two-column books are refused with a message, and verse keeps its printed lines.

### 6.7 Footnote and coverage checks

- Per page: markers in the body and numbers on the notes match one to one; numbers rise without gaps from the previous page or restart at 1 in a consistent way; notes that share a printed line are ordered along the row. A page that fails is queued with the reason.
- A note that runs on to the next page is joined to its start.
- **No gaps.** A page that could not be read stops the book from being marked complete. It is never skipped quietly.
- Coverage: every inked line the conventional engine found is accounted for, as output text or as something labelled and deliberately left out. Page length is compared between readings, and a repeated-phrase run at the end of a page fails it (report 06, section 2.6).

### 6.8 Assemble the book

- **Paragraphs.** Join lines. Join across a page break when the page ends without closing punctuation and the next begins without indent.
- **Hyphens.** For a word broken at a line end, look in the whole book: if the joined form occurs elsewhere, join; if the hyphenated form occurs within a line elsewhere, keep the hyphen; otherwise fall back to a word list. Record each decision. List the undecided in the report.
- **Footnotes.** Attach each note to its marker. Collect notes at the end of their chapter.
- **Headings and contents.** Build the heading tree. Compare it with the printed contents page: titles and page numbers there should match headings found. Differences are queued.
- **Front and back matter.** Title page, dedication, preface, contents, index, each marked for the EPUB's landmarks.
- **Language.** Tag runs of Latin, Greek and Hebrew.
- **Editorial policy** from `book.toml` is applied here and only here: ſ, æ and œ, typographic ligatures, quotation marks.
- **Corrections** are applied by position, words before joins and joins before headings.
- **Checks after assembly**, because joining can break what was right before: a number alone inside a paragraph, a running head inside body text, a join across pages that does not read on, a chapter with no text, a note with no marker.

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

**The cover** (report 11). A typographic cover in one house style, drawn by Typst from title, author and year, 1600×2560. Long titles are cut at a natural break and the full title stays inside. The scan's own title page or binding can be chosen instead. No AI pictures. The separate cover page is left out of the Kindle file, where it would show twice.

### 6.10 The quality report

An HTML file and the same data as JSON.

- **Headline.** Words in the book. Share confirmed by two independent readings. Share settled by rule, by adjudication, by a human. Words resting on one reading. Items awaiting review.
- **Review queue**, ranked by risk: possible inventions and omissions first, then real-word disagreements, then numbers and names. Each item shows the line image and the candidates, and can be settled through the API or by pasting a row into the corrections file.
- **Audit result** for agreed text.
- **Structure page.** The outline beside the printed contents; every line Rebind removed; every paragraph joined across a page break; each page with its lines tinted by label; footnote numbering; hyphen decisions; pages classed as blank or plate. Each item can be corrected.
- **Flags by kind.** Too many of one kind is reported as a fault in Rebind, not as work for the reader.
- **Validation.** EPUBCheck and Ace output.
- **Provenance.** Engines, model identifiers, settings, dates, cost.

The book is always built, with doubtful words in it, so there is something to read before the review is done. The report is a static file; the same items come from the API.

## 7. API and command line

The API is specified in [`API.md`](API.md). In short: create a book, confirm its details and cost, run it, watch it, review it, rebuild it, download it.

```
rebind add <link | file | folder>    create a book; shows details, page order and estimated cost
rebind run <book>                    every stage, through to the EPUB and report
rebind status [<book>]
rebind review <book>                 open the report; list what is open
rebind build <book>                  rebuild after corrections; no paid calls unless a page changed
rebind eval <test-set>               score against checked pages
rebind serve                         start the API and the worker
```

The command line calls the API when it is running and the library directly when it is not.

### 7.1 Rules for paid and unreliable services

Learned from an earlier service (report 12):

1. **A cap per book**, checked before every paid call. At the cap the book pauses, with its work kept.
2. **"Out of credit" is not "slow down".** It is never retried, pauses every book on that provider, and says the account is the problem.
3. **One limiter per provider** for the whole worker. It honours the wait the server asks for, and everyone waits together.
4. **Retry the call, never the book.** Saved replies are never paid for again.
5. **Exact model names only**, with model, settings and price in one table. Changing a model means scoring it first.
6. **No silent swap to another maker.** If Claude is unavailable the book waits. Another reader is a choice, because it changes what the reading is.
7. **One contract test per engine:** a known page, checked for text, positions and nothing missing.
8. **One summary per book:** time per stage, tokens, money, pages, flags by kind, corrections by kind.

## 8. Technology and licence rules

- **Python 3.13** with `uv`, `ruff`, `pytest` and `ty`.
- **API:** FastAPI pinned to one version, served by Uvicorn. SQLite in WAL mode through SQLAlchemy (sync) and Alembic, with PostgreSQL possible later by changing the address (report 08).
- **Library:** pypdfium2, Pillow, lxml, rapidfuzz, `anthropic`, `kraken`, `typst`. EPUBCheck, Ace and Calibre run as separate programs. Local models run in llama.cpp's own server.
- **Never imported**: ebooklib, PyMuPDF, the Standard Ebooks tools, any GPL or AGPL library (R§10.1). A test fails the build if one appears.
- **Never shipped**: Datalab's model weights, dots.ocr, Nanonets, MinerU (R§10.2).
- **Rebind's own licence**: Apache-2.0 recommended (section 14).
- Engines sit behind one interface, `read(page_image, settings) -> Reading`, with a declaration of what it returns, what it costs and whether pages leave the machine.
- Stage functions take a book folder, settings and a small context (`progress`, `check_cancelled`, `charge`). They never import the API or the worker.

```
src/rebind/
  book.py           the book folder, manifests, caching
  ingest/           archive.py, pdf.py, images.py; later iiif.py, link.py
  pages.py          rotation, page kinds, old or modern, page map
  engines/          base.py, claude.py, kraken.py, archive_text.py, cloud_vision.py
  reconcile/        align.py, classify.py, settle.py, coverage.py
  structure/        labels.py, footnotes.py, hyphens.py, assemble.py, checks.py
  corrections.py
  cover/            template.typ, draw.py, fonts/
  epub/             writer.py, nav.py, opf.py, css/
  report/
  eval/             normalise.py, metrics.py, references.py
  jobs/             runner.py, worker.py, limits.py, ledger.py
  api/              app.py, models.py, routes/
  cli.py
tests/
```

The pilot's scripts are the seed of `reconcile` and `eval`. They are rewritten, not imported.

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
5. **Punctuation, capitals and italics**, which the pilot did not score.
6. **Wrong-but-real words**: dictionary words in the output that are not on the page, split into modernised spellings and inventions.
7. **Footnotes**: notes found, note text accuracy, attached to the right place, links working both ways.
8. **Headings and contents**: found, at the right level, every contents entry landing on its heading.
9. **Generated pass/fail tests** per page: this running head is absent, this sentence precedes that one, this line is a heading.
10. **The method's own numbers**, which no reference-free tool can otherwise know:
   - of the first reading's true errors, the share exposed by disagreement with the second reading;
   - of adjudicated differences, the share decided correctly;
   - review-queue items per page.

**Proposed gates.** These are starting targets, to be reset once step 6 shows what is achievable.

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

**Reading devices.** Automated checks cannot see a page as a reader does. Steps 1, 5 and 7 each end with a pass on the owner's e-ink reader through Calibre, and a look in Apple Books and Kindle Previewer, against a short written checklist: contents, a pop-up footnote and its way back, a page jump, a Latin phrase, a block quotation, the cover.

## 11. Cost and time per book

For 400 pages of ordinary length.

| Part | Modern print | Old print | Basis |
|---|---|---|---|
| Haiku reads | $0.41 | $0.62 | measured on the test pages |
| Second reading | $0 with Kraken or the Archive's text; $0.60 with Cloud Vision | $0 with Kraken | list price |
| Sonnet settles | $0.70 to $2.20 | $0.70 to $2.20 | 0.26 cents a case measured; 0.7 to 2 cases a page |
| Haiku looks at the layout of each page | about $0.35 | about $0.35 | measured on 250 pages |
| **Total** | **about $1.20 to $3.30** | **about $1.40 to $2.90** | |

Worked out again from the three real books (section 0), for 400 images: about $0.60 for clean modern prose, $4 for old print with the long s, and $6 to $7 for worn print in two columns.

- Settling is the largest and least certain part. Step 6 measures it. A third free reading, where there is one, settles some cases without a paid call.
- Dense pages cost more: the two Latin pages came to half a cent each.
- The careful setting, Sonnet reading every page, adds about $5.50.
- **Time** is estimated, not measured: Kraken's ten seconds or so a page makes about 70 minutes the floor on one laptop; with Cloud Vision or the Archive's text a book should take well under half an hour.

## 12. The build, step by step

Each step ends with something you can use and a test that says it is finished. A step does not start until the one before it passes, except step 6, which runs beside steps 2 to 5.

### Step 0. Foundations

Repository skeleton, the book folder with its manifests, the engine interface, the price table and spending cap, automatic checks, the forbidden-licence test.

**Done when** a made-up stage runs, is skipped when nothing changed, and runs again when a setting changes.

### Step 1. One real book, link to EPUB

Chesterton's *St. Francis of Assisi* (1923), `francisofassisi00chesuoft`: plain modern prose with a checked text to compare against. From the command line only.

Build order: Archive ingest; page kinds; Haiku reading; Kraken reading; line the two up; labels by rule; paragraphs, hyphens and chapters; the EPUB; the cover. Differences are counted and listed, and Haiku's word is used. Unread, cut-off and missing lines already stop the build.

**Done when** the EPUB passes EPUBCheck and Ace, every page is accounted for, chapters match the printed contents, and **you have opened it on your e-reader and said what feels wrong**. This is the earliest honest look at the riskiest part, the structure.

### Step 2. Trust: settling and checks

Sorting differences by kind, Sonnet settling, the audit of agreed text, coverage and footnote checks, checks after assembly. Test books: *Ante-Nicene Christian Library* vol. 3 for dense footnotes, *Summa Contra Gentiles* for footnotes side by side.

**Done when** both books build, every footnote links both ways, and planted errors (a dropped line, a swapped word, a lost note) are all caught.

### Step 3. Review and corrections

The report with doubtful words and the structure page, and the corrections file with all its actions.

**Done when** a wrong heading, a wrong join and a wrong word can each be corrected, survive a rebuild and survive a new reading, and the rebuild makes no paid call.

### Step 4. The API and the worker

Everything in [`API.md`](API.md): jobs table, worker, limits, ledger, events, review and download. The command line moves on to it.

**Done when** the worker can be killed in the middle of any stage and the book still finishes without paying twice; a full account pauses the book with the right message; two books at once stay within one provider's limit.

### Step 5. Your own scans, and other formats

PDF files, folders, ZIP and CBZ. Details confirmed from the title page. Kindle and Kobo files through Calibre.

**Done when** a PDF with no catalogue record becomes a finished book, and the files open properly in Kindle Previewer, Apple Books and on a Kobo.

### Step 6. Measure (beside steps 2 to 5)

The scorer and about 260 checked pages from the books in section 9, through the paid APIs. It fixes the effort settings, the second reader for each kind of book, when Sonnet re-reads a page, how many cases need settling, and the real cost.

**Done when** `docs/MEASURED.md` holds the tables and the targets in section 10 are met or reset with a reason. If the second reading exposes fewer than 95% of errors, add a third and measure again.

### Step 7. Hard books

In this order, each with its test book: old print with the long s; Latin and mixed languages; two columns; margin notes; verse and Scripture; plates and captions; tables.

### Step 8. More ways in

IIIF, the two library viewers, direct PDF links with the network guards. Then Wellcome and the Library of Congress. DjVu and phone photos last.

### Step 9. The web page

A page for adding a book, watching it and reviewing it. It uses only the API. Hosting it for other people needs accounts, stronger limits and the duties in R§10.6, and is a separate decision.

## 13. Risks

| Risk | Why it matters | What the plan does |
|---|---|---|
| Both readers make the same mistake | The method cannot see it | Measured in step 6. Agreed text is sampled in every book. A third reading is the fallback. |
| The pilot flatters the models | It already did once: Haiku was worse on old print through the API than in the first test. Eighteen pages, mostly clean | Step 6 uses 260 pages, poor scans and obscure books. |
| A model changes a word plausibly | The worst error for this reader, and invisible | Real-word differences are always adjudicated. The model never sees the other reading. Wrong-but-real words are a tracked metric. |
| A page or line is skipped | Reported in the tools this replaces | Coverage check against inked lines; page-length comparison; footnote numbering. |
| Thinking tokens multiply the cost | Seen with Gemini and with Mistral, where thinking used up the whole reply | Cut-off replies count as failures. Measured in step 6. Batch pricing. A spending cap per book. The cheapest adequate model is the default. |
| Review queue too long on poor scans | A queue nobody reads protects nothing | Differences sorted by kind and ranked by risk. A page that cannot be settled is marked uncertain in the book's report instead of being guessed. |
| A layout Rebind does not understand | Silent garbage | The region goes in as a picture and is listed; an unsupported book is refused with a message. |
| A model is withdrawn, repriced or starts refusing | Gemini already refuses some public-domain pages | Engines are swappable, model identifiers are recorded, and a local path exists. |
| A licence problem surfaces after release | Datalab's output clause; AGPL libraries | Excluded from the start and enforced by a test. |
| Reference text does not match the scan | Scores would measure the edition, not the tool | References graded by tier; strict scores only on tier A; title pages confirmed. |
| E-readers render it differently | Kobo and Kindle each ignore parts of CSS | Conservative markup, the checklist, a device pass at steps 1, 5 and 7. |
| A user's own in-copyright book is sent to a hosted model | Privacy and terms | A local-only mode. The command line says which pages will leave the machine and to whom before sending. |
| The words are right and the book still reads badly | Structure has not been tested at all | Step 1 produces a whole book early, for a person to read. |
| A link points somewhere it should not | A server that fetches links can be used to reach private machines | Direct links wait for step 8 and its guards. |
| An account runs dry in the middle of a book | An earlier service lost a day to this | Section 7.1. |

## 14. Decisions for the owner

Settled so far: an API first and a web page later; several engines in one run; review stays in the flow; no AI pictures on covers.

**Needed before step 1**

1. **May pages of public-domain books go to Anthropic?** Recommended: yes. Your own in-copyright books ask each time, and offline mode is always there.
2. **A spending limit for steps 1 to 3.** Recommended: $20 in all, with a cap of $5 a book.

**Needed before step 6**

3. **The measurement budget.** Recommended: $60.
4. **A look at the answer keys.** They were checked by a Claude model judging Claude. An hour of a person's time on the pages in `experiments/pilot/unseen/truth/` would be worth more than any further test.

**Defaults that will be used unless you say otherwise**

5. Write s for ſ, with a switch per book to keep it. Keep æ and œ. Never correct a printer's error; list suspected ones.
6. Footnotes at the end of each chapter, shown as pop-ups where the reader allows it.
7. The book's date is the original year of publication, because that is what a library sorts by; the build date is recorded separately.
8. Google Cloud Vision is off until you ask for it. It needs a Google account of Rebind's own.
9. Apache-2.0 as the licence, before the repository is ever made public.
10. The name sent to the Internet Archive is `rebind/<version>`, with no personal details.

## 15. What has been done so far

- Research, a pilot on 18 pages, and this plan. No pipeline code.
- Paid calls for testing, on the owner's accounts and with approval: Mistral, Google, OpenAI and Anthropic, about $2 in all at list prices.
- On the machine: a Python environment, OCR models and page images, all in ignored folders inside the repository. No other repository was changed.
