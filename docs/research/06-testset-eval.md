# 06 — Evaluation set and scoring: scans, reference texts, metrics, tools

Research slice for Rebind (scanned public-domain books → reflowable EPUB 3). Checked on 31 December 2026.

Markers: **[O]** opened by me; **[S]** search snippet only; **[M]** from memory, unverified; **[A]** my analysis or recommendation. Full detail and every source URL are in Parts 1 and 2 below; the summary points to the section that holds them.

## Decision summary

### (1) Proposed test set

"Tier" says how far the reference can be trusted against that scan: **A** = transcribed page by page from this exact scan; **B** = same edition; **C** = same text, different printing; **D** = no reference.

| # | Title | Scan (Internet Archive identifier) | Year | What it exercises | Clean reference and where | Terms of the reference | Tier |
|---|---|---|---|---|---|---|---|
| 1 | *Ante-Nicene Christian Library*, vol. 3 | [`antenicenechrist03robe`](https://archive.org/details/antenicenechrist03robe) **[O]** | 1867 | Footnote-heavy patristic prose, single column | English Wikisource, [Index](https://en.wikisource.org/wiki/Index:Ante-Nicene_Christian_Library_Vol_3.djvu): 257 validated + 228 proofread of 504 pages **[O]** | Wikisource text CC BY-SA, work public domain **[M]** | A |
| 2 | Augustine, *On the Holy Trinity* (NPNF1 vol. 3) | [`aselectlibrary03unknuoft`](https://archive.org/details/aselectlibrary03unknuoft) **[O]** | 1887 | Two-column pages with footnotes | CCEL ThML XML, https://ccel.org/ccel/s/schaff/npnf103.xml: 2,776 inline notes, 508 page markers, marked "Proofed" **[O]** | "personal, educational, or non-profit"; permission needed to republish or use commercially — https://ccel.org/about/copyright.html **[O]** | B |
| 3 | Hume, *Dialogues Concerning Natural Religion* | [`dialoguesreligio00humeuoft`](https://archive.org/details/dialoguesreligio00humeuoft) **[O]** | 1779 | 18th-century type with long s | Wikisource [Index](https://en.wikisource.org/wiki/Index:Dialogues_Concerning_Natural_Religion_-_Hume_(1779).djvu): 213 proofread + 46 validated of 276 **[O]** | as row 1 | A |
| 4 | Voltaire, *Letters Concerning the English Nation* | [`lettersconcerni01conggoog`](https://archive.org/details/lettersconcerni01conggoog) **[O]** | 1733 | Poor Google scan **and** long s | Wikisource [Index](https://en.wikisource.org/wiki/Index:Lettersconcerni01conggoog.djvu): 224 proofread + 61 validated of 303 **[O]** | as row 1 | A |
| 5 | Epictetus, *All the Works*, tr. Carter | [`allworksofepicte00epic`](https://archive.org/details/allworksofepicte00epic) **[O]** | 1759 | Long s; footnotes containing Greek and Hebrew | Wikisource [Index](https://en.wikisource.org/wiki/Index:All_the_works_of_Epictetus_-_which_are_now_extant;_consisting_of_his_Discourses,_preserved_by_Arrian,_in_four_books,_the_Enchiridion,_and_fragments_(IA_allworksofepicte00epic).pdf): 497 proofread of 512 **[O]** | as row 1 | A |
| 6 | Thomas à Kempis, *Of the Imitation of Christ* | [`ofimitationofchr1901thom`](https://archive.org/details/ofimitationofchr1901thom) **[O]** | 1901 | Plain devotional prose; easy first win | Wikisource [Index](https://en.wikisource.org/wiki/Index:Imitation-of-christ-1901.djvu): 233 proofread + 55 validated of 298 **[O]** | as row 1 | A |
| 7 | Chesterton, *St. Francis of Assisi* | [`francisofassisi00chesuoft`](https://archive.org/details/francisofassisi00chesuoft) **[O]** | 1923 | Clean modern type: baseline that should be near-perfect | Wikisource [Index](https://en.wikisource.org/wiki/Index:St._Francis_of_Assisi_-_Chesterton.djvu): 160 proofread + 24 validated of 196 **[O]** | as row 1 | A |
| 8 | Liguori, *The Glories of Mary* | [`gloriesofmary00ligu`](https://archive.org/details/gloriesofmary00ligu) **[O]** | 1852 | Long plain-prose book, 300 ppi scan | Project Gutenberg [#72411](https://www.gutenberg.org/ebooks/72411), Distributed Proofreaders; title pages identical **[O]** | Project Gutenberg License; public domain in the USA **[O]** | B |
| 9 | Baring-Gould, *Lives of the Saints*, vol. 1 | [`livesofsaints01bari`](https://archive.org/details/livesofsaints01bari) **[O]** | 1897 | Plates and captions; footnotes; page numbers kept | Project Gutenberg [#46947](https://www.gutenberg.org/ebooks/46947) HTML: 89 images, 14 captions, 133 footnotes **[O]** | as row 8 | B |
| 10 | Douay-Rheims Bible (Challoner) | [`holybibletransla00balt`](https://archive.org/details/holybibletransla00balt) **[O]** | ©1914 | Two-column Scripture with verse numbers | Project Gutenberg [#1581](https://www.gutenberg.org/ebooks/1581) / [#8300](https://www.gutenberg.org/ebooks/8300); parts #1609, #1610, #1582 **[O]** | as row 8 | C |
| 11 | Clementine Vulgate (Hetzenauer) | [`bibliasacravulga00helzuoft`](https://archive.org/details/bibliasacravulga00helzuoft) **[O]** | 1914 | Latin; æ ligatures; superscript verse numbers | Clementine Text Project text; download via https://ebible.org/find/details.php?id=latVUC **[O]** (provenance of that copy unconfirmed) | "The text is in the public domain" — https://www.biblegateway.com/versions/Biblia-Sacra-Vulgata-VULGATE/ **[O]** | C |
| 12 | Newman, *Development of Christian Doctrine* | [`anessayondevelo04newmgoog`](https://archive.org/details/anessayondevelo04newmgoog) **[O]** | 1890 | Poor Google scan that has a Gutenberg text | Project Gutenberg [#35110](https://www.gutenberg.org/ebooks/35110), Distributed Proofreaders, sixth edition (scan is the seventh) **[O]** | as row 8 | C |
| 13 | Montfort, *True Devotion*, tr. Faber | [`treatiseontruede00grig`](https://archive.org/details/treatiseontruede00grig) **[O]** | 1904 | Plain single-column prose (the target book) | **None proofread.** Unproofed web text, https://ecatholic2000.com/montfort/true/devotion.shtml **[O]** | Site footer "all rights reserved" **[O]**; do not redistribute | C/D |
| 14 | Aquinas, *Summa Contra Gentiles* Bk 1 | [`summacontragenti01thomuoft`](https://archive.org/details/summacontragenti01thomuoft) **[O]** | 1924 | Footnotes set in several columns | **None found.** Hand-key 10–20 gold pages **[A]** | n/a | D |
| 15 | *Catholic Encyclopedia*, vol. 1 (optional) | [`catholicencyclop01herbuoft`](https://archive.org/details/catholicencyclop01herbuoft) | 1913 | Two-column reference pages | Wikisource [Index](https://en.wikisource.org/wiki/Index:Catholic_Encyclopedia,_volume_1.djvu): 567 proofread + 52 validated of 888; 205 not proofread **[O]** | as row 1 | A (partial) |
| 16 | *Five Minute Sermons*, vol. II (optional) | [`fiveminutesermon02unknuoft`](https://archive.org/details/fiveminutesermon02unknuoft) **[O]** | 1886 | Scan with two missing pages | Project Gutenberg #60267, which names this scan and keeps `{n}` page markers **[O]** | as row 8 | B (edited text) |

Start with rows 1, 2, 6, 8 and 3: they cover footnotes, two columns, plain prose and long s with the most trustworthy references. Details and further candidates: sections 1.2 and 1.3.

### (2) Recommended metrics

All are **[A]** recommendations; the sources behind them are in Part 2. "Reading profile" means NFKC, ſ→s, quotes/dashes/whitespace folded, soft hyphens removed.

| Metric | How to compute | Library |
|---|---|---|
| Normalised CER, per page and per book | Edit operations ÷ (edit operations + matches) on aligned text; report under strict (NFC), reading and words-only profiles; give median, 95th percentile and worst pages | `rapidfuzz` (MIT) edit operations; Python `unicodedata` |
| WER and bag-of-words WER | Word-level edit rate, and order-free word-multiset difference; the gap between them signals reading-order faults (§2.1) | `rapidfuzz` on token lists; `collections.Counter` |
| Omission rate | Reference words left unaligned after whole-book alignment, per 10,000 words, outside reference front/back matter (§2.3) | own aligner built on `rapidfuzz` / `edlib` (MIT) |
| Unsupported-insertion rate | Output words left unaligned after removing page furniture and transposed blocks (§2.3) | same |
| Transposition count | Unaligned output spans that locally align with unaligned reference spans elsewhere (moved footnote, columns out of order) | `edlib` infix alignment or `rapidfuzz` |
| Dictionary-word novel rate | Real dictionary words in the output absent from the reference page, split into modernisation (near a reference word) and fabrication (none near) (§2.6) | word list + `rapidfuzz` distance |
| Novel-word rate against a second reading | Output words not in, or within edit distance 1–2 of, the Internet Archive's own OCR of that page; needs no reference, so run on every page of every book | IA `_djvu.txt` / `_hocr.html` + `rapidfuzz` |
| Footnote scores | Note recall, note-text CER, anchor accuracy (note attached within a few words of the right place), link integrity in the EPUB, spurious notes; body CER computed with notes removed (§2.4) | `lxml` to read ThML / wikitext `<ref>` / EPUB; alignment positions from the aligner |
| Heading and contents scores | Precision, recall and level accuracy of headings matched by title similarity ≥ 0.9 and position; every `nav.xhtml` entry lands on its heading | `rapidfuzz`; `lxml` |
| Furniture, order and format unit tests | Pass/fail facts generated from Wikisource pages: sentence present, running head / page number / "Digitized by Google" absent, A before B across column and page breaks, heading is a heading (§2.5) | own harness modelled on olmOCR-Bench (Apache-2.0) |
| Loop and length checks | Fail on a repeated n-gram run at the end of a page; flag pages whose character count is outside about 0.8–1.25 of the conventional OCR's (§2.6) | plain Python |
| Hyphenation-only differences | Count word pairs that differ only by a hyphen or a space, reported apart from WER | plain Python |
| Caption scores | Figures found versus reference count; caption-text CER; caption attached to its image | `lxml` |
| Human review report | Side-by-side page differences for the worst pages | `dinglehopper` (Apache per its README) HTML report |

Gate **[A]**: a page with any fabrication-class insertion fails regardless of its CER (the "minimum of content score and severity cap" idea, §2.6).

### (3) Known traps

1. **Edition mismatch between scan and reference.**
   - Internet Archive catalogue data is wrong often enough to matter: a "1886-1890" NPNF volume is a 1956 Eerdmans reprint; three Google scans of Newman catalogued "Notre Dame 1989" are the 1878, 1845 and 1846 editions, and the 1845/1846 text differs from the one Gutenberg transcribes **[O]** (§1.2 c, g). Confirm every pair from the scanned title page.
   - Same title, different text: EWTN's *True Devotion* is another translation **[O]**; isidore.co and CCEL host other translations of the *Summa Contra Gentiles* **[O]**; Gutenberg's *Grammar of Assent* is the 1874 printing, the Google scan 1870 **[O]**.
   - References not tied to any printing: Gutenberg's Douay-Rheims comes from a 1990s commercial e-text; the Clementine Vulgate text follows a 1946 edition **[O]**. Use these for normalised word accuracy only, never strict CER.
2. **Modernised or edited reference texts.**
   - Wikisource transcriptions of 18th-century books print "s" for "ſ" **[O]** (§1.2 f). Right for Rebind's output, useless for testing a keep-ſ mode.
   - Some Gutenberg texts are deliberately altered: one producer expands Bible-book abbreviations and inserts "USCCB" citations **[O]** (§1.3 rows 8–12); #35110 corrects printer's errors and transliterates Greek **[O]**.
   - References add and drop material: Gutenberg headers, licences and appendices (the Douay-Rheims text carries 1582/1609 matter absent from the scan) **[O]**; CCEL's title page comes from a later reprint **[O]**; the eCatholic2000 text adds a 1958 supplement **[O]**.
   - Footnotes sit in different places by convention (inline in CCEL and Wikisource **[O]**, collected in Gutenberg plain text **[M]**), so serialised text cannot be compared directly.
3. **References that are themselves OCR or unproofed.**
   - Wikisource pages marked "Not proofread" are raw OCR: all 80 existing pages of its Douay-Rheims index, 108 of 115 for Challoner's *Think Well On't*, 205 pages of *Catholic Encyclopedia* vol. 1 **[O]**. Filter by page status; "proofread" means one reader, "validated" two **[O]**.
   - The eCatholic2000 *True Devotion* has no stated source or proofreading **[O]**.
   - ECCO-TCP has 628 texts "keyed and encoded but never fully proofed" beside its 2,473 released ones **[O]**.
   - The Internet Archive's own full text is OCR; it is a second reading, never a reference.
4. **Terms.** CCEL limits use to personal, educational or non-profit **[O]**; several published datasets are non-commercial or no-derivatives (§1.4). Fetch references at test time rather than committing them to an open-source repository **[A]**.
5. **Scan defects.** One candidate scan lacks two pages, as its Gutenberg note records **[O]**; a tool must not be scored down for text that is not in the images.
6. **The `ocr` field is absent on many Internet Archive items**; read the hOCR header instead **[O]** (next section).

## How to read this file

Source markers on every factual line:

- **[O]** = I opened the page, file or API response myself this session.
- **[S]** = seen only as a search-result snippet; not opened (usually because the site refused or timed out).
- **[M]** = background knowledge, not verified this session. Treat as a lead, not a fact.
- **[A]** = my analysis or recommendation, not a sourced fact.

Conventions for Internet Archive (IA) items:

- "Pages" is IA's `imagecount` (scanned images, including covers and blanks), not printed pagination.
- Publisher, date, `ocr`, `imagecount`, contributor and ppi come from `https://archive.org/metadata/IDENTIFIER` **[O]** for every identifier listed with those fields.
- Where I quote a title page, I read the first bytes of `https://archive.org/download/IDENTIFIER/IDENTIFIER_djvu.txt` **[O]**.
- **The `ocr` metadata field is missing on many older items.** For those I read the `<meta name="ocr-system">` header of `IDENTIFIER_hocr.html` **[O]**. It says "LuraDocument XML Exporter for ABBYY FineReader" with no version number, so "ABBYY (version not stated)" below means exactly that.

Two warnings that apply to the whole test set:

1. **IA catalogue metadata is not reliable enough to establish edition.** Two concrete errors found: `aselectlibraryof03unknuoft` is catalogued "New York: Christian Literature Co, 1886-1890" but its title page reads "Wm. B. Eerdmans … Grand Rapids 1956 … photolithoprinted" **[O]**; three Google scans of Newman's *Development* catalogued "University of Notre Dame Press, 1989" are in fact the 1878, 1845 and 1846 editions **[O]** (details in 1.2 g). Every pair must be confirmed against the scanned title page.
2. **A "clean" reference is often silently edited.** Examples below: a Gutenberg producer who expands Bible-book abbreviations and inserts extra citations; Wikisource transcribers who modernise the long s; CCEL's title page taken from a later reprint.

---

## Part 1 — The test set

### 1.1 Summary table

| Case | Best scan (IA identifier) | Pages | Year, publisher of scanned copy | OCR engine per IA | Best reference | Same edition? | Footnotes kept? |
|---|---|---|---|---|---|---|---|
| a. Plain prose: Montfort, *True Devotion*, tr. Faber | [`treatiseontruede00grig`](https://archive.org/details/treatiseontruede00grig) | 236 | 1904, Burns & Oates / Benziger ("Twelfth Edition") | `tesseract 5.1.0-1-ge935` | **No proofread reference found.** Unproofed web text at [ecatholic2000.com](https://ecatholic2000.com/montfort/true/devotion.shtml) | Same translation; edition **uncertain** | Yes, as endnotes |
| b. Multi-column footnotes: Aquinas, *Summa Contra Gentiles* Bk 1, English Dominicans | [`summacontragenti01thomuoft`](https://archive.org/details/summacontragenti01thomuoft) | 240 | 1924, Burns Oates & Washbourne | no `ocr` field; hOCR header says ABBYY (version not stated) | **No free clean text of this translation found.** Closest: Aquinas Institute edition (same translator, in-copyright, could not be read) | **No** (none exists openly) | n/a |
| c. Two columns + footnotes: Augustine, *On the Trinity*, NPNF1 vol. 3 | [`aselectlibrary03unknuoft`](https://archive.org/details/aselectlibrary03unknuoft) | 600 | 1887, Christian Literature Co., Buffalo | no `ocr` field; ABBYY (version not stated) | CCEL [`npnf103`](https://ccel.org/ccel/schaff/npnf103.html): ThML XML, plain text, PDF, ePub | **Yes in substance** (CCEL print basis is the 1890 New York issue) | Yes: 2,776 inline `<note>` elements |
| d. Two-column Scripture: Douay-Rheims (Challoner) | [`holybibletransla00balt`](https://archive.org/details/holybibletransla00balt) | 1,422 | copyright 1914, John Murphy Co., Baltimore | `ABBYY FineReader 8.0` | Project Gutenberg #1581 / #8300 (complete), #1609, #1610, #1582 | Same translation; edition **uncertain** (e-text source is "Catholic Software") | Annotations included per title block; placement not inspected |
| e. Latin: Clementine Vulgate | [`bibliasacravulga00helzuoft`](https://archive.org/details/bibliasacravulga00helzuoft) | 1,316 | 1914, Pustet, Ratisbon/Rome (Hetzenauer) | `tesseract 5.0.0-1-g862e` (`-l lat`) | Clementine Text Project text (public domain) — original site now gone; copies at Bible Gateway, eBible.org | **No**: same recension, different edition (Colunga–Turrado 1946 basis) | n/a (notes not in reference) |
| f. 18th-century type, long s | [`dialoguesreligio00humeuoft`](https://archive.org/details/dialoguesreligio00humeuoft) (Hume 1779); no Challoner pair exists | 280 | 1779, London | no `ocr` field; ABBYY (version not stated) | English Wikisource page-by-page transcription of this exact scan | **Yes, exact scan** | Yes, as `<ref>` |
| g. Poor Google scan | [`lettersconcerni01conggoog`](https://archive.org/details/lettersconcerni01conggoog) (Voltaire 1733, exact-scan Wikisource text); with a Gutenberg text: [`anessayondevelo04newmgoog`](https://archive.org/details/anessayondevelo04newmgoog) | 303 / 477 | 1733, C. Davis & A. Lyon / 1890, Longmans (7th ed.) | `ABBYY FineReader 8.0` / `tesseract 5.3.0-6-g76ae` | Wikisource (Voltaire) / Gutenberg #35110 (Newman, "Sixth edition") | Voltaire: **yes, exact scan**. Newman: **uncertain** (adjacent impression) | Yes / yes |
| h. Plates and captions | [`livesofsaints01bari`](https://archive.org/details/livesofsaints01bari) | 590 | 1897, John C. Nimmo, London | no `ocr` field; ABBYY (version not stated) | Gutenberg #46947 HTML with images | **Yes** (same edition; exact copy not named) | Yes: 133 footnote anchors |

### 1.2 Notes per book

#### a. Montfort, *A Treatise on the True Devotion to the Blessed Virgin*, tr. F. W. Faber

Scans:

- `treatiseontruede00grig` — https://archive.org/details/treatiseontruede00grig — 236 images; "London : Burns & Oates, Ltd. ; New York ; Cincinnati : Benziger Bros."; 1904; `ocr: tesseract 5.1.0-1-ge935`; 500 ppi; Harold B. Lee Library scan **[O]**. Title page reads "Translated from the Original French by Frederick William Faber, D.D. … Twelfth Edition", with a preface by Cardinal Vaughan and a postscript on the English style **[O]**. Best-quality scan of the set.
- `ATreatiseOnTheTrueDevotion` — https://archive.org/details/ATreatiseOnTheTrueDevotion — 221 images; "London : Burns and Lambert"; 1863 (first edition); no `ocr` field, hOCR header ABBYY **[O]**. The OCR text contains "Digitized by Goode" on every page, i.e. it is a re-uploaded Google scan **[O]**.
- `TreatiseTrueDevotionBlessedVirgin` — https://archive.org/details/TreatiseTrueDevotionBlessedVirgin — 238 images; Burns and Lambert; 1863; ABBYY (LuraTech exporter) **[O]**.
- `bub_gb_OccCAAAAQAAJ` — https://archive.org/details/bub_gb_OccCAAAAQAAJ — 214 images; 1863; `scanner: google`, contributor Oxford University; ABBYY **[O]**. A second poor-scan candidate for case g.
- `cihm_75551` — https://archive.org/details/cihm_75551 — 443 images; "Sherbrooke, P.Q. : St. Charles' Seminary"; 1901; microfilm; `ocr: tesseract 5.3.0-6-g76ae` **[O]**.

Reference text:

- Project Gutenberg: searching "Grignion de Montfort" returns "No records found" — https://www.gutenberg.org/ebooks/search/?query=Grignion+de+Montfort **[O]**.
- English Wikisource: API search in main, Index and Author namespaces for the title finds no transcription — https://en.wikisource.org/w/api.php?action=query&list=search&srsearch=%22True+Devotion+to+the+Blessed+Virgin%22 **[O]**.
- CCEL: `https://ccel.org/ccel/montfort` returns 404 **[O]** (weak evidence; I did not search CCEL's catalogue).
- eCatholic2000 — https://ecatholic2000.com/montfort/true/devotion.shtml — one HTML page (438 KB). It carries Faber's own preface (the text matches the 1863 scan sentence for sentence in the passage I compared), numbered endnotes at the end, plus additions that are not in Faber: a 1958 "Preparation for Total Consecration", prayers, and a machine-translated Latin note. Footer: "Copyright ©1999-2026 Wildfire Fellowship, Inc all rights reserved". No statement of source edition or proofreading **[O]**.
- EWTN — https://www.ewtn.com/catholicism/library/treatise-on-true-devotion-to-the-blessed-virgin-6064 — a **different translation** (opens "It was through the Blessed Virgin Mary that Jesus came into the world", numbered paragraphs, no footnotes, no translator named) **[O]**. Do not use against a Faber scan.

Verdict **[A]**: there is no trustworthy clean reference. Use this book for layout and plain-prose behaviour, and either (i) hand-correct a 20–30 page gold sample from the 1904 scan, or (ii) use the eCatholic2000 text only as a "silver" reference for word-level recall after stripping its additions.

#### b. Aquinas, *Summa Contra Gentiles*, Book 1, English Dominican Fathers (1924)

- `summacontragenti01thomuoft` — https://archive.org/details/summacontragenti01thomuoft — 240 images; catalogue publisher "London : Burns, Oates & Washbourne", catalogue date "1923-1929", volume 1; title page reads "Literally translated by the English Dominican Fathers from the latest Leonine edition. First Book. London, Burns Oates & Washbourne Ltd. … 1924"; no `ocr` field; hOCR header ABBYY; 400 ppi; Kelly Library, University of Toronto **[O]**.
- The scan confirms the difficulty: footnotes are set side by side on one line ("* Cf. Bk. II., ch. lvi. 2 Cf. Ch. xxvii. 3 Thua-us xli."), and IA's OCR turns superscript markers into trailing digits ("body.1", "question.2") **[O]** (`_djvu.txt` bytes 120000–122200).
- Other IA copies of Book 1 listed by the search API (not individually opened): `summacontragenti0000unse` (236 images, 1924), `summacontragenti0001unse` (234), `summacontragenti0000na` (236), `summacontragenti0000vari` (234), `summacontragenti0000thom_e8e5` (Benziger 1924, 236) — https://archive.org/advancedsearch.php?q=title%3A%28%22summa+contra+gentiles%22%29+AND+mediatype%3Atexts+AND+date%3A%5B1900-01-01+TO+1930-12-31%5D **[O]**.

Is there a clean digital text of this translation?

- English Wikisource: no Index page and no main-namespace title containing "contra gentiles" — API search **[O]**.
- Project Gutenberg: search "contra gentiles" returns "No records found" — https://www.gutenberg.org/ebooks/search/?query=contra+gentiles **[O]**.
- Aquinas Institute / Emmaus Academic, *Summa Contra Gentiles, Books I–II* (Latin-English Opera Omnia): "The English translation was prepared by Fr. Laurence Shapcote, O.P."; Latin "based on the Marietti edition (1961)"; Emmaus Academic, 2019, 432 pp. — https://stpaulcenter.com/store/summa-contra-gentiles-books-i-ii-latin-english-opera-omnia **[O]**. The page does not say whether the 1924 wording was revised. The online reader at https://aquinas.cc/la/en/~SCG1 is a JavaScript app that returned only "Loading…" **[O]**, so I could not compare its text with the scan.
- Logos sells "Summa Contra Gentiles, Books I–IV (English text)", publishers Aquinas Institute and Emmaus Academic, print 2018, $51.50 — https://www.logos.com/product/229665/summa-contra-gentiles-books-i-iv-english-text **[O]**. Paid; not usable.
- isidore.co hosts the **later** translation (Pegis, Anderson, Bourke, O'Neil; "New York: Hanover House, 1955-57") — https://isidore.co/aquinas/ContraGentiles.htm **[O]**. Different translation.
- CCEL hosts *Of God and His Creatures*, annotated by Joseph Rickaby — https://ccel.org/ccel/aquinas/gentiles.html **[O]**. Different (abridged, 1905 **[M]**) translation.

Verdict **[A]**: no open, clean text of the 1924 translation exists that I could find. For this book, score with (i) hand-keyed gold pages chosen to cover the multi-column footnote layout, and (ii) unit-test facts (footnote marker N is followed by text X; note 3 reads "Timaeus xli"). The Ante-Nicene volume in 1.3 is the best footnote-heavy substitute that does have ground truth.

#### c. Augustine, *On the Holy Trinity*, NPNF First Series vol. 3 (Schaff, 1887)

Scans (all confirmed as First Series vol. III, "St. Augustin: On the Holy Trinity. Doctrinal Treatises. Moral Treatises" from the title page) **[O]**:

- `aselectlibrary03unknuoft` — https://archive.org/details/aselectlibrary03unknuoft — 600 images; title page "Buffalo, The Christian Literature Company, 1887"; Trinity College, Toronto; 500 ppi; no `ocr` field, ABBYY **[O]**. Recommended.
- `selectlibraryofn03auguuoft` — https://archive.org/details/selectlibraryofn03auguuoft — 600 images; same 1887 Buffalo title page; Robarts Library; 400 ppi; ABBYY **[O]**.
- `bwb_W9-DJJ-988_3` — https://archive.org/details/bwb_W9-DJJ-988_3 — 594 images; "New York: Charles Scribner's Sons. 1905"; `ocr: tesseract 5.3.0-6-g76ae`; 360 ppi **[O]**. Useful as a lower-quality second copy of the same plates.
- `aselectlibraryof03unknuoft` — https://archive.org/details/aselectlibraryof03unknuoft — 596 images; **mis-catalogued**: title page is the Eerdmans 1956 photolithographic reprint **[O]**. Avoid (rights and edition confusion).

Reference (CCEL):

- Landing page https://ccel.org/ccel/schaff/npnf103.html lists: HTML reader, page images ("Portable Network Graphics"), ePub, PDF, "Microsoft Word (HTML with markup)", "Theological Markup Language (XML)", "Unicode Text (UTF-8)" **[O]**.
- Working URLs: ThML XML `https://ccel.org/ccel/s/schaff/npnf103.xml` (3.8 MB, HTTP 200); plain text `https://ccel.org/ccel/s/schaff/npnf103/cache/npnf103.txt`; PDF `…/cache/npnf103.pdf` (9.0 MB); ePub `…/cache/npnf103.epub` (2.8 MB). The path `…/cache/npnf103.xml` is a 404 **[O]**.
- Header of the text and XML files: "Print Basis: New York: The Christian Literature Publishing Co., 1890"; "Rights: Public Domain"; "CCEL Subjects: All; Proofed; Early Church"; comment "Greek and Hebrew proofed by SLK to conform to print basis (even where this is in error)" **[O]**.
- The transcribed title page reads "T&T Clark, Edinburgh / Wm. B. Eerdmans Publishing Company, Grand Rapids, Michigan" **[O]**, i.e. front matter comes from a later reprint. Exclude front matter from scoring **[A]**.
- Structure in the ThML file, counted by me: 2,776 `<note>` elements placed inline at the point of reference; 508 `<pb n="…">` page-break markers carrying printed page numbers; 2,298 `<scripRef>`; headings as `div1`–`div4` (7 / 21 / 580 / 226) **[O]**. The page markers make page-level alignment possible without guessing.
- Terms: "These books may be used for personal, educational, or non-profit purposes"; "Contact us for permission to republish CCEL works or to use them commercially"; the site and "special contents" are copyrighted — https://ccel.org/about/copyright.html **[O]**. Bulk download and redistribution are not addressed there. **[A]**: fetch at test time rather than committing CCEL files to the repository.

Same edition? Yes in substance: one edition (Schaff, 1887), scan is the 1887 Buffalo issue, CCEL names the 1890 New York issue. I did not verify that the plates are identical.

#### d. Douay-Rheims Bible, Challoner revision

Scans:

- `holybibletransla00balt` — https://archive.org/details/holybibletransla00balt — 1,422 images; "Baltimore : John Murphy Co."; title-page verso "Copyright, 1914, by John Murphy Company"; `ocr: ABBYY FineReader 8.0`; 400 ppi; Harold B. Lee Library **[O]**.
- `holybibletransl00balt` — https://archive.org/details/holybibletransl00balt — 1,420 images; same John Murphy edition; `ABBYY FineReader 8.0`; PIMS, University of Toronto **[O]**.
- `holybibletransla00denv` — https://archive.org/details/holybibletransla00denv — 980 images; "New York, Cincinnati, and Chicago: Benziger Brothers" (Denvir approbation dated 1846); catalogue date 1899; `ocr: ABBYY FineReader 11.0 (Extended OCR)`; 300 ppi; Boston College **[O]**. A different setting of type from the Murphy Bible.
- `theholybibletran00unknuoft` — https://archive.org/details/theholybibletran00unknuoft — 1,436 images; "New York : P.J. Kenedy & Sons"; c1914; ABBYY (version not stated) **[O]**.
- **A scan dated 1899 from John Murphy: not found.** Searches by publisher "murphy" and by title "douay" for 1880–1913 returned no Bible **[O]** (search URLs as logged: `publisher:(murphy) AND title:(bible OR testament)`, `title:(douay)`).

Reference (Project Gutenberg):

- #1581 *The Bible, Douay-Rheims, Complete* — https://www.gutenberg.org/ebooks/1581 — credits "Dennis McCarthy and Tad Book"; released 1 Dec 1998, updated 23 Sep 2023; "Original publication: Catholic Software"; public domain in the USA **[O]**.
- #8300 *The Bible, Douay-Rheims, Complete (The Challoner Revision)* — https://www.gutenberg.org/ebooks/8300 — credits "David Widger"; released 17 Dec 2004, updated 29 Apr 2026; original publication "[Murray, KY : Catholic Software, 1999]" **[O]**.
- The #8300 page states "Books #1581 and #8300 are substantially the same", and that #1609 is Old Testament vol. I, #1610 vol. II, #1582 the New Testament **[O]**. Single books are #8301 (Genesis) … #8373 (Apocalypse) per the search listing — https://www.gutenberg.org/ebooks/search/?query=Challoner **[O]**.
- Format: plain text and HTML; verses labelled "1:1.", "1:2."; title block "With Annotations. The Whole Revised and Diligently Compared with the Latin Vulgate by Bishop Richard Challoner A.D. 1749-1752"; appendices that are **not** in the Murphy print (e.g. "Hard Vvordes Explicated", 1582/1609 prefaces) — https://www.gutenberg.org/cache/epub/1581/pg1581.txt **[O]**.
- Wikisource has an Index for the 1914 Murphy scan, but of 1,425 pages only 80 exist and all are "Not proofread" — https://en.wikisource.org/wiki/Index:The_Holy_Bible_-_Douay_Rheims_Version.pdf **[O]**. Not usable.

Same edition? Same translation; **edition uncertain**. The Gutenberg text descends from a 1990s commercial e-text, not from an identified printing. **[A]**: score per verse (the verse label gives a natural alignment key), expect spelling and punctuation variants between printings, and exclude prefatory matter, the chronological table and the Gutenberg appendices.

#### e. Clementine Vulgate

Scans:

- `bibliasacravulga00helzuoft` — https://archive.org/details/bibliasacravulga00helzuoft — 1,316 images; "Ratisbonae ; Romae : F. Pustet"; 1914; Hetzenauer's edition ("ex tribus editionibus Clementinis critice descripsit"); `ocr: tesseract 5.0.0-1-g862e`, parameters `-l lat`; 400 ppi; Kelly Library **[O]**. Sample OCR shows the typical Latin failures: "sphzeruleque", "laminis :neis" for æ ligatures, and superscript verse numbers rendered "?*" **[O]**.
- `bibliasacravulga0000unse_c5h8` — https://archive.org/details/bibliasacravulga0000unse_c5h8 — 994 images; "Tornaci Nerviorum : Typis Societatis Sancti Joannis Evangelistae"; 1881; `ocr: tesseract 5.0.0-alpha-20201231-7-gc75f`; 360 ppi **[O]**.
- `bub_gb_5R3VDdAvU3IC` — https://archive.org/details/bub_gb_5R3VDdAvU3IC — 874 images; "typis s. Congregationis de propaganda fide"; 1861 (Vercellone's edition **[M]**); Google scan, National Central Library of Rome; `ocr: ABBYY FineReader 11.0` **[O]**.
- `bibliasacravulg01unkngoog` — https://archive.org/details/bibliasacravulg01unkngoog — 1,066 images; "Parisiis : Jouby"; 1862; Google scan; `ocr: ABBYY FineReader 8.0` **[O]**.
- `bibliasacravulga00unse` — https://archive.org/details/bibliasacravulga00unse — 1,380 images; "Innsbruck, Wagner"; 1906; `ocr: ABBYY FineReader 11.0 (Extended OCR)` **[O]**.

Reference:

- The Clementine Text Project text is "derived principally from the Clementine text edited by A. Colunga and L. Turrado (La Editorial Católica, Madrid, 1946)", with Vercellone (1861) and Hetzenauer (1914) consulted; "The text is in the public domain", with a request to credit, report errors and mark changes — https://www.biblegateway.com/versions/Biblia-Sacra-Vulgata-VULGATE/ **[O]**.
- **The project's own site has gone.** `https://vulsearch.sourceforge.net/` now redirects to the SourceForge project page; `gettext.html`, `text.html` and `html/index.html` return 404 **[O]**. The SourceForge page offers only a Windows installer (VulSearch 4.2.1.0, GPLv2, last update 2017-10-02) — https://sourceforge.net/projects/vulsearch/ **[O]**. The Wayback Machine has 2024 snapshots of those pages (availability API **[O]**) but refused my fetch with HTTP 429. The Bitbucket repository `clementinetextproject/text` returns HTTP 410 **[O]**.
- Downloadable alternative: eBible.org `latVUC`, described as "Clementine Vulgate of 1598 with Glossa Ordinaria Migne edition 1880", marked Public Domain, with USFM, USFX, plain-text and HTML zips — https://ebible.org/find/details.php?id=latVUC **[O]**. Its page does not say it derives from the Clementine Text Project.
- GitHub `mborders/vulgata` bundles Douay-Rheims and "Clementina Vulgata" under MIT; source of the texts not stated — https://github.com/mborders/vulgata **[O]**.

Edition differences **[A]**, partly **[M]**: none of the references is a transcription of a specific scanned printing. Expect systematic differences in i/j and u/v spelling, æ/œ ligatures versus "ae/oe", capitalisation, punctuation and paragraphing (the Hetzenauer scan prints "cuius", "quattuor" and uses æ ligatures **[O]**; the project text uses j-spellings **[M]**). Score Latin with a normalised word-accuracy profile (fold j→i, v/u, æ→ae, case, punctuation) per verse, not strict CER. Hetzenauer is the scan closest to the reference because the project consulted it.

#### f. 18th-century type with the long s

Challoner specifically:

- ECCO-TCP has **no** text by Bishop Richard Challoner. I streamed the Text Creation Partnership catalogue (`TCP.csv`, 29 MB) and filtered it: 2,473 ECCO rows (IDs beginning "K"), all "Free"; the only "Challoner" hits are a 17th-century litigant, Challoner Chute — https://raw.githubusercontent.com/textcreationpartnership/Texts/master/TCP.csv **[O]**.
- English Wikisource lists four Challoner works — https://en.wikisource.org/wiki/Author:Richard_Challoner **[O]**. *Think Well On't* (London: T. Haydock, 1801): 115 pages, 3 proofread, 108 not proofread — https://en.wikisource.org/wiki/Index:Thinkwellonit.pdf **[O]**. Not usable. *The Lord's Prayer and the Angelic Salutation* (1915) is proofread but is 20th-century type (see 1.3).
- Closest Challoner pair with a named scan: Gutenberg #60377, *The Following of Christ*, "Translator: Richard Challoner", transcriber's note "This production is based on https://archive.org/details/followingofchris00thom" — https://www.gutenberg.org/cache/epub/60377/pg60377.txt **[O]**. The scan `followingofchris00thom` is the "Fifteenth Edition", London: Keating, Brown and Co., **1819**, 416 images, Princeton Theological Seminary, no `ocr` field **[O]**. Caveats: 1819 is not 18th-century type, and the transcriber says "The abbreviated names of Biblical books have been replaced with their full names" and adds "USCCB" citations **[O]**, so it is not a diplomatic transcription.

Usable 18th-century pairs (English Wikisource, transcribed page by page against the named IA scan). Status counts are from the ProofreadPage API on 31 Dec 2026 **[O]**; IA identifiers are from each file's Wikimedia Commons description **[O]**:

| Work | IA scan | IA facts | Wikisource Index | Status |
|---|---|---|---|---|
| Hume, *Dialogues Concerning Natural Religion* (London, 1779) | [`dialoguesreligio00humeuoft`](https://archive.org/details/dialoguesreligio00humeuoft) | 280 images; Robarts; 500 ppi; no `ocr` field, ABBYY | [Index](https://en.wikisource.org/wiki/Index:Dialogues_Concerning_Natural_Religion_-_Hume_(1779).djvu) | 276 pages: 213 proofread, 46 validated, 17 without text |
| Epictetus, *All the Works*, tr. Elizabeth Carter (Dublin: Hulton Bradley, 1759) | [`allworksofepicte00epic`](https://archive.org/details/allworksofepicte00epic) | 516 images; John Adams Library, Boston PL; `ABBYY FineReader 8.0` | [Index](https://en.wikisource.org/wiki/Index:All_the_works_of_Epictetus_-_which_are_now_extant;_consisting_of_his_Discourses,_preserved_by_Arrian,_in_four_books,_the_Enchiridion,_and_fragments_(IA_allworksofepicte00epic).pdf) | 512 pages: 497 proofread, 15 without text |
| *Epictetus his Morals, with Simplicius his Comment*, tr. Stanhope (London, 1721) | [`epictetushis00epic`](https://archive.org/details/epictetushis00epic) | 402 images; Princeton Theol. Sem.; `tesseract 5.1.0-1-ge935` (`-l grc+eng`) | [Index](https://en.wikisource.org/wiki/Index:Epictetus_his_morals,_with_Simplicius_his_comment_(Stanhope,_1721).djvu) | 400 pages: 390 proofread, 1 validated, 9 without text |
| Voltaire, *Letters Concerning the English Nation* (London, 1733) | [`lettersconcerni01conggoog`](https://archive.org/details/lettersconcerni01conggoog) | 303 images; Google scan, Oxford; `ABBYY FineReader 8.0` | [Index](https://en.wikisource.org/wiki/Index:Lettersconcerni01conggoog.djvu) | 303 pages: 224 proofread, 61 validated, 18 without text |

- What "proofread" and "validated" mean: proofread = "proofread by one contributor"; validated = "proofread by two contributors … you cannot both proofread and validate the same page" — https://en.wikisource.org/wiki/Help:Page_status **[O]**.
- **These transcriptions print a modern "s" where the scan has "ſ"** (sample pages of the Hume, Stanhope and Carter transcriptions read "most perfect", "Disposal", "Perfection") **[O]**. I confirmed the long s in the scan itself only for Hume and Voltaire, through IA's OCR; for the two Epictetus volumes it is assumed from their dates. That is the form Rebind should output, so they are the right reference, but they cannot test a "keep ſ" mode.
- IA's own OCR of the Hume scan shows the failure being tested: "reafoning", "fure", "moil" (for "most"), "firfl" **[O]**.
- Carter's Epictetus keeps footnotes as `<ref>` with Greek and Hebrew inside them **[O]**: a hard footnote case.

ECCO-TCP as a supplement:

- "the TCP keyed, encoded, edited, and released 2,473 ECCO-TCP texts"; a further 628 were keyed but never fully proofed; there are "no longer any restrictions on how the ECCO-TCP texts may be used and shared"; downloads from the Oxford Text Archive in TEI P5 XML, EPUB or HTML — https://www.textpartnership.net/pages/ecco-tcp.html **[O]**.
- Limitation **[A]**: the transcriptions were made from Gale's ECCO page images **[M]**, which are not public. To use one you must find an IA scan of the same ESTC edition and confirm it by collation. I did not establish any such pair.

#### g. A poor-quality Google Books scan with a clean text

Exact-scan ground truth (not Gutenberg, but better):

- Voltaire 1733, `lettersconcerni01conggoog` ↔ Wikisource, as in the table above. It is both a Google scan and long-s type. IA's OCR of it is very poor: "juftice of pea ; 'did not once offer' topuiroff his 1 ri hat" **[O]**.

With a Project Gutenberg text, as asked — Newman, *An Essay on the Development of Christian Doctrine*:

- Gutenberg #35110 — https://www.gutenberg.org/ebooks/35110 — credits "Curtis Weyant, Lisa Reigel, and the Online Distributed Proofreading Team"; released 29 Jan 2011; title page "Sixth Edition / University of Notre Dame Press" (a reprint of the Longmans sixth edition); transcriber's note says spelling, hyphenation and punctuation are kept as printed and "A few typographical errors have been corrected. A complete list follows the text" **[O]** (https://www.gutenberg.org/cache/epub/35110/pg35110.txt).
- `anessayondevelo04newmgoog` — https://archive.org/details/anessayondevelo04newmgoog — 477 images; title page "Seventh Edition, London, Longmans, Green, and Co. … 1890"; Google scan, Harvard; `ocr: tesseract 5.3.0-6-g76ae` **[O]**. Same revised (1878) text as the sixth edition, next impression. **Same edition: uncertain** — expect identical wording, unverified.
- `anessayondevelo00newmgoog` — https://archive.org/details/anessayondevelo00newmgoog — 477 images; catalogued "Notre Dame … 1989" but the title page reads "New Edition, London, Basil Montagu Pickering, 1878" **[O]**. Same 1878 text, earlier issue.
- `anessayondevelo00unkngoog` — https://archive.org/details/anessayondevelo00unkngoog — 473 images; title page "Sixteenth Impression … Longmans, Green and Co. … 1920" **[O]**.
- **Do not use** `anessayondevelo01newmgoog` (title page: James Toovey, 1845, first edition) or `anessayondevelo02newmgoog` (Toovey, "Second Edition", 1846): both are catalogued "Notre Dame 1989" but carry the pre-1878 text, which Newman rewrote **[O]**. The 1846 item's OCR is among the worst seen ("or ATI Tt>KA", "thro\'e and histwl") **[O]**.
- Near miss: *Grammar of Assent*, Gutenberg #34022 is "Burns, Oates, & Co. 1874" **[O]**; the Google scan `anessayinaidagr01newmgoog` (507 images, Harvard) is the 1870 first edition **[O]**. Different edition.

#### h. Plates and captions

- Gutenberg #46947, Baring-Gould, *The Lives of the Saints*, vol. 1 (January) — https://www.gutenberg.org/ebooks/46947 — credits "Matthias Grammel, Greg Bergquist and the Online Distributed Proofreading Team … images generously made available by The Internet Archive/American Libraries"; "New Edition in 16 Volumes", MDCCCXCVII; released 24 Sep 2014 **[O]**.
- Its HTML (https://www.gutenberg.org/cache/epub/46947/pg46947-images.html, 1.1 MB) contains 89 `<img>` elements, 14 `class="caption"` blocks (e.g. "S. Genoveva, Jan. 3, p. 46."), a list of illustrations, 133 footnote anchors and 516 page-number markers — counted by me **[O]**.
- Matching scan: `livesofsaints01bari` — https://archive.org/details/livesofsaints01bari — 590 images; "London : John C. Nimmo"; 1897; volume 1; title page "New Edition in 16 Volumes … Illustrated by over 400 engravings"; Harold B. Lee Library; collection `americana`; no `ocr` field, ABBYY **[O]**. Same edition; the credits do not name the exact copy.
- Further volumes: #45604 (February), #48395 (March) — https://www.gutenberg.org/ebooks/search/?query=Baring-Gould+Lives+of+the+Saints **[O]**.

### 1.3 Extra well-matched pairs

**Wikisource, transcribed against a named IA scan (page-level ground truth, footnotes as `<ref>`).** Counts via API, 31 Dec 2026 **[O]**; IA identifiers from Commons file descriptions **[O]**.

| # | Work | IA scan | IA facts | Wikisource Index | Status | Why useful |
|---|---|---|---|---|---|---|
| 1 | *Ante-Nicene Christian Library*, vol. 3 (Edinburgh: T. & T. Clark, 1867) | [`antenicenechrist03robe`](https://archive.org/details/antenicenechrist03robe) | 508 images; Princeton Theol. Sem.; 500 ppi; ABBYY | [Index](https://en.wikisource.org/wiki/Index:Ante-Nicene_Christian_Library_Vol_3.djvu) | 504 pages: **257 validated**, 228 proofread, 2 not proofread, 17 without text | Patristic prose dense with footnotes; best stand-in for case b |
| 2 | Thomas à Kempis, *Of the Imitation of Christ* (London: J. Finch, 1901) | [`ofimitationofchr1901thom`](https://archive.org/details/ofimitationofchr1901thom) | 300 images; Boston PL; 500 ppi; ABBYY | [Index](https://en.wikisource.org/wiki/Index:Imitation-of-christ-1901.djvu) | 298 pages: 55 validated, 233 proofread, 10 without text | Short devotional prose; easy first win |
| 3 | Chesterton, *St. Francis of Assisi* (London: Hodder and Stoughton, 1923) | [`francisofassisi00chesuoft`](https://archive.org/details/francisofassisi00chesuoft) | 200 images; Kelly Library; `ABBYY FineReader 8.0` | [Index](https://en.wikisource.org/wiki/Index:St._Francis_of_Assisi_-_Chesterton.djvu) | 196 pages: 160 proofread, 24 validated, 12 without text | Clean 20th-century single column: a baseline that should score near-perfect |
| 4 | Bede, *Historical Works*, vol. 2, tr. Giles (London: Bohn, 1843) | [`historicalworkso02bede`](https://archive.org/details/historicalworkso02bede) | 396 images; Wellesley College; 400 ppi | [Index](https://en.wikisource.org/wiki/Index:Historical_Works_of_Venerable_Bede_vol._2.djvu) | 390 pages: 327 proofread, 41 validated, 22 without text | Early-Victorian type; hOCR header could not be read for this item |
| 5 | *Catholic Encyclopedia*, vol. 1 (New York: Appleton, 1913 per Index) | [`catholicencyclop01herbuoft`](https://archive.org/details/catholicencyclop01herbuoft) | ABBYY (hOCR header only; metadata not opened) | [Index](https://en.wikisource.org/wiki/Index:Catholic_Encyclopedia,_volume_1.djvu) | 888 pages: 567 proofread, 52 validated, 205 not proofread, 23 problematic, 41 without text | Two-column reference pages with partial page-level ground truth |
| 6 | Challoner, *The Lord's Prayer and the Angelic Salutation* (London: Society of SS. Peter and Paul, 1915) | [`thelordsprayeran00chaluoft`](https://archive.org/details/thelordsprayeran00chaluoft) | 60 images; Kelly Library; 500 ppi; ABBYY | [Index](https://en.wikisource.org/wiki/Index:Thelordsprayeran00chaluoft.djvu) | 56 pages: 41 proofread, 4 validated, 11 without text | Tiny smoke test; runs in seconds |

**Project Gutenberg texts whose credits name, or all but name, the scan.**

| # | Gutenberg | Scan | Facts | Caveat |
|---|---|---|---|---|
| 7 | #72411 Liguori, *The Glories of Mary* — "New York: Edward Dunigan and Brother, 1852"; credits "MFR and the Online Distributed Proofreading Team … images generously made available by The Internet Archive" — https://www.gutenberg.org/ebooks/72411 **[O]** | [`gloriesofmary00ligu`](https://archive.org/details/gloriesofmary00ligu) | 828 images; Library of Congress; `ABBYY FineReader 11.0`; 300 ppi; title page "Second American Edition … 1852", word for word the same as the Gutenberg title page **[O]** | Exact copy not named, edition certain. Distributed Proofreaders multi-round text: the most trustworthy Catholic pair here |
| 8 | #59041 *Sermons Preached at the Church of St. Paul the Apostle … 1861* — note "This production is based on https://archive.org/details/sermonspaulists00unknuoft/page/n7" **[O]** | [`sermonspaulists00unknuoft`](https://archive.org/details/sermonspaulists00unknuoft) | 364 images; New York: Van Parys, Hugot & Howell; Kelly Library; 500 ppi **[O]** | Single-volunteer production ("Produced by Don Kostuch"); adds "USCCB" citations to footnotes **[O]** |
| 9 | #60107 *Five Minute Sermons, Volume I* — based on `…/fiveminutesermon00paul/page/n4` **[O]** | [`fiveminutesermon00paul`](https://archive.org/details/fiveminutesermon00paul) | 490 images; Ratisbon; New York: F. Pustet, 1879 **[O]** | Same producer and caveats |
| 10 | #60267 *Five Minute Sermons, Volume II* — based on `…/fiveminutesermon02unknuoft/page/n6`; "Pages 46 and 47 are missing from the image file" **[O]** | [`fiveminutesermon02unknuoft`](https://archive.org/details/fiveminutesermon02unknuoft) | 516 images; New York: The Catholic Publication Society Co, 1886 **[O]** | Tests missing-page handling |
| 11 | #59991 *Sermons by the Fathers of the Congregation of St. Paul the Apostle, Volume VI* — based on `…/sermonsofstpaul06unknuoft/page/n6` **[O]** | [`sermonsofstpaul06unknuoft`](https://archive.org/details/sermonsofstpaul06unknuoft) | 344 images **[O]** | Same producer and caveats |
| 12 | #60377 *The Following of Christ*, tr. Challoner — based on `…/followingofchris00thom` **[O]** | [`followingofchris00thom`](https://archive.org/details/followingofchris00thom) | 416 images; London: Keating, Brown, 1819 **[O]** | Bible-book abbreviations expanded by the transcriber **[O]** |

Notes on rows 8–12 **[O]**: these texts keep printed page numbers as `{1}`, `{2}` markers, which gives page-level alignment for free; the price is that they are one person's work with deliberate editorial additions, so treat them as "silver".

**Recommended tiers [A]:**

- Tier A (exact scan, page-level): Wikisource rows 1–6 and the four 18th-century items. Use for strict CER, footnote linking and reading order.
- Tier B (same edition, book-level): CCEL NPNF1-03; Gutenberg #72411, #46947. Use for whole-book alignment, headings, captions.
- Tier C (same text, different printing): Douay-Rheims, Vulgate, Newman, True Devotion web text. Use for normalised word accuracy and omission/insertion detection only.
- Tier D (no reference): *Summa Contra Gentiles*. Hand-keyed gold pages plus unit-test facts.

### 1.4 Existing ground-truth datasets for historical printed text

| Dataset | What it is | Period / language | Licence | Source |
|---|---|---|---|---|
| GT4HistOCR | 313,173 line images with diplomatic transcriptions, for training/evaluating line recognisers; 4.0 GB | German Fraktur and Early Modern Latin | CC BY 4.0 | https://zenodo.org/records/1344132 **[O]** |
| OCR-D ground truth (structure and text) | PAGE-XML, 217 pages / 6,609 lines listed, from German Text Archive transcriptions | "1500-1900"; metadata lists eng, fra, deu, heb, lat (in practice mainly German **[M]**) | CC-BY-SA-4.0 | https://github.com/OCR-D/gt_structure_text **[O]** |
| ICDAR 2019 Post-OCR Text Correction | ~22M OCR characters with character-aligned gold standard (`OCR_toInput`, `OCR_aligned`, `GS_aligned`; "@" padding, "#" for missing gold); text only, no images; 54.3 MB | 10 languages: bg, cz, de, en, es, fi, fr, nl, pl, sk | Record CC BY 4.0 but per-source terms, many non-commercial; English (British Library, IMPACT) CC BY-NC-SA 3.0; Finnish may not be re-shared | https://zenodo.org/record/3515403 **[O]** |
| ICDAR 2017 Post-OCR Text Correction | Earlier edition, French and English | — | not checked | **[S]** (mentioned in search results for the 2019 record) |
| IMPACT dataset (PRImA) | "Historical Books and Newspapers from Europe's major libraries" | European, multi-century **[M]** | Page says: "This dataset is under development. Access is not possible yet." | https://www.primaresearch.org/datasets/IMPACT **[O]** |
| BLN600 | 600 excerpts of 19th-century London newspapers: image, vendor OCR, manual transcription | English, 19th century | CC BY-NC-ND 4.0; archive password-protected to deter scraping | **[S]** https://orda.shef.ac.uk/articles/dataset/BLN600_A_Parallel_Corpus_of_Machine_Human_Transcribed_Nineteenth_Century_Newspaper_Texts/25439023 (HTTP 403 when opened); paper https://aclanthology.org/2024.lrec-main.219 **[S]** |
| RETAS | IA book OCR aligned with Project Gutenberg texts; front/back disclaimers removed; "provided here for research purposes" | English, French, German, Spanish books | research use; tool said to be GPL v3 | **[S]** https://ciir.cs.umass.edu/downloads/ocr-evaluation/ (timed out when opened) |
| Gutenberg–HathiTrust sentence-level parallel corpus | 167,079 sentences from 189 books, HathiTrust OCR against Gutenberg | books published 1793–1984, English **[M]** | CC BY | **[S]** https://databank.illinois.edu/datasets/IDB-1685085 (HTTP 403 when opened) |
| ECCO-TCP | 2,473 hand-keyed TEI texts, no page images | 18th-century English | "no longer any restrictions" | https://www.textpartnership.net/pages/ecco-tcp.html **[O]** |
| English Wikisource | Page-namespace transcriptions with per-page status, tied to scans | all periods | text contributions CC BY-SA; works public domain **[M]** | https://en.wikisource.org/wiki/Help:Page_status **[O]** |
| CHURRO-DS (2025) | 155 corpora, 99,491 pages, printed and handwritten; metric is normalised Levenshtein similarity | 22 centuries, 46 language clusters | release promised; licence not stated on the abstract page | https://arxiv.org/abs/2509.19768 **[O]** |
| "Reading the Archive by Machine" (July 2026) | Includes 100 pages of early-modern English print, 1612–1807, plus BLN600 and newspapers 1878–1921; demonstration set and scoring tools open, core answer key kept private | English/Canadian, 1612–1921 | not stated; DOI 10.5281/zenodo.21297825 | https://working-papers-in-critical-search.github.io/paper-004-ocr-benchmark/ **[O]** |
| olmOCR-Bench | 1,403 single-page PDFs, 7,010 unit tests; includes `old_scans` (98 PDFs, 526 tests) and `old_scans_math` (36 PDFs, 458 tests, pages from Internet Archive textbooks) | mostly modern; old scans are letters and typescripts | ODC-BY-1.0 (data), Apache-2.0 (code) | https://huggingface.co/datasets/allenai/olmOCR-bench **[O]**; https://raw.githubusercontent.com/allenai/olmocr/main/olmocr/bench/README.md **[O]** |
| OmniDocBench (v1.6/1.7) | 1,651 PDF pages with block-level annotation; has a "book" class; leaderboard updated 30 Dec 2026 | modern documents, English/Chinese | code Apache-2.0; data licence not checked | https://raw.githubusercontent.com/opendatalab/OmniDocBench/main/README.md **[O]** |
| ICDAR Book Structure Extraction (2009, 2011, 2013) | Table-of-contents ground truth for about 1,000 digitised books (967 in 2013) | English-language scanned books **[M]** | not checked | **[S]** https://pageperso.univ-lr.fr/antoine.doucet/StructureExtraction/ (timed out when opened) |

**[A]** None of these is a set of whole 19th-century theological books with footnotes. Line datasets (GT4HistOCR, OCR-D) test recognition only, and Rebind's hard problems are page-to-book assembly. The Wikisource and CCEL pairs in this file are a better fit than any published dataset.

---

## Part 2 — Metrics and tools

### 2.1 Character and word error rate, and what goes wrong on books

Definitions:

- OCR-D's specification computes a **normalised** CER whose denominator is errors plus correct characters, so it stays within 0–100%; it calls dividing by ground-truth length biased; characters are grapheme clusters; text should be NFC; "it is essential that evaluation tools normalize PUA codepoints in addition to canonical Unicode normalization"; words for WER follow Unicode TR29; results are reported per page — https://ocr-d.de/en/spec/ocrd_eval **[O]**.
- The same specification defines a bag-of-words error (order-free word multiset difference) and lists Flexible Character Accuracy and reading-order evaluation under "Metrics Not in Use Yet" **[O]**.
- Classic CER = edit distance ÷ reference length can exceed 100% when the output inserts a lot of text **[M]**.

Pitfalls for whole books **[A]** unless marked:

1. **Quotes, dashes, ellipses, spaces.** References differ from print by convention (Gutenberg plain text often has straight quotes and "--"; CCEL and Wikisource use typographic quotes). olmOCR-Bench deals with this by normalising to NFC and mapping "all the different variants of hyphens to the ascii -", double quotes to `"`, single quotes to `'` — https://raw.githubusercontent.com/allenai/olmocr/main/olmocr/bench/README.md **[O]**. Also collapse runs of whitespace and treat no-break and thin spaces as spaces.
2. **Ligatures and long s.** NFKC folds ﬁ, ﬂ and "ſ"; NFC does not. `cor-asv-ann` offers four comparison profiles — `Levenshtein`, `NFC`, `NFKC`, and `historic_latin`, which decomposes ligatures and treats "ſ vs s", umlaut variants and quotation marks as equal — https://raw.githubusercontent.com/ASVLeipzig/cor-asv-ann/master/README.md **[O]**. dinglehopper normalises to NFC and substitutes MUFI private-use ligature codepoints (e.g. to "ſſ", "ſt") before comparing — https://raw.githubusercontent.com/qurator-spk/dinglehopper/master/src/dinglehopper/extracted_text.py **[O]**. For Rebind the long s should become "s" in the output, and the Wikisource references already do this (1.2 f).
3. **Latin letters.** Keep æ/œ in a strict profile; fold æ→ae, j→i, v→u in the Latin "reading" profile, because editions differ (1.2 e).
4. **Line-end hyphenation.** The reference has rejoined words; the output must too. A word broken at a line end is ambiguous ("to-day"), so count "differs only by a hyphen or a space" as its own category rather than letting it dominate WER.
5. **Page furniture.** Running heads, page numbers, signatures, library stamps and "Digitized by Google" are absent from every reference. Left in the output they count as insertions; they need their own "should be absent" test.
6. **Reading order.** One global alignment punishes a correct but transposed block twice (a deletion here, an insertion there). Two-column pages and footnotes trigger this. Vidal et al. recommend reporting ordinary WER together with a bag-of-words WER; the gap between them tracks reading-order errors — https://arxiv.org/abs/2301.05935 **[O]**.
7. **Footnote placement.** Conventions differ: CCEL ThML and Wikisource put the note inline at its reference point **[O]** (1.2 c, f); Gutenberg plain text collects notes after the paragraph or chapter **[M]**; an EPUB will use linked endnotes or asides. Comparing serialised text directly measures the convention, not the tool. Split body and notes into two streams and score them separately (2.4).
8. **Front and back matter.** Reference title pages, licences, transcriber's notes, errata lists and added indexes are not in the scan (CCEL's title page is from a later reprint **[O]**; Gutenberg adds header, footer and corrections lists **[O]**). Trim both sides to the aligned core.
9. **Silent editorial changes in the reference.** Corrected printer's errors, expanded abbreviations, added citations (1.3 rows 8–12 **[O]**). These appear as tool errors unless the reference is tiered.
10. **Aggregation.** A book-level mean hides a destroyed page. Report per-page CER distribution (median, 95th percentile, worst pages), as OCR-D does per page **[O]**.
11. **Italics, small capitals, Greek and Hebrew.** Plain-text references mark italics with underscores or drop them; Gutenberg #35110 transliterates Greek between plus signs **[O]**. Strip markup before text scoring; score emphasis separately if at all.

Recommended profiles **[A]**: report every score under (i) *strict* — NFC only; (ii) *reading* — NFKC, ſ→s, quotes/dashes/whitespace folded, soft hyphens removed; (iii) *words-only* — reading profile plus case-folding and punctuation removal. A hallucinated word survives all three; a quote-style difference survives only the first.

### 2.2 Open-source scoring tools

| Tool | What it does | Licence | Source |
|---|---|---|---|
| jiwer | WER, MER, WIL, WIP and CER from minimum edit distance, computed with RapidFuzz; built for speech recognition | Apache-2.0 | https://raw.githubusercontent.com/jitsi/jiwer/master/README.md **[O]**; LICENSE **[O]** |
| dinglehopper | Compares a ground-truth page with an OCR page from ALTO, PAGE or plain text; CER and WER; HTML and JSON reports with character and word differences; batch mode and `dinglehopper-summarize`; NFC, grapheme clusters (`uniseg`), rapidfuzz | Apache-2.0 | https://raw.githubusercontent.com/qurator-spk/dinglehopper/master/README.md **[O]**; `extracted_text.py`, `character_error_rate.py`, `requirements.txt` **[O]** |
| ocrevalUAtion | Java (inferred from its Maven build files); compares reference and OCR in plain text, FineReader 10 XML, PAGE, ALTO or hOCR; CER and WER; options to ignore case, diacritics, punctuation, stop-words; Unicode and user-defined equivalences; side-by-side difference table | Apache-2.0 | https://github.com/impactcentre/ocrevalUAtion **[O]**; LICENSE **[O]** |
| ocreval | "a modern port of the ISRI Analytic Tools for OCR Evaluation, with UTF-8 support"; 17 command-line tools (character and word accuracy and related reports **[M]** for the individual tool names) | Apache-2.0 | https://github.com/eddieantonio/ocreval **[O]**; LICENSE **[O]** |
| Flexible Character Accuracy | Edit-distance measure made reading-order independent by matching text chunks flexibly; Clausner, Pletschacher, Antonacopoulos, *Pattern Recognition Letters* 131 (2020) 390–397, DOI 10.1016/j.patrec.2020.02.003 | paper | **[S]** https://primaresearch.org/publications/PRL_Clausner_FlexibleCharacterAccuracy. No implementation in dinglehopper's main branch: `src/dinglehopper/flexible_character_accuracy.py` returns 404 **[O]** |
| PRImA Text Evaluation, Layout Evaluation | Text Evaluation: word and character accuracy based on the UNLV measures, plus a bag-of-words method that ignores reading order; GUI and command line. Layout Evaluation: region-level merge/split/miss/false-detection errors and reading order | Download gated by "accept the following terms and conditions"; licence not shown on the page; not presented as open source | https://www.primaresearch.org/tools/PerformanceEvaluation **[O]** |
| cor-asv-ann-evaluate | Line-level comparison across GT, OCR and post-correction; profiles `Levenshtein-fast`, `Levenshtein`, `NFC`, `NFKC`, `historic_latin`; character confusion tables; histogram comparison; works on text files and PAGE-XML | Apache-2.0 | https://raw.githubusercontent.com/ASVLeipzig/cor-asv-ann/master/README.md **[O]**; LICENSE **[O]** |
| olmOCR-Bench | Pass/fail unit tests on Markdown or text output (2.5) | Apache-2.0 code; ODC-BY-1.0 data | https://raw.githubusercontent.com/allenai/olmocr/main/LICENSE **[O]**; https://huggingface.co/datasets/allenai/olmOCR-bench **[O]** |
| OmniDocBench evaluation | Matches predicted Markdown blocks to annotated blocks, then normalised edit distance for text, TEDS and TEDS-S for tables, CDM for formulas, edit distance for reading order; matching modes `no_split`, `simple_match`, `quick_match` | Apache-2.0 | https://raw.githubusercontent.com/opendatalab/OmniDocBench/main/README.md **[O]**; LICENSE **[O]** |
| docling-eval | Evaluation harness covering text, layout, reading order and table structure on DP-Bench, OmniDocBench, DocLayNet, FinTabNet, PubTabNet | MIT | https://github.com/docling-project/docling-eval **[O]** |
| Character Error Vector / SpACER (April 2026) | "bag-of-characters evaluator" that splits page error into parsing, OCR and interaction parts; released as a Python library | library name and licence not on the abstract page (a snippet names it `cotescore` **[S]**) | https://arxiv.org/abs/2604.06160 **[O]** |
| ParseBench-2 (November 2026) | 4,317 pages; score = min(parsing score, severity cap), so recovering most of a page cannot hide a serious error (my paraphrase of the abstract) | code/data release not stated | https://arxiv.org/abs/2611.17400 **[O]** |

**[A]** For Rebind: use rapidfuzz directly for edit operations (it is what jiwer and dinglehopper sit on), borrow dinglehopper's HTML difference report for human review of pages, and write the book-level alignment and footnote logic in-house, because none of these tools handles whole books with moved footnotes. All licences above are compatible with an Apache- or MIT-licensed project; the PRImA tools are not redistributable on the evidence seen.

### 2.3 Aligning a whole-book output with a reference

What others have done:

- **RETAS** (Yalniz and Manmatha, ICDAR 2011): align unique words of the book with unique words of the OCR output, then recurse into each segment between matched anchors; a typical book aligns in about a second; ground truth was Project Gutenberg, whose line and page breaks have been removed **[S]** (https://ciir.cs.umass.edu/downloads/ocr-evaluation/, https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=982).
- **passim**: "detecting and aligning similar passages in text"; indexes character n-grams (default n = 25, starting at word boundaries, `--floating-ngrams` for noisy text), aligns only document pairs sharing enough n-grams; `--docwise` and `--linewise` output for "aligning different transcriptions of the same text"; `seriatim` returns the single best source passage for a target; runs on Apache Spark; MIT — https://raw.githubusercontent.com/dasmiq/passim/main/README.md **[O]**. Heavy to deploy for one book, but the n-gram-anchor idea transfers.
- **Gutenberg ↔ HathiTrust**: Kim et al. aligned pairs of scans of the same work across 19,347 Gutenberg and 96,635 HathiTrust texts and used the disagreements to train correction models — https://arxiv.org/abs/2110.11934 **[O]**; 8,430,587 aligned differences **[S]**. Jiang et al. built a Gutenberg–HathiTrust parallel corpus for OCR-noise study **[S]** (https://www.ideals.illinois.edu/items/117404).
- **ICDAR 2019 post-OCR data** ships character-aligned pairs with "@" padding and "#" where gold is missing — https://zenodo.org/record/3515403 **[O]**. A convenient interchange format for alignments.

Building blocks and licences:

- RapidFuzz — MIT — https://raw.githubusercontent.com/rapidfuzz/RapidFuzz/main/LICENSE **[O]**; fast Levenshtein with edit-operation output **[M]**.
- diff-match-patch — Apache-2.0 — https://raw.githubusercontent.com/google/diff-match-patch/master/LICENSE **[O]**; character diff with semantic clean-up **[M]**.
- edlib — MIT — https://raw.githubusercontent.com/Martinsos/edlib/master/LICENSE **[O]**; banded global/infix alignment for long sequences **[M]**.
- CollateX — GPL-3.0 — https://raw.githubusercontent.com/interedition/collatex/master/LICENSE.txt **[O]**; multi-witness collation with transposition detection **[M]**. Licence rules it out as a dependency of a permissively licensed tool; fine as an offline analysis aid.
- Python `difflib` (standard library) **[M]**; too slow on book-length character sequences, adequate on words.

Recommended method **[A]**:

1. **Use page anchors when the reference has them.** CCEL `<pb>` markers, Gutenberg HTML page-number spans, `{n}` markers, and Wikisource Page: transcriptions all give page-level ground truth **[O]** (1.2, 1.3). Page-level alignment removes most of the difficulty and localises failures.
2. **Otherwise anchor, then fill.** Tokenise both sides into words under the reading profile. Find words or 3–5-word shingles that occur exactly once on both sides; keep the longest increasing chain of them (patience-diff / RETAS idea). Between consecutive anchors run banded Needleman–Wunsch on words, then on characters inside substituted words.
3. **Classify what is left unaligned.**
   - Output-only spans that repeat across pages or are numeric → page furniture.
   - Output-only spans that match a reference-only span elsewhere (Smith–Waterman local alignment of the leftovers against each other) → **transposed block**: a moved footnote, a column read out of order.
   - Output-only spans with no match anywhere → **unsupported insertion** (hallucination candidate, 2.6).
   - Reference-only spans with no match → **omission**, unless they fall in reference front/back matter.
4. **Report four numbers, not one:** CER on aligned text; omission rate; unsupported-insertion rate; transposition count. An edition difference then shows up as paired small substitutions spread across the book, which is distinguishable from tool error only by tier (1.3), so do not compute strict CER on Tier C references.
5. Never let the scorer "fix" the output: no fuzzy threshold that forgives a whole-word substitution.

### 2.4 Structure metrics

- **Headings and table of contents.** READoc's suite scores headings two ways: edit-distance similarity of the concatenated headings, and tree edit distance (TEDS) between the two table-of-contents trees **[S]** (https://arxiv.org/html/2409.05137v3); the benchmark and its three-module suite (standardisation, segmentation, scoring) are described at https://arxiv.org/abs/2409.05137 **[O]**. The ICDAR Book Structure Extraction competitions scored extracted tables of contents from scanned books against ground truth for 967 books in 2013 **[S]** (https://pageperso.univ-lr.fr/antoine.doucet/StructureExtraction/); precision and recall over titles, levels and page links **[M]**.
  - For Rebind **[A]**: reference headings come from CCEL `div1`–`div4`, Gutenberg HTML `h2`/`h3`, Wikisource chapter pages. Match an output heading to a reference heading when normalised title similarity ≥ 0.9 and its position in the aligned text agrees; report precision, recall, level accuracy, and whether every `nav.xhtml` entry lands on the right place.
- **Footnote linking.** olmOCR-Bench has a `FootnoteTest`: a marker must appear as a superscript or `[^marker]`, with optional `appears_before_marker` and `appears_after_marker` text — https://raw.githubusercontent.com/allenai/olmocr/main/olmocr/bench/tests.py **[O]**.
  - For Rebind **[A]**: from references with inline notes (CCEL: 2,776 in NPNF1-03; Wikisource `<ref>`), build (anchor position, note text) pairs. Score: note recall (reference notes found), note-text CER, **anchor accuracy** (note attached within a few words of the right place), **link integrity** (every EPUB note reference resolves both ways), and spurious notes. Report body CER with notes removed, so a misplaced note is counted once, here.
- **Tables.** TEDS (tree edit distance between HTML table trees; code in the PubTabNet repository `src`; annotations under CDLA-Permissive-1.0) — https://github.com/ibm-aur-nlp/PubTabNet **[O]**, LICENSE.md **[O]**; formula TEDS = 1 − distance ÷ larger tree size **[M]**. OmniDocBench reports TEDS and structure-only TEDS-S **[O]**. GriTS (grid table similarity) is computed by Microsoft's table-transformer evaluation; MIT — https://raw.githubusercontent.com/microsoft/table-transformer/main/README.md **[O]**. Low priority for theology books; relevant to the chronological tables in Bibles **[A]**.
- **Reading order.** OmniDocBench: a reading-order module, which I take to be edit distance over the order of matched blocks (README seen **[O]**, exact metric line not confirmed). READoc: Kendall's-tau distance similarity at block and token level **[S]**. Vidal et al.: normalised Spearman footrule distance, and the WER-minus-bag-of-words-WER gap as a proxy — https://arxiv.org/abs/2301.05935 **[O]**. OCR-D cites Clausner et al. 2013 (penalty matrix over region-pair relations) — https://ocr-d.de/en/spec/ocrd_eval **[O]**. olmOCR-Bench: pairwise "A before B" tests **[O]**.
  - For Rebind **[A]**: the transposition count from 2.3 is the practical measure; add pairwise order tests across every column and page boundary of the two-column books.
- **Illustrations and captions [A].** For Gutenberg #46947: number of figures found versus 89, caption text CER on the 14 captions, and caption-attached-to-its-image accuracy.
- **Formatting.** olmOCR-Bench's `FormatTest` checks that a given text appears as "heading", "bold" or "italic" — `tests.py` **[O]**.

### 2.5 Unit-test style evaluation (olmOCR-Bench) and whether it suits books

What it is:

- "olmOCR-Bench works by testing various 'facts' about document pages … very simple, unambiguous, and machine-checkable, similar to a unit test"; it avoids edit distance because that can penalise a correct parse that differs from the reference and can under-weight a critical single-character change — https://raw.githubusercontent.com/allenai/olmocr/main/olmocr/bench/README.md **[O]**.
- Test classes in the README: text presence (fuzzy matching allowed), text absence (headers, footers, page numbers), natural reading order, table accuracy, math formula accuracy **[O]**. The source adds `baseline`, `format` and `footnote` types — https://raw.githubusercontent.com/allenai/olmocr/main/olmocr/bench/tests.py **[O]**.
- It "operates on single page PDFs"; output may be Markdown or plain text; Markdown syntax is ignored when matching **[O]**.
- Size: 1,403 PDFs and 7,010 tests — https://huggingface.co/datasets/allenai/olmOCR-bench **[O]**.

Does it suit books? **[A]**

- **Yes, as one of two layers.** It answers the questions a global CER cannot: is the running head gone, did the footnote attach, does column 1 precede column 2, did a heading become a heading. It tolerates reference-edition differences because each fact is chosen where the texts agree. It gives a regression suite that fails loudly.
- **Tests can be generated, not hand-written.** From a validated Wikisource page: presence tests from random sentences; absence tests from the transcription's header/footer (`<noinclude>` running heads **[O]**) and from "Digitized by Google"; order tests from sentence pairs straddling column and page breaks; footnote tests from each `<ref>`.
- **It is not enough alone.** It samples; a book has roughly 100,000 words, and fidelity to every word is the requirement. Fuzzy presence matching forgives exactly the one-word substitution that matters most. It is page-scoped, so it misses book-level faults: paragraphs broken at page turns, duplicated or dropped pages, chapter order, table of contents.
- **Conclusion:** full-text alignment metrics (2.3) for coverage and fidelity, plus generated unit tests for structure and furniture, plus a small hand-written set for the reference-less book (case b).

### 2.6 Measuring hallucination specifically

Evidence that ordinary metrics miss it:

- VLM errors often stay fluent even when wrong (paraphrase), producing plausible substitutions where traditional engines produce local noise; the authors measure grounding by comparing image-conditioned with image-free decoding distributions and by controlled image perturbations — https://arxiv.org/abs/2605.27750 **[O]**.
- VLMs "tend to rewrite [imperfect text] into a more plausible form"; FaithC4 has 1,455 pages with scrambled or substituted words; WER worsens under perturbation by up to 6.9 points for general VLMs, 0.1–3.4 for OCR-specialised VLMs, under 0.8 for traditional OCR; short words (4–6 characters) are rewritten most — https://arxiv.org/abs/2607.21617 **[O]**.
- On historical documents VLMs beat traditional OCR on CER/WER while showing orthographic normalisation, spurious content generation and meaning-changing substitutions, worst on named entities (paraphrase of the abstract) — https://arxiv.org/abs/2607.24077 **[O]**.
- "Over-historicization": models insert archaic characters from the wrong period; proposed metrics are Historical Character Preservation Rate and Archaic Insertion Rate; "Post-OCR correction degrades rather than improves performance" — https://arxiv.org/abs/2510.06743 **[O]**.
- CHAOS-Bench edits one character in two or three words per page and scores each edit as faithful, hallucinated or missing **[S]** (reported in https://arxiv.org/pdf/2612.04209; the paper said to introduce it, https://arxiv.org/abs/2607.04884, does not mention it in its abstract **[O]**).

Metrics to adopt:

1. **Dictionary-word novel rate against the reference.** "real dictionary words in the OCR that are absent from the gold", split into *modernisation* (within a small edit distance of a word on the page) and *fabrication* (no nearby gold word) — https://working-papers-in-critical-search.github.io/paper-004-ocr-benchmark/ **[O]**. This is the single most useful number for Rebind: a garbled non-word is visible to a reader; a wrong real word is not.
2. **Novel-word rate against a second reading (no reference needed) [A].** Every IA item already ships an independent OCR (`_djvu.txt`, `_hocr.html` **[O]**). For each page, count output words found neither in the conventional OCR of that page nor within edit distance 1–2 of any word in it. Run on every page of every book, reference or not; rank pages by it for human review. The same check works with two engines when one is a VLM.
3. **Unsupported-insertion rate [A]**: output spans left unaligned after 2.3 step 3, in words per 10,000, with page furniture and transpositions already removed.
4. **Run-on and loop detection.** olmOCR's baseline test fails output that ends in more than 30 repeats of any 1–5-gram, or that contains characters from disallowed scripts (CJK, emoji) — `tests.py` **[O]**. Add a length check **[A]**: output characters per page versus conventional-OCR characters per page, flagging ratios outside about 0.8–1.25.
5. **Normalisation ("silent correction") rate [A]**, after modernisation in metric 1 and HCPR/AIR **[O]**: on Tier A pages, list reference words that are archaic or irregular but correct ("shew", "connexion", "Augustin", Latin and Greek phrases, printer's errors kept by Wikisource) and count how many the output altered. The Gutenberg transcriber's note in #35110 ("Variations in spelling and hyphenation have been left as in the original") **[O]** makes such texts suitable.
6. **Canary pages [A]**, after FaithC4/CHAOS: pages where the correct reading is improbable — Latin quotations, proper names, numerals, Scripture references, blank and plate-only pages (the output must be empty or caption-only). Unit tests assert the exact string.
7. **Weight named entities and numbers [A]**, following the finding that such errors distort meaning while barely moving CER **[O]** (https://arxiv.org/abs/2607.24077): report error rate on capitalised words, numerals and citation strings separately.
8. **Do not average it away.** ParseBench-2 takes the minimum of a content score and a severity cap — https://arxiv.org/abs/2611.17400 **[O]**. For Rebind **[A]**: a page with any fabrication-class insertion fails, whatever its CER.

---

## Not done

Research was stopped before these were finished or could be verified.

- **Not started:** measuring the accuracy of any reference (no page of any reference was collated against its scan beyond spot passages); checking Latin Wikisource for a Clementine Vulgate transcription; looking for a hand-keyed gold sample for the *Summa Contra Gentiles*; rights outside the United States.
- **Left unconfirmed in tools:** dinglehopper's licence (Apache-2.0) is taken from its GitHub page and README badge, its licence file was downloaded but not read; the exact name of OmniDocBench's reading-order metric (I saw a reading-order module and "Edit_dist" in the same configuration block, not the line tying them together); quotations from arXiv abstracts and several web pages reached me through a summarising fetch tool, so wording inside quotation marks for those is as that tool reported it.
- **Aquinas Institute text of the *Summa Contra Gentiles*.** `aquinas.cc` is a JavaScript application and returned no text. I could not confirm whether its English is the 1924 wording unchanged or a revision, nor its footnotes or terms. The translator attribution to Shapcote comes from the publisher's store page only.
- **Clementine Text Project primary pages.** The original site returns 404 and the Bitbucket repository 410; the Wayback Machine refused automated access (HTTP 429). The edition basis is taken from Bible Gateway's description. I did not confirm that eBible.org's `latVUC` or the `mborders/vulgata` text derive from the project, and the project text's j-spelling is from memory.
- **sacred-texts.com Vulgate** (said in a snippet to derive from the project's public-domain files): HTTP 403.
- **An 1899 John Murphy Douay-Rheims scan:** not found on IA; only the 1914-copyright Murphy printings. Whether 1899 and 1914 share plates is unverified. How Gutenberg's Douay-Rheims places Challoner's annotations was not inspected.
- **Whether the 1887 Buffalo and 1890 New York issues of NPNF1 vol. 3 are plate-identical**, and from which printing CCEL actually keyed its text (its title page is the Eerdmans reprint's).
- **ECCO-TCP ↔ IA edition matches:** none established. The University of Michigan ECCO-TCP search returned HTTP 403; the GitHub API was rate-limited, so I used the raw catalogue file instead.
- **Exact copies behind Gutenberg #46947, #72411 and #35110:** credits name the Internet Archive (or, for #35110, nothing), not an identifier. Edition match rests on title pages. For #35110 the scan is the seventh edition and the text the sixth.
- **Wikisource totals are a snapshot** (31 Dec 2026) and "proofread" means one reader. I sampled four transcribed pages only; I did not measure their accuracy. I did not open the Wikisource licence page.
- **Catholic Encyclopedia scan `catholicencyclop01herbuoft`:** identifier taken from the Commons file description; I read its hOCR header but not its metadata record. `historicalworkso02bede`: hOCR header unreadable, OCR engine unknown.
- **Other IA copies of *Summa Contra Gentiles* Book 1** are from the search listing only.
- **Datasets seen only as snippets:** BLN600 (repository 403), RETAS (site timed out), Gutenberg–HathiTrust sentence corpus (repository 403), ICDAR 2017 post-OCR, ICDAR Book Structure Extraction (site timed out; HAL blocked by a bot check). Licences and sizes for these are as reported by search results.
- **Flexible Character Accuracy:** I found no open-source implementation; the paper itself was not opened.
- **CHAOS-Bench:** no primary source found; described only in other papers' snippets. READoc's heading and reading-order formulas are from a snippet of the paper body; only its abstract was opened.
- **ISRI tool names, TEDS formula, RapidFuzz/edlib/diff-match-patch feature claims, GT4HistOCR period coverage:** from memory; only licences and READMEs were opened.
- **Rights outside the United States** were not examined for any item; Chesterton's *St. Francis of Assisi* (1923) is the latest work listed.
