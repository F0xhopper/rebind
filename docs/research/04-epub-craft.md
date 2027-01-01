# 04 — EPUB craft: what a really well-made EPUB 3 contains, how the best producers do it, and what to build and validate with

Research date: **31 December 2026**. Scope: reflowable EPUB 3 made from scanned public-domain books (prose with footnotes, Latin, tables, verse, two-column Scripture, plates), read on e-ink devices fed from Calibre (Kobo, Kindle, KOReader).

## How to read this report

Every factual line ends with its source URL and one of these markers:

- **[OPENED]** — I fetched the page or file itself and read the passage. W3C specs were downloaded and the section extracted verbatim; GitHub repositories were cloned or read through raw-file URLs; the Kindle PDF was converted to text.
- **[SNIPPET]** — I saw only a search-result summary. Treat it as a lead, not a fact.
- **[TESTED]** — I ran the tool on this machine and looked at its output.
- **[JUDGEMENT]** — my recommendation built on the sourced facts. Not a fact from a source.

Where a source is a code comment (for example in the Standard Ebooks build script), it is one producer's field knowledge, not a vendor statement. I say so each time. Version numbers, dates and licences for packages were read from the registries' own metadata endpoints (PyPI, npm, crates.io) or from the repository's licence file; the table gives the human-readable project URL.

### Versions at a glance (all checked 31 Dec 2026)

| Thing | Current version / status | Date | Licence | Source |
|---|---|---|---|---|
| EPUB 3.3 | W3C Recommendation (re-published) | 13 Jan 2026 | W3C | https://www.w3.org/TR/epub-33/ [OPENED] |
| EPUB 3.4 | W3C Candidate Recommendation Draft, not yet a Recommendation | 18 Dec 2026 | W3C | https://www.w3.org/TR/epub-34/ [OPENED] |
| EPUB Reading Systems 3.3 / 3.4 | Recommendation / CR Draft | 17 Oct 2024 / 21 Jul 2026 | W3C | https://www.w3.org/TR/epub-rs-33/ , https://www.w3.org/TR/epub-rs-34/ [OPENED] |
| EPUB Accessibility 1.1 / 1.2 | Recommendation / CR Draft | 17 Oct 2024 / 11 Nov 2026 | W3C | https://www.w3.org/TR/epub-a11y-11/ , https://www.w3.org/TR/epub-a11y-12/ [OPENED] |
| EPUB Structural Semantics Vocabulary 1.1 | W3C Group Note | 28 May 2026 | W3C | https://www.w3.org/TR/epub-ssv-11/ [OPENED] |
| DPUB-ARIA 1.1 | W3C Recommendation | 12 Jun 2025 | W3C | https://www.w3.org/TR/dpub-aria-1.1/ [OPENED] |
| Standard Ebooks Manual of Style | 1.9.1 | repo HEAD 31 Oct 2026 | CC0 | https://standardebooks.org/manual/1.9.1 [OPENED]; https://github.com/standardebooks/manual [OPENED] |
| Standard Ebooks tools (`se`) | 4.1.2 | repo HEAD 30 Dec 2026 | GPL-3.0-or-later; templates CC0 | https://github.com/standardebooks/tools [OPENED] |
| EPUBCheck | 5.4.0 | 15 Sep 2026 | BSD-3-Clause | https://github.com/w3c/epubcheck [OPENED] |
| `epubcheck` Python wrapper | 5.4.0 | 10 Nov 2026 | BSD-3-Clause | https://pypi.org/project/epubcheck/ [OPENED] |
| Ace by DAISY | 1.4.6 | 24 Apr 2026 | MIT | https://github.com/daisy/ace [OPENED] |
| Calibre | 9.21.0 | 18 Dec 2026 | GPL-3.0 | https://github.com/kovidgoyal/calibre/blob/master/Changelog.txt [OPENED]; installed copy [TESTED] |
| kepubify | 5.1.0 | 7 Dec 2026 | MIT | https://github.com/pgaskin/kepubify [OPENED] |
| KOReader | v2026.07.2 | 2 Aug 2026 | AGPL-3.0 | https://github.com/koreader/koreader/releases.atom [OPENED] |
| Thorium Reader | 3.5.1 | date not read | BSD-3-Clause | https://github.com/edrlab/thorium-reader/releases.atom [OPENED] |
| Kindle Publishing Guidelines | 2026.3 | PDF dated 7 Oct 2026 | Amazon | https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf [OPENED] |
| Kobo EPUB Guidelines | no version number; last commit | 30 Jul 2026 | Kobo | https://github.com/kobolabs/epub-spec [OPENED] |
| Apple Books Asset Guide | 5.3.1 | Feb 2025 | Apple | https://help.apple.com/itc/booksassetguide/en.lproj/static.html [OPENED] |
| pandoc | 3.15 | 16 Dec 2026 | GPL-2.0-or-later | https://github.com/jgm/pandoc [OPENED], [TESTED] |
| EbookLib | 0.21 | 1 Nov 2026 | AGPL-3.0-or-later | https://pypi.org/project/EbookLib/ [OPENED] |

---

## 1. Standard Ebooks: how the best open producer does it

Unless a line says otherwise, manual lines in this section were read from a clone of the manual's source repository at commit `ffe9957` (31 Oct 2026), which the site publishes as Manual 1.9.1. Tool lines were read from a clone of the tools repository at commit `7ad0a97` (30 Dec 2026), version 4.1.2.

### 1.1 Licences

- The tools are `GPL-3.0-or-later` (`setup.py`, `license="GPL-3.0-or-later"`). — https://github.com/standardebooks/tools/blob/master/setup.py [OPENED]
- The ebook skeleton templates (`se/data/templates/`: `core.css`, `content.opf`, `toc.xhtml`, `endnotes.xhtml`, `compatibility.css`, `kobo.css`, `kindle.css`, and so on) carry their own `LICENSE.md`, which is CC0. So the CSS and OPF patterns can be reused in a project under any licence; the Python that applies them cannot be copied into a non-GPL project. — https://github.com/standardebooks/tools/tree/master/se/data/templates [OPENED]
- The manual text is CC0; only its build script is GPLv3. — https://github.com/standardebooks/manual [OPENED]
- The tools vendor parts of Calibre (for AZW3), the Kobo Touch Extended kepub code and KindleUnpack, each under its own licence, and ship `epubcheck.jar` and the Nu HTML checker jar. — https://github.com/standardebooks/tools/tree/master/se/vendor [OPENED]
- Requirements in `setup.py` and source: Python ≥ 3.14.4, Java ≥ 17 (`MINIMUM_REQUIRED_JAVA_VERSION = 17`). — https://github.com/standardebooks/tools [OPENED]

### 1.2 File and directory layout

- Source layout: `./src/mimetype`, `./src/META-INF/container.xml`, `./src/epub/content.opf`, `./src/epub/toc.xhtml`, `./src/epub/onix.xml`, `./src/epub/text/*.xhtml`, `./src/epub/css/{core.css,se.css,local.css}`, `./src/epub/images/`. Raw cover and title-page art (`cover.svg`, `titlepage.svg`, `cover.jpg`, `cover.source.*`) sits in a top-level `./images/`. `container.xml` points at `epub/content.opf`. — https://github.com/standardebooks/manual/blob/master/2-filesystem.rst [OPENED]
- File names: `chapter-N.xhtml`, `chapter-X-N.xhtml` for nested numbering, `part-N.xhtml`, `book-N.xhtml`; front and back matter are named for what they are (`preface.xhtml`, `endnotes.xhtml`, `loi.xhtml`); no leading zeros; images `illustration-N.*`. — https://github.com/standardebooks/manual/blob/master/2-filesystem.rst [OPENED]
- `core.css` is shared and never edited per book; book-specific rules go in `local.css`. — https://github.com/standardebooks/manual/blob/master/2-filesystem.rst [OPENED]

### 1.3 Book structure: title page, imprint, half title, ToC, colophon

- Order: title page first, imprint second, then front matter, half title, body, back matter, colophon second to last, Uncopyright last. There is no cover page in the reading flow. — https://github.com/standardebooks/manual/blob/master/3-the-structure-of-an-ebook.rst [OPENED]
- "A half title is required if there is any front matter in the book." The half title "marks the start of the body matter" and "lists the title of the book, but not the author". — https://github.com/standardebooks/manual/blob/master/3-the-structure-of-an-ebook.rst [OPENED]
- "In Standard Ebooks productions, the table of contents is omitted from the ebook's spine and is instead presented to the reader via their ereader's ToC feature." — https://github.com/standardebooks/manual/blob/master/3-the-structure-of-an-ebook.rst [OPENED]
- "Ebooks do not have footnotes, only endnotes. Footnotes are instead converted to endnotes." — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- Title page markup (template):

  ```html
  <section id="titlepage" epub:type="titlepage">
    <h1 epub:type="title">TITLE</h1>
    <p>By <b epub:type="z3998:author">AUTHOR</b>.</p>
    <img alt="" src="../images/titlepage.svg" epub:type="se:image.color-depth.black-on-transparent"/>
  </section>
  ```
  — https://github.com/standardebooks/tools/tree/master/se/data/templates [OPENED]
- Half title markup:

  ```html
  <section id="halftitlepage" epub:type="halftitlepage">
    <hgroup epub:type="fulltitle">
      <h2 epub:type="title">TITLE</h2>
      <p epub:type="subtitle">SUBTITLE</p>
    </hgroup>
  </section>
  ```
  — https://github.com/standardebooks/tools/blob/master/se/data/templates/halftitlepage-subtitle.xhtml [OPENED]
- Imprint is `<section id="imprint" epub:type="imprint">` and links to the transcription and to the page scans. Colophon is `<section id="colophon" epub:type="colophon">`. — https://github.com/standardebooks/manual/blob/master/6-standard-ebooks-section-patterns.rst [OPENED]

### 1.4 Navigation document (ToC and landmarks)

- The nav document is `toc.xhtml` and holds exactly two `<nav>` elements, `toc` then `landmarks`:

  ```html
  <body epub:type="frontmatter">
    <nav aria-labelledby="toc-title" id="toc" epub:type="toc">
      <h2 id="toc-title" epub:type="title">Table of Contents</h2>
      <ol/>
    </nav>
    <nav aria-labelledby="landmarks-title" id="landmarks" epub:type="landmarks">
      <h2 id="landmarks-title" epub:type="title">Landmarks</h2>
      <ol/>
    </nav>
  </body>
  ```
  — https://github.com/standardebooks/tools/blob/master/se/data/templates/toc.xhtml [OPENED]
- ToC entries start with Titlepage and Imprint and end with Colophon and Uncopyright. If there is a half title, the body entries nest in an `<ol>` under it. Entry text is built from the heading: ordinal, then `: `, then title; subtitles are dropped; roman numerals are tagged `<span epub:type="z3998:roman">I</span>`. — https://github.com/standardebooks/manual/blob/master/6-standard-ebooks-section-patterns.rst [OPENED]
- Landmarks list the start of the main text and the major reference sections, each `<a>` carrying `epub:type`:

  ```html
  <li><a href="text/chapter-1.xhtml" epub:type="bodymatter z3998:fiction">Book Title</a></li>
  <li><a href="text/endnotes.xhtml" epub:type="backmatter endnotes">Endnotes</a></li>
  ```
  — https://github.com/standardebooks/manual/blob/master/6-standard-ebooks-section-patterns.rst [OPENED]
- `se build-toc` generates the ToC from the headings in spine order, so the headings are the single source of truth. — https://github.com/standardebooks/tools/blob/master/se/commands/build_toc.py [OPENED]

### 1.5 Document skeleton, sections and headings

- Every content file opens:

  ```html
  <html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"
        epub:prefix="z3998: http://www.daisy.org/z3998/2012/vocab/structure/, se: https://standardebooks.org/vocab/1.0"
        xml:lang="en-US">
  ```
  with `<body epub:type="bodymatter z3998:fiction">` and one `<section id="chapter-1" epub:type="chapter">` inside. — https://github.com/standardebooks/tools/blob/master/se/data/templates/chapter-template.xhtml [OPENED]
- Semantics come first from the EPUB structural vocabulary, then `z3998:`, then the house `se:` vocabulary. — https://github.com/standardebooks/manual/blob/master/4-semantics.rst [OPENED]
- `h1` is used once, on the title page. All other headings start at `h2`. The level reflects the section's depth in the whole book, not in its file. — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- Ordinal plus title is one `<hgroup>`:

  ```html
  <hgroup>
    <h2 epub:type="z3998:ordinal z3998:roman">XI</h2>
    <p epub:type="title">Who Stole the Tarts?</p>
  </hgroup>
  ```
  Labels use `<span epub:type="se:label">Book</span> <span epub:type="z3998:ordinal z3998:roman">II</span>`. — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- Children of `<body>` are only `section`, `article` or `nav`. A file for a nested section carries a `data-parent` attribute so the book can be recomposed into one document. — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]

### 1.6 Endnotes: the exact pattern

- Reference in the text. The link sits after closing punctuation, is not wrapped in `<sup>`, and carries an `id` for the return link:

  ```html
  <p>… in the Eastern Ocean.<a href="endnotes.xhtml#note-1" id="noteref-1" epub:type="noteref">1</a> My work…</p>
  ```
  — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- The single endnotes file:

  ```html
  <body epub:type="backmatter">
    <section id="endnotes" epub:type="endnotes">
      <h2 epub:type="title">Endnotes</h2>
      <ol>
        <li id="note-1">
          <p>Note text. <a href="chapter-2.xhtml#noteref-1" epub:type="backlink">↩</a></p>
        </li>
      </ol>
    </section>
  </body>
  ```
  — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- The backlink is the last thing in the note's last `<p>`, preceded by exactly one space. If the note ends in verse or another non-prose block, the backlink gets its own `<p>`. — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- "When the last-mentioned source is in the previous endnote, Ibid. is replaced by the full reference … Since ebooks use popup endnotes, Ibid. becomes meaningless without context." — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- Styling of the reference: `a[epub|type~="noteref"]{ font-size: smaller; font-style: normal !important; vertical-align: super; }`. — https://github.com/standardebooks/tools/blob/master/se/data/templates/core.css [OPENED]
- `se renumber-endnotes` renumbers references and notes in reading order after edits. — https://github.com/standardebooks/tools/tree/master/se/commands [OPENED]
- The compatible build splits an endnotes file that has more than 600 notes. — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]

### 1.7 Verse, block quotes, letters

- Verse: a `<blockquote>` (or section) with `epub:type="z3998:poem"` (also `z3998:verse`, `z3998:song`, `z3998:hymn`). Each stanza is a `<p>`; each line is a `<span>` followed by `<br/>`; indented lines get `class="i1"`, `i2` and so on. — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- Verse CSS. This is the hanging-indent pattern: a long line that wraps is indented under itself.

  ```css
  [epub|type~="z3998:poem"] p{ text-align: initial; text-indent: 0; }
  [epub|type~="z3998:poem"] p > span{ display: block; padding-left: 1em; text-indent: -1em; }
  [epub|type~="z3998:poem"] p > span + br{ display: none; }
  [epub|type~="z3998:poem"] p + p{ margin-top: 1em; }
  p span.i1{ padding-left: 2em; text-indent: -1em; }
  ```
  — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- Omitted lines of verse: `<span class="elision">⋮</span>`. — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- Block quotes hold block-level children. A citation is a direct child `<cite>—Source</cite>`. Default CSS `blockquote{ margin: 1em 2.5em; }`. — https://github.com/standardebooks/manual/blob/master/5-general-xhtml-and-css-patterns.rst [OPENED]
- A paragraph that continues after an interrupting block quote gets `class="continued"` and no indent. — https://github.com/standardebooks/manual/blob/master/5-general-xhtml-and-css-patterns.rst [OPENED]
- Letters: `<blockquote epub:type="z3998:letter">`; dateline in `<header role="presentation"><p epub:type="se:letter.dateline">…<time datetime="1863-10-11">…</time></p></header>`; `epub:type="z3998:salutation"`; closing in `<footer role="presentation">` with `z3998:valediction` and `z3998:sender z3998:signature`; `z3998:postscript`. — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]

### 1.8 Tables

- Tables are real `<table>` elements with a `<tbody>`; header rows go in `<thead>` with `<th>`; row headers are `<th scope="row">` (or `rowgroup`); totals go in `<tfoot>`. — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- CSS: `margin: 1em auto;` (or `1em`), numeric columns `font-variant-numeric: tabular-nums; text-align: right;`. A ditto mark is `”` (U+201D). — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- No Standard Ebooks rule for tables too wide for a small screen was found in the manual. **Not found.** — https://github.com/standardebooks/manual [OPENED]

### 1.9 Images and captions

- Pattern:

  ```html
  <figure id="illustration-10">
    <img alt="An apple and a pear are arranged inside a bowl, which is resting on a table."
         src="../images/illustration-10.jpg" epub:type="z3998:photograph"/>
    <figcaption>The Monk’s Repast</figcaption>
  </figure>
  ```
  — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- `alt` is one or more full descriptive sentences ending in punctuation. It describes the picture; it does not repeat the caption or title. — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- CSS:

  ```css
  figure{ break-inside: avoid; margin: 1em 2.5em; }
  figure img{ display: block; margin: auto; max-height: 100vh; max-width: 100%; }
  figcaption{ font-size: smaller; font-style: italic; margin: 1em; text-align: center; }
  figure.full-page{ break-after: page; break-before: page; }
  ```
  — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- A book with illustrations gets a List of Illustrations, `loi.xhtml`, in the back matter: `<nav id="loi" epub:type="loi">` whose links point at the `<figure>` ids. `se build-loi` generates it. — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]

### 1.10 Foreign phrases, abbreviations, section breaks

- Foreign phrase: `<i xml:lang="fr">mon petit chou</i>`. Italics come from `<i>`; the language comes from `xml:lang`. Proper names are not italicised (use `<span xml:lang="…">` if the language still matters). Words found in Merriam-Webster are treated as English and not italicised. Unknown language is `und`. — https://github.com/standardebooks/manual/blob/master/8-typography.rst [OPENED]
- Block of foreign text: put `xml:lang` on the block and italicise by CSS:

  ```css
  @namespace xml "http://www.w3.org/XML/1998/namespace";
  blockquote[xml|lang]{ font-style: italic; }
  ```
  e.g. `<blockquote epub:type="z3998:verse" xml:lang="la">`. — https://github.com/standardebooks/manual/blob/master/8-typography.rst [OPENED]
- Abbreviations are `<abbr>` with a semantic where one exists: `epub:type="z3998:initialism"`, `z3998:acronym`, `z3998:name-title` (`<abbr epub:type="z3998:name-title">Mrs.</abbr>` followed by a no-break space), `z3998:given-name`, `se:compass`; `class="eoc"` when the abbreviation's full stop also ends the clause. CSS `abbr{ white-space: nowrap; }`. — https://github.com/standardebooks/manual/blob/master/8-typography.rst [OPENED]
- Section breaks are `<hr/>` and only mean a thematic break. CSS `hr{ border: none; border-top: 1px solid; height: 0; margin: 1.5em auto; width: 25%; }`. — https://github.com/standardebooks/manual/blob/master/5-general-xhtml-and-css-patterns.rst [OPENED]

### 1.11 Typography rules

- Quotation marks are curly. Adjacent quotation marks are separated by a hair space (U+200A). American punctuation style is used. — https://github.com/standardebooks/manual/blob/master/8-typography.rst [OPENED]
- Em dash U+2014, no spaces around it, preceded by a word joiner U+2060. En dash for numeric ranges. Two-em dash U+2E3A for a partly obscured word, three-em dash U+2E3B for a wholly obscured word. — https://github.com/standardebooks/manual/blob/master/8-typography.rst [OPENED]
- Ellipsis is the single glyph U+2026, preceded by a hair space (kept from breaking by word joiners). — https://github.com/standardebooks/manual/blob/master/8-typography.rst [OPENED]
- No-break space after titles such as `Mr.` and before `&`. — https://github.com/standardebooks/manual/blob/master/8-typography.rst [OPENED]
- **Ligatures.** "In general they are not used in modern English spelling, and are replaced with their expanded characters. Latin ligatures are for presentation only, so they are replaced as well, including in Latin publication names." "Words in non-English languages like French may use ligatures to differentiate words or pronunciations. In these cases, ligatures are retained." So `Œdipus` → `Oedipus`, `Archæology` → `Archaeology`, in English and in Latin. — https://github.com/standardebooks/manual/blob/master/8-typography.rst [OPENED]
- The tools apply this word by word: `se modernize-spelling` rewrites `Æneid` → `Aeneid`, `Cæsar` → `Caesar`, `Œdip` → `Oedip`, `æsthet` → `aesthet` and many more. — https://github.com/standardebooks/tools/blob/master/se/spelling.py [OPENED]
- **Long s (ſ): not found.** A search of the manual and of the tools' Python for `ſ`, "long s" and "long-s" returned nothing. Standard Ebooks states no policy. — https://github.com/standardebooks/manual , https://github.com/standardebooks/tools [OPENED]
- Bible citations: book name, then chapter and verse in Arabic numerals with a colon, `1 Corinthians 13:1`; ranges with an en dash, `Matthew 5:3–11`. — https://github.com/standardebooks/manual/blob/master/8-typography.rst [OPENED]
- Markup for Scripture *text* set with verse numbers: **not found** in the manual (the only Bible rules are for citations). — https://github.com/standardebooks/manual/blob/master/8-typography.rst [OPENED]
- "`text-align: initial;` is used instead of `text-align: left;` whenever it's necessary to explicitly set left-aligned text. This allows the reading system to opt to use" its own justification. — https://github.com/standardebooks/manual/blob/master/5-general-xhtml-and-css-patterns.rst [OPENED]

### 1.12 `core.css`

The whole default stylesheet is short. The parts that matter:

```css
body{ font-variant-numeric: oldstyle-nums; hyphens: auto; text-wrap: pretty; }
p{ margin: 0; text-indent: 1em; }
h1, h2, h3, h4, h5, h6{ break-after: avoid; break-inside: avoid; font-variant: small-caps;
  hyphens: none; margin: 3em 0; text-align: center; }
p.continued, h2 + p, h3 + p, hr + p, hgroup + p, p:first-child{ hanging-punctuation: first last; text-indent: 0; }
blockquote{ margin: 1em 2.5em; }
b, strong{ font-variant: small-caps; font-weight: normal; }
a[epub|type~="noteref"]{ font-size: smaller; font-style: normal !important; vertical-align: super; }
section[epub|type~="endnotes"] > ol > li{ margin: 1em 0; }
```
— https://github.com/standardebooks/tools/blob/master/se/data/templates/core.css [OPENED]

- What it leaves out is the lesson: no embedded font, no `font-family`, no `font-size` or margin on `body`, no `text-align` on `body`, no `line-height`. The reader's own settings win. — https://github.com/standardebooks/tools/blob/master/se/data/templates/core.css [OPENED]
- Dark mode is handled only for line art: `@media all and (prefers-color-scheme: dark){ @supports(filter: invert(100%)){ img[epub|type~="se:image.color-depth.black-on-transparent"]{ filter: invert(100%); } } }`. — https://github.com/standardebooks/tools/blob/master/se/data/templates/core.css [OPENED]

### 1.13 `content.opf` conventions

All read from the template — https://github.com/standardebooks/tools/blob/master/se/data/templates/content.opf [OPENED] — and manual chapter 9 — https://github.com/standardebooks/manual/blob/master/9-metadata.rst [OPENED]:

- `<package version="3.0" unique-identifier="uid" xml:lang="en-US">`; `<dc:identifier id="uid">` is a URL. — https://github.com/standardebooks/tools/blob/master/se/data/templates/content.opf [OPENED]
- `<dc:date>` is the first release of *this ebook*, and `<meta property="dcterms:modified">` its last change. The original print date is not put in `dc:date`. — https://github.com/standardebooks/tools/blob/master/se/data/templates/content.opf [OPENED]
- `<dc:title id="title">` with `<meta property="file-as" refines="#title">`. A book with a subtitle gets three `dc:title` elements (`id="title"`, `"subtitle"`, `"fulltitle"`) typed `main`, `subtitle` and `expanded` through `title-type`; a `short` title is added when the common title differs. — https://github.com/standardebooks/tools/blob/master/se/data/templates/content.opf [OPENED]
- `<dc:creator id="author">` with `file-as`, `<meta property="role" refines="#author" scheme="marc:relators">aut</meta>`, and `<link rel="schema:sameAs">` to Wikipedia and the Library of Congress name authority. Translators, artists, transcribers and producers are `dc:contributor` with MARC roles (`trl` with `display-seq`, `art`, `trc`, `bkp` and others). — https://github.com/standardebooks/tools/blob/master/se/data/templates/content.opf [OPENED]
- `<dc:subject id="subject-1">` with `authority` (LCSH) and `term` refinements; `dc:description`; `dc:language` for the main language only. — https://github.com/standardebooks/tools/blob/master/se/data/templates/content.opf [OPENED]
- **Two `<dc:source>` elements**: the transcription URL and the page-scan URL. — https://github.com/standardebooks/tools/blob/master/se/data/templates/content.opf [OPENED]
- `<meta property="belongs-to-collection" id="collection-1">` with `collection-type` (`series` or `set`) and `group-position`. — https://github.com/standardebooks/tools/blob/master/se/data/templates/content.opf [OPENED]
- Accessibility block: `<meta id="conformance-statement" property="dcterms:conformsTo">EPUB Accessibility 1.1 - WCAG 2.2 Level AA</meta>`, `a11y:certifiedBy`, `schema:accessMode` textual, `schema:accessModeSufficient` textual, `schema:accessibilityFeature` (alternativeText, displayTransformability, readingOrder, structuralNavigation, tableOfContents, unlocked), `schema:accessibilityHazard` none, `schema:accessibilitySummary`. — https://github.com/standardebooks/tools/blob/master/se/data/templates/content.opf [OPENED]
- Manifest in alphabetical order, each `id` equal to the file's base name; `properties="nav"` on the ToC, `properties="cover-image"` on the cover, `properties="svg"` where a file contains SVG. — https://github.com/standardebooks/tools/blob/master/se/data/templates/content.opf [OPENED]

### 1.14 What the `se` tools do

Help strings and code read from https://github.com/standardebooks/tools/tree/master/se/commands [OPENED]:

| Command | What it does |
|---|---|
| `se typogrify` | "Apply some scriptable typography rules": smart quotes (via smartypants) plus many regex fixes for dashes, ellipses, hair spaces, word joiners, no-break spaces. |
| `se semanticate` | "Automatically add semantics": wraps abbreviations, titles, roman numerals, measurements and the like in the right `<abbr>`/`epub:type`. |
| `se clean` | "Prettify and canonicalize" XHTML, SVG and CSS. |
| `se lint` | "Check for various Standard Ebooks style errors": hundreds of checks on metadata, semantics, typography, CSS, file names. |
| `se build` | Builds the "compatible" `.epub` (and an "advanced" one); `--kobo` makes `.kepub.epub`; `--kindle` makes `.azw3`; `--check` runs EPUBCheck, the Nu HTML checker, and Ace if installed. |
| `se build-toc`, `build-manifest`, `build-spine`, `build-loi`, `build-ids` | Regenerate the nav document, manifest, spine, list of illustrations and element ids from the content. |
| `se renumber-endnotes` | Renumbers note references and notes in reading order. |
| `se modernize-spelling`, `se hyphenate` | Modernise archaic spelling and hyphenation; insert soft hyphens (pyphen). |
| `se create-draft --white-label` | Makes "a generic epub skeleton without Standard Ebooks branding". |

### 1.15 The compatibility build: a free catalogue of reader bugs

`se build` keeps a clean source and applies device fixes only at build time. The comments in `se_epub_build.py` record why. These are one producer's field notes, dated where the comment gives a date. — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]

- All readers: ARIA `role`s are added from `epub:type`; `xml:lang` is copied to `lang`; namespaced selectors such as `[epub|type~="…"]` are rewritten to classes; every `break-*` gets a `page-break-*` twin; `vw`/`vh` get `%` fallbacks; SVG is rendered to PNG and the cover to JPEG; MathML is flattened. — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]
- `↩` is written as `↩︎` (with U+FE0E) so iOS does not draw it as an emoji. — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]
- An NCX is generated from the nav document "for compatibility with older ereaders", plus a `<guide>` from the landmarks and the legacy `<meta name="cover" content="…"/>`. — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]
- Apple Books: "To get popup footnotes in iBooks, we have to add the `footnote` and `footnotes` semantic. Still required as of 2021-05." `<span>` and `<abbr>` are stripped from ToC entries because they cause "broken rendering in iOS 18+". Apple opens the book at a landmark and allows only one value per `epub:type` in landmarks. — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]
- Kobo (kepub): "Kobos don't support `break-*` CSS"; Kobo "doesn't support `@media` queries"; soft hyphens are not inserted because they break dictionary lookup; `↩` becomes `←` because Kobo fonts lack the glyph. And for notes: "Change `noteref` to `endnote` so that popup endnotes work in Kobo. Kobo doesn't understand `noteref`, only `endnote`." The code appends, giving `epub:type="noteref endnote"` on the `<a>`. The same comment warns that "a file that is referenced more than once in the ToC won't show popup endnotes". — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]
- Kindle (AZW3 through vendored Calibre): "Kindle doesn't go more than 2 levels deep for ToC, so flatten it." The endnotes file is rewritten for pop-ups: the `<ol>`/`<li>` wrappers are removed, the note `id` moves to the first `<p>`, and the backlink moves to the front of that `<p>` with the note number as its text, giving `<p id="note-1"><a href="chapter-2.xhtml#noteref-1">1</a>. Text…</p>`. — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]

**[JUDGEMENT]** This is the single most useful design lesson from Standard Ebooks: keep one clean, standards-first EPUB as the source of truth, and treat device quirks as build-time transforms that can be switched per target.

---

## 2. The EPUB 3 specification as it stands

### 2.1 Which version

- EPUB 3.3 is the current W3C Recommendation; the copy at the stable URL is dated 13 January 2026. — https://www.w3.org/TR/epub-33/ [OPENED]
- EPUB 3.4 exists as a Candidate Recommendation Draft dated 18 December 2026. It is not yet a Recommendation. — https://www.w3.org/TR/epub-34/ [OPENED]
- EPUBCheck 5.4.0 already checks EPUB 3 files against 3.4: "EPUB 3 publications are checked against the EPUB 3.4 specification". — https://github.com/w3c/epubcheck [OPENED]
- 3.4 changes that matter here (from its change log): AVIF (`image/avif`) and JPEG XL (`image/jxl`) become core image types; a `pageBreakSource` meta property replaces `source-of`; NCX, `<guide>`, `<meta name>` and font obfuscation are grouped as "outdated features"; `rendition:flow` is outdated. An HTML-syntax option was added in April 2025 and removed again on 11 November 2025, so content documents are still XHTML. — https://www.w3.org/TR/epub-34/ [OPENED]
- **[JUDGEMENT]** Write to 3.3, use nothing that 3.4 newly adds as a core type (no e-ink reader in section 3 documents AVIF or JPEG XL support), and validate with EPUBCheck 5.4.0. The `<package version="3.0">` attribute value stays `3.0` in both.

### 2.2 Required parts

- A file named `mimetype` must be the first file in the ZIP, contain exactly `application/epub+zip` with no padding or BOM, be stored uncompressed and unencrypted, and have no extra field in its ZIP header. — https://www.w3.org/TR/epub-33/#sec-zip-container-mime (§4.3.3) [OPENED]
- `META-INF/container.xml` names the package document. — https://www.w3.org/TR/epub-33/#sec-container-metainf-container.xml [OPENED]
- The package document needs `dc:identifier`, `dc:title`, `dc:language` and exactly one `dcterms:modified`: "The metadata section MUST contain exactly one dcterms:modified property … MUST be … YYYY-MM-DDThh:mm:ssZ … MUST express the last modification date in Coordinated Universal Time (UTC) and MUST terminate it with the "Z"". — https://www.w3.org/TR/epub-33/#sec-metadata-last-modified [OPENED]
- Exactly one manifest item has the `nav` property (cardinality "Exactly one"), and the navigation document "MUST include exactly one toc nav element". — https://www.w3.org/TR/epub-33/#sec-nav-prop , https://www.w3.org/TR/epub-33/#sec-nav-content-req [OPENED]
- Content documents are XHTML ("HTML documents that use the XML syntax"), media type `application/xhtml+xml`. — https://www.w3.org/TR/epub-33/#sec-core-media-types [OPENED]

### 2.3 Navigation document

- `toc` nav: required. Its order should follow the spine and the order of targets inside each document. — https://www.w3.org/TR/epub-33/#sec-nav-toc [OPENED]
- `page-list` nav: optional, at most one, a single flat `ol`. — https://www.w3.org/TR/epub-33/#sec-nav-pagelist [OPENED]
- `landmarks` nav: optional, at most one. Every `<a>` in it must have `epub:type`, and two entries may not give the same type for the same resource. The spec suggests `bodymatter` and `toc` entries. — https://www.w3.org/TR/epub-33/#sec-nav-landmarks [OPENED]
- A nav element that is in the spine but should not be shown can carry the `hidden` attribute. DAISY's example: `<nav epub:type="page-list" hidden="hidden">` with `<li><a href="georgia.xhtml#page752">752</a></li>`. — https://kb.daisy.org/publishing/docs/navigation/pagelist.html [OPENED]

### 2.4 Legacy `toc.ncx`, `<guide>` and `<meta name="cover">`

- "EPUB creators MAY include the legacy features … for compatibility purposes with EPUB 2 reading systems. EPUB 3 reading systems will not use these features". Validators are told not to warn about them. — https://www.w3.org/TR/epub-33/#sec-pkg-legacy [OPENED]
- 3.4 renames the class to "outdated features" and still lists `application/x-dtbncx+xml` as "The outdated NCX". — https://www.w3.org/TR/epub-34/#sec-core-media-types [OPENED]
- Who still wants them: Kobo says "If an NCX is included in an EPUB3, it will be ignored" but asks for the cover as `<meta name="cover" content="cover-image"/>`. — https://github.com/kobolabs/epub-spec [OPENED]
- Kindle accepts either a toc nav or an NCX as the logical ToC. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- Standard Ebooks ships NCX, `<guide>` and the legacy cover `meta` in its compatible build, and notes that the `name` attribute has to come before `content` for Nook. — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]
- pandoc 3.15 also writes `toc.ncx`, `<spine toc="ncx">` and a `<guide>` in its EPUB 3 output. — [TESTED] pandoc 3.15, 31 Dec 2026
- **[JUDGEMENT]** Include the NCX, a `<guide>` and the legacy cover `meta`. They are valid, cost a few kilobytes, and are what older ADE-based engines and Calibre's conversions fall back on.

### 2.5 Cover image

- The cover is declared with the manifest property `cover-image`, on zero or one item. — https://www.w3.org/TR/epub-33/#sec-cover-image [OPENED]
- Apple's example: `<item id="img1" href="cover-img.jpg" media-type="image/jpeg" properties="cover-image"/>`. — https://help.apple.com/itc/booksassetguide/en.lproj/static.html (5.3.1) [OPENED]

### 2.6 Media types

- Core types in 3.3: images GIF, JPEG, PNG, SVG, WebP; audio MP3, AAC in MP4, Opus in Ogg; CSS; fonts `font/ttf`, `font/otf`, `font/woff`, `font/woff2`; XHTML; JavaScript; NCX; SMIL. Where several media types are listed, the first is preferred. — https://www.w3.org/TR/epub-33/#sec-core-media-types [OPENED]
- 3.4 adds `image/avif`, `image/jxl`, Opus in MP4, and `application/x-font-ttf` as an accepted TrueType type. — https://www.w3.org/TR/epub-34/#sec-core-media-types [OPENED]
- Being a core type "does not mean that all reading systems will support the rendering of a resource". — https://www.w3.org/TR/epub-33/#sec-core-media-types [OPENED]
- Kindle accepts only JPEG and PNG reliably (SVG is partly rasterised); Kobo lists JPG, PNG, SVG and WebP. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) ; https://github.com/kobolabs/epub-spec [OPENED]
- **[JUDGEMENT]** Use JPEG for photographs and plates, PNG for line art, nothing else.

### 2.7 Fonts in the spec

- TrueType, OpenType, WOFF and WOFF2 are core types, so embedded fonts need no fallback. — https://www.w3.org/TR/epub-33/#sec-core-media-types [OPENED]
- Font obfuscation (§4.4) exists so that an embedded commercial font cannot be lifted straight out of the ZIP. It is "a method of obfuscation", not protection. — https://www.w3.org/TR/epub-33/#sec-font-obfuscation [OPENED]
- 3.4 classes font obfuscation as outdated, and EPUBCheck 5.4.0 reports its use at "usage" level. — https://www.w3.org/TR/epub-34/ ; https://github.com/w3c/epubcheck/releases/tag/v5.4.0 [OPENED]
- An openly licensed (OFL) font has no need of obfuscation, so this never has to be built. See 6.3. — [JUDGEMENT]

### 2.8 Footnote and endnote markup in the specs

- The vocabulary (EPUB SSV 1.1): `noteref` on an `<a>`; `footnote` "on the aside element when identifying a single footnote, or on descendants of sectioning content when identifying individual footnotes in a group"; `footnotes` and `endnotes` on a section; `backlink` on the return link. — https://www.w3.org/TR/epub-ssv-11/ [OPENED]
- **Deprecated in SSV 1.1:** `endnote`, `rearnote`, `note` (use `footnote`) and `rearnotes` (use `endnotes`). — https://www.w3.org/TR/epub-ssv-11/ [OPENED]
- DPUB-ARIA 1.1 mirrors: `role="doc-noteref"`, `doc-footnote`, `doc-endnotes`, `doc-backlink`. **`doc-endnote` is deprecated**: it is not a valid list item. `doc-endnotes` goes on the section that contains the list, not on the list, and the section must not contain `doc-footnote`. — https://www.w3.org/TR/dpub-aria-1.1/ [OPENED]
- DAISY's recommended footnote pattern:

  ```html
  <p>In that year<a href="#ft2f" role="doc-noteref" epub:type="noteref">2</a> there were 67 mills …</p>
  <aside id="ft2f" role="doc-footnote" epub:type="footnote">
    <p>2 The manufacturing statistics for 1900 …</p>
  </aside>
  ```
  and for endnotes: `<section epub:type="endnotes" role="doc-endnotes"><h2>End Notes</h2><ol><li><p>…</p></li></ol></section>`. "Do not apply [doc-footnote] to list items, as it will break the lists they belong to." — https://kb.daisy.org/publishing/docs/html/notes.html [OPENED]
- DAISY styles the reference with CSS, not `<sup>`: `a[role~='doc-noteref'] { vertical-align: super; line-height: normal; font-size: smaller; }`. — https://kb.daisy.org/publishing/docs/html/notes.html [OPENED]
- DAISY on backlinks: in a footnote the backlink comes before the note text (`<a href="#ref" role="doc-backlink" title="Go to note reference 1">1.</a>`); in a numbered endnote list it follows the text, in its own element. — https://kb.daisy.org/publishing/docs/html/notes.html [OPENED]
- **No EPUB specification defines pop-up footnotes.** A search of both Reading Systems specs (3.3 and 3.4) for "footnote", "noteref" and "pop-up" finds nothing; the core spec mentions footnotes only for media-overlay skipping. — https://www.w3.org/TR/epub-rs-33/ , https://www.w3.org/TR/epub-rs-34/ [OPENED]
- The working group's mailing list said the same in March 2025: the reading-system spec does not say what a pop-up footnote should do. — https://lists.w3.org/Archives/Public/public-pm-wg/2025Mar/0003.html [OPENED]
- So pop-ups are purely per-reader behaviour. Section 3.1 has the table. — [JUDGEMENT] from the two lines above

### 2.9 Page list and page break markers

- Marker:

  ```html
  <span id="page001" epub:type="pagebreak" role="doc-pagebreak" aria-label="1"/>
  ```
  Do not use `<a>` for it. — https://www.w3.org/TR/epub-a11y-tech-11/#pageBreakMarkers (§5.1.1) [OPENED]
- "The page number always reflects the page that is starting", and the marker goes at the start of that page's content wherever the printed number sat. Do not renumber markers if the digital order differs from print. — https://kb.daisy.org/publishing/docs/navigation/pagebreaks.html [OPENED]
- Where an inline element is not allowed, use a block: `<div role="doc-pagebreak" aria-label="page 24" id="pg24">24</div>`. — https://kb.daisy.org/publishing/docs/navigation/pagebreaks.html [OPENED]
- Page navigation is a SHOULD when the EPUB is the equivalent of a print edition, and once it is included: "An EPUB publication MUST include a page list", "EPUB creators MUST include links to all page break markers in the content", and creators "MUST identify that source in the package document metadata". Markers themselves are optional; where used they SHOULD cover every page reproduced from the source. — https://www.w3.org/TR/epub-a11y-11/#sec-page-nav (§3.4.1) [OPENED]
- The source is named with `<meta property="pageBreakSource">…</meta>` (a URN such as `urn:isbn:…`, or a text description such as "ACME Publishing, 1945, 2nd Edition, Softcover"). `pageBreakSource` is new in 3.4 and replaces `source-of`, which 3.4 moved to outdated on 1 October 2026. The W3C example is `<meta property="pageBreakSource">urn:isbn:9780375704024</meta>`. EPUBCheck accepts it. — https://www.w3.org/TR/epub-34/#sec-pageBreakSource ; https://www.w3.org/TR/epub-a11y-tech-11/#pageSource (§5.1.4) [OPENED]
- The matching metadata values are `pageBreakMarkers` ("Formerly printPageNumbers") and `pageNavigation`. — https://www.w3.org/community/reports/a11y-discov-vocab/CG-FINAL-vocabulary-20261210/ (Vocabulary 1.2, 10 Dec 2026) [OPENED]
- Who uses the page list: Kindle builds "Real Page Numbers" from the EPUB 3 page list (roman or arabic only, no "Page" prefix; it cannot be previewed by sideloading). Apple Books supports it. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) ; https://help.apple.com/itc/booksassetguide/en.lproj/static.html [OPENED]
- **[JUDGEMENT]** A scanned book knows every page boundary for free. Emit the markers and the page list; it is what makes a citation from the ebook checkable against the print edition.

---

## 3. Reading-system behaviour

### 3.1 Pop-up footnotes: who keys on what

No spec defines the behaviour (2.8), so every reader has its own trigger.

| Reader | What makes a note pop up | What happens to the note text in the flow | Source |
|---|---|---|---|
| **Apple Books** | Both halves are needed: `<a href="chapter.xhtml#myNote" epub:type="noteref">1</a>` and `<aside id="myNote" epub:type="footnote">Text in popup</aside>`. | An `<aside>` footnote is hidden from the page. A `<div>` or `<p>` with `epub:type="footnote"` pops up and also stays visible. | https://help.apple.com/itc/booksassetguide/en.lproj/static.html (5.3.1) [OPENED] |
| **Kindle** (KFX / Enhanced Typesetting, and KF8) | Bidirectional links are required. Preferred: `aside epub:type="footnote"` plus `a epub:type="noteref"`. "On some Kindle devices, such as Kindle Paperwhite, footnotes with bi-directional hyperlinks are displayed in a pop-up." | Stays where you put it; Amazon "strongly recommends placing the footnote text at the end of the chapter or book". | https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED] |
| **Kobo e-ink and iOS** | On iOS, any link using `epub:type` footnote/endnote pops up (Kobo says the attribute "is currently supported on Kobo's iOS platform"). On iOS **and e-ink**, a link without it pops up by heuristic when all four hold: (1) the `href` is `file#id` inside the EPUB; (2) the target node has nine or more characters of text; (3) the target node is at most 5000 characters; (4) the target comes after the link. | Stays in the flow. | https://github.com/kobolabs/epub-spec (30 Jul 2026) [OPENED] |
| **Kobo Desktop, Android, Windows** | No pop-up; the link is followed. | — | https://github.com/kobolabs/epub-spec [OPENED] |
| **KOReader** | A user setting ("Show footnotes in popup"), with heuristics in the engine: it trusts `role` and `epub:type` on link and target; otherwise the target must have an `id`, come after the link, not be a ToC target, not sit inside `h1`–`h6`, and be at most 10000 characters; the link should look like a note marker (superscript, or a number of up to three digits, or one or two letters). | By default notes marked as footnotes are *also* drawn at the foot of the page that holds the link ("in-page footnotes"); see 3.4. | https://github.com/koreader/koreader/blob/master/frontend/apps/reader/modules/readerlink.lua [OPENED] |
| **Thorium** | Any link with `noteref` semantics (`epub:type="noteref"` or `role="doc-noteref"`) opens a pop-up. | An `<aside>` with footnote semantics is hidden (`display: none`); endnote-typed content is not hidden. | https://github.com/edrlab/thorium-reader/issues/2833 (open, 3 Mar 2025; maintainer comments) [OPENED] |

Exact patterns the vendors publish:

- Kindle "Method 1 (preferred)":

  ```html
  <p>…hyperlinks.<sup><a id="source" href="#ft-1-1" epub:type="noteref">1</a></sup></p>
  <aside id="ft-1-1" epub:type="footnote">
  <p><a epub:type="noteref" href="#source">1.</a> This is the footnote text, which should be placed at the end of the chapter or book.</p>
  </aside>
  ```
  — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3, §11.3.11) [OPENED]
- Kindle "Method 2" (no `epub:type`):

  ```html
  <sup><a href="footnotes.html#fn1" id="r1">[2]</a></sup>
  …
  <p id="fn1"><a href="chapter01.html#r1">2.</a> This is the footnote text…</p>
  ```
  — same source [OPENED]
- Enhanced Typesetting lists `a[epub:type=noteref]` and `aside`/`div`/`p` with `[epub:type=footnote]` among supported selectors. — same source [OPENED]
- Kobo's own example is odd: it puts the type on the *linking* element: `<span id="fn0005fn" epub:type="footnote">Text linking to footnote or endnote.</span>`, and says "All links using the footnote or endnote attribute will display within a pop-up on Kobo's iOS platform." — https://github.com/kobolabs/epub-spec [OPENED]
- Standard Ebooks' kepub build does the matching thing: it appends `endnote` to the link, giving `<a … epub:type="noteref endnote">`, with the comment "Kobo doesn't understand `noteref`, only `endnote`", and warns that "a file that is referenced more than once in the ToC won't show popup endnotes". — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]
- Standard Ebooks' Apple fix: add `footnotes` to the endnotes section and `endnote footnote` to each note `<li>` ("Still required as of 2021-05"). — same source [OPENED]
- Standard Ebooks' Kindle fix: `<p id="note-1"><a href="chapter-2.xhtml#noteref-1">1</a>. Text…</p>`, no list wrapper, which is exactly Kindle's Method 2 shape. — same source [OPENED]
- pandoc 3.15 writes `<a href="#fn1" class="footnote-ref" id="fnref1" epub:type="noteref" role="doc-noteref">1</a>` and, at the end of the chapter file, `<section id="footnotes" … epub:type="footnotes"><aside epub:type="footnote" role="doc-footnote" id="fn1"><p>…</p></aside></section>`, with **no backlink**. — [TESTED] pandoc 3.15, 31 Dec 2026
- pandoc dropped EPUB 3 backlinks in 3.9 (3 Feb 2026) because with `aside` pop-ups "in some readers they cause a redundant number to appear". That output fails Amazon's bidirectional-link rule. — https://github.com/jgm/pandoc/blob/main/changelog.md [OPENED]

**[JUDGEMENT] One pattern that satisfies every trigger above.** Put each chapter's notes at the end of that chapter's file (same file, after the link), each note a block with its own `id`, a leading numbered backlink, and both vocabularies:

```html
<p>… the text.<a href="#fn-3-12" id="fnref-3-12" epub:type="noteref" role="doc-noteref">12</a> More text…</p>
…
<section epub:type="footnotes" aria-label="Notes">
  <aside id="fn-3-12" epub:type="footnote" role="doc-footnote">
    <p><a href="#fnref-3-12" epub:type="backlink" role="doc-backlink">12.</a> The note text.</p>
  </aside>
</section>
```

Why: Apple needs `noteref` + `aside`/`footnote`; Kindle needs both links and prefers the aside; Kobo's four heuristics are met (in-EPUB `file#id`, text ≥ 9 characters, ≤ 5000 characters, target after source); KOReader and Thorium trust the types. The cost: Apple and Thorium hide `aside` notes from the page, and KOReader shows them in-page as well. Two things to test on a real device before fixing the design: whether a Kobo needs `endnote` added to the link as Standard Ebooks found, and how a note longer than 5000 characters behaves (Kobo will not pop it up). A single book-end endnotes file, Standard Ebooks style, is the alternative; it needs the per-device rewrites listed in 1.15.

### 3.2 Kobo: kepub versus plain EPUB

- A sideloaded `.epub` is rendered by the Adobe (RMSDK) engine. Renaming to `.kepub.epub` switches to Kobo's own WebKit-based renderer. — https://github.com/kobolabs/epub-spec [OPENED]
- Kobo states support for EPUB 3.3, 3.2, 3.1, 3.0 and 2.0.1. — https://github.com/kobolabs/epub-spec [OPENED]
- **Calibre does the conversion for you.** Calibre 8.0.1 (21 Mar 2025): "calibre can now natively edit, view and convert KEPUB format files used by the Kobo. It also automatically converts EPUB to KEPUB when sending books to Kobo devices (can be configured by right clicking the kobo icon in calibre)." — https://github.com/kovidgoyal/calibre/blob/master/Changelog.txt [OPENED]
- The Kobo driver's option is on by default (`c.add_opt('kepubify', default=True)`), with further options to affect or disable hyphenation and to add per-device CSS. — https://github.com/kovidgoyal/calibre/blob/master/src/calibre/devices/kobo/driver.py [OPENED]
- What Calibre's kepubify step adds: Kobo style tweaks, the `div#book-columns > div#book-inner` wrappers, a `koboSpan` around each sentence, cover marking; optional hyphenation CSS (`-webkit-hyphens: auto` plus `-webkit-hyphenate-limit-*`), removal of widows/orphans rules and `@page` rules, and (since 8.4.0) an option for "better text justification at the cost of gaps in highlighting". — https://github.com/kovidgoyal/calibre/blob/master/src/calibre/ebooks/oeb/polish/kepubify.py , https://github.com/kovidgoyal/calibre/blob/master/Changelog.txt [OPENED]
- kepubify 5.1.0 (7 Dec 2026, MIT) is a separate Go program and library that "converts EPUBs to Kobo EPUBs" outside Calibre. — https://github.com/pgaskin/kepubify [OPENED]
- Kobo rules that bite on e-ink:
  - ToC: built from the toc nav; nesting is shown up to three deep on iOS and Android but **flattened on e-ink and Desktop**. — https://github.com/kobolabs/epub-spec [OPENED]
  - Landmarks are shown as ToC entries and trigger nothing (no "start reading here"). — same [OPENED]
  - **Page-break CSS is not supported on e-ink or Desktop at all**; a new HTML file is the reliable break. `page-break-inside: avoid` is unsupported on every Kobo platform. — same [OPENED]
  - Kobo inserts its own `div` and `span` elements, so bare `div{}` and `span{}` selectors are unsafe. Inline styles are advised against. — same [OPENED]
  - Font sizes in `%` can trigger bugs on e-ink and Desktop. Margins in `em` larger than 1–2 are advised against. — same [OPENED]
  - Cover: 3:4 ratio, in its own XHTML file, an `<img>` not a CSS background, and declared with `<meta name="cover" content="cover-image"/>`. — same [OPENED]
- Standard Ebooks adds, from experience: "Kobo doesn't support `@media` queries"; soft hyphens break Kobo dictionary lookup; "As of 2026-09, only kepub supports EPUB CFIs". — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]

### 3.3 Kindle

- **Formats.** Calibre's output formats are "AZW3, EPUB, DOCX, FB2, HTMLZ, KEPUB, OEB, LIT, LRF, MOBI, …". KFX is not among them, so a book sent by Calibre over USB arrives as AZW3 (KF8), without Enhanced Typesetting. — https://manual.calibre-ebook.com/faq.html (calibre 9.21.0) [OPENED]
- A third-party "KFX Output" Calibre plugin exists and is said to call Amazon's Kindle Previewer to do the conversion. — MobileRead forum threads, 2016–2024 [SNIPPET]
- **Send to Kindle** lists EPUB, PDF, HTML, RTF, TXT and the image formats JPEG, GIF, PNG and BMP among supported types; the web uploader takes files of 200 MB or smaller. MOBI and AZW are not in the list I read. — https://digprjsurvey.amazon.com/csad/help/node/G5WYD9SAF7PGXRNA (Amazon help node G5WYD9SAF7PGXRNA served from an Amazon mirror host; amazon.com itself returned 503) [OPENED]
- Calibre's FAQ: Amazon "will stop accepting MOBI files emailed to @kindle.com", so send EPUB; but "Amazon's EPUB intake is very flawed, they will reject a number of EPUB files that work everywhere else". — https://manual.calibre-ebook.com/faq.html [OPENED]
- Calibre's FAQ on AZW3: keep the generated end-of-file inline ToC, because without it "some features on the Kindle will not work, such as the Page Flip feature". — same [OPENED]
- Calibre's FAQ on covers: on the "ColorSoft and newer" Kindles sideloaded covers do not show unless the book is marked as a personal document, which in turn files it under Documents and breaks Whispersync. — same [OPENED]
- What Send to Kindle's converter keeps or drops (fonts, page list, pop-ups): **not found** in any Amazon source I could open.

Kindle Publishing Guidelines 2026.3 — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf [OPENED] for every line below:

- ToC: a logical ToC (toc nav or NCX) is required; "Kindle devices and applications support two levels of nesting". An HTML ToC page near the front is also expected, and the cover and ToC should be named in guide items or landmarks. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- Cover: marketing cover 2560 × 1600 recommended, JPEG, RGB; an internal cover image is mandatory for non-KDP books ("Amazon quality assurance will fail the book if the cover is too small"). — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- "The body text in a reflowable Kindle book … must be all defaults": default font size (1em) and line height, no imposed colour, no forced font face, no black or white background, and "must not have an imposed left/right margin or padding throughout the book". Margins on special blocks such as block quotes "should be specified as percentages rather than ems". — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- Paragraphs: "either indents or extra line spacing must be used"; `text-indent` "of no more than 4 ems"; "Avoid double-spacing between paragraphs." — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- **Spaces.** "The only supported spaces are the normal space, the non-breaking space (&amp;nbsp;), and the zero-width non-joiner (&amp;zwnj;). Use of any other space can break the selection, dictionary lookup, and line-wrap algorithms. Do NOT use Unicode format characters, as they may cause problems." This rules out hair spaces (U+200A), thin spaces and word joiners (U+2060) on Kindle. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- Images: JPEG or PNG; "minimum quality standard of 300 ppi for the intended display size", a full-page image at least 1200 × 1800 pixels; alt text on meaningful images, `alt=""` on decorative ones; "The maximum file size of an EPUB is 650 MB." — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- Page breaks: `page-break-before`/`-after` or a new HTML document. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- Fonts: OTF or TTF may be embedded; the reader can switch publisher fonts off. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- Real Page Numbers come from the EPUB 3 page list. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- Enhanced Typesetting gives "hyphenation and smoother word spacing", "kerning and ligatures", and drop-cap handling; it supports `hyphens: auto | manual` and `font-variant: normal | small-caps`; it **ignores** `page-break-inside`, `widows` and `orphans`; it "does not support nested tables" or negative margins. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- Standard Ebooks adds: a Kindle ignores a file that holds only an image unless there is some text in it, and Calibre's AZW3 conversion strips media queries. — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]

### 3.4 KOReader (crengine)

- Latest stable release is v2026.07.2 (2 Aug 2026); stable builds are described as monthly, so check again before relying on this. Licence AGPL-3.0. — https://github.com/koreader/koreader/releases.atom ; https://github.com/koreader/koreader [OPENED]
- Footnote pop-ups: see the table in 3.1. — https://github.com/koreader/koreader/blob/master/frontend/apps/reader/modules/readerlink.lua [OPENED]
- **In-page footnotes are on by default.** The style tweak `footnote-inpage_epub` is in `DEFAULT_GLOBAL_STYLE_TWEAKS` and matches `*[type~="note"], *[type~="endnote"], *[type~="footnote"], *[type~="rearnote"], *[role~="doc-note"], *[role~="doc-endnote"], *[role~="doc-footnote"], *[role~="doc-rearnote"]`. A note so marked is drawn at the bottom of the page that contains its reference, like a printed footnote. — https://github.com/koreader/koreader/blob/master/frontend/ui/data/css_tweaks.lua [OPENED]
- Engine default stylesheet for EPUB: body text justified; `p{ text-indent: 1.2em; margin: 0 }`; headings `hyphens: none`; `table{ font-size: 80% }`; `sup, sub{ font-size: 70% }`. — https://github.com/koreader/crengine/blob/master/cr3gui/data/epub.css [OPENED]
- The user can override most book CSS through style tweaks (widows and orphans, page breaks, justification, footnote appearance). — https://github.com/koreader/koreader/blob/master/frontend/ui/data/css_tweaks.lua [OPENED]
- **[JUDGEMENT]** KOReader is the one target where `epub:type="footnote"` on each note buys real printed-style footnotes for free. That is a strong reason to keep notes typed as `footnote` rather than as bare list items.

### 3.5 Apple Books

All from the Apple Books Asset Guide 5.3.1 — https://help.apple.com/itc/booksassetguide/en.lproj/static.html [OPENED]:

- The book opens at the landmark typed `ibooks:reader-start-page`, or else at the first spine item whose landmark is `bodymatter`, `acknowledgements`, `dedication`, `epigraph`, `foreword`, `preface`, `introduction` or `frontmatter`. Only one landmark of each type is honoured. — https://help.apple.com/itc/booksassetguide/en.lproj/static.html (5.3.1) [OPENED]
- Interior images "cannot exceed 5.6 million pixels"; cover art at least 1400 pixels on the shorter side. — https://help.apple.com/itc/booksassetguide/en.lproj/static.html (5.3.1) [OPENED]
- Font sizes in `em` or `%`; body text with no `font-size` or `1em`; unitless `line-height`. — https://help.apple.com/itc/booksassetguide/en.lproj/static.html (5.3.1) [OPENED]
- Embedded fonts need the `specified-fonts` layout option set to true, shown in the guide as `<meta property="ibooks:specified-fonts">true</meta>` in the package metadata; the reader can still pick another font and can always return to the book's own. — https://help.apple.com/itc/booksassetguide/en.lproj/static.html (5.3.1) [OPENED]
- Page breaks: use `page-break-after` at the end of a chapter rather than `page-break-before` at the start. — https://help.apple.com/itc/booksassetguide/en.lproj/static.html (5.3.1) [OPENED]
- "Apple Books supports font obfuscation." — https://help.apple.com/itc/booksassetguide/en.lproj/static.html (5.3.1) [OPENED]

### 3.6 Thorium

- Thorium Reader 3.5.1 is the latest stable release; BSD-3-Clause; desktop only. — https://github.com/edrlab/thorium-reader/releases.atom , https://raw.githubusercontent.com/edrlab/thorium-reader/develop/LICENSE [OPENED]
- Footnote behaviour as in 3.1. The maintainer called the hide-asides-but-not-endnotes inconsistency "not a bug per-se" and the issue is still open. — https://github.com/edrlab/thorium-reader/issues/2833 [OPENED]
- Thorium is a useful neutral desktop preview: free, standards-oriented, and strict about note semantics. — [JUDGEMENT]

### 3.7 Tables on a 6-inch screen

- Kobo: "Sometimes tables wider than four columns may not be readable in reflowable EPUB files, particularly on eInk devices … they can reformat or capture the tables as high-resolution images." — https://github.com/kobolabs/epub-spec [OPENED]
- Kindle: "Single columns of HTML text provide the best reading experience"; "Amazon recommends keeping tables below 100 rows and 11 columns"; with Enhanced Typesetting a Table Viewer opens "on tables with more than three columns by double-tapping on the table" and text "is redistributed if it does not fit on the page and is not cropped". If a table must be an image, split it and repeat the headers. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3, §11.5) [OPENED]
- Kindle accessibility guidance: use HTML tables with captions and header cells; avoid images of tables. — same [OPENED]
- Apple Books: "sizes large tables to fit within the width of the page. When a reader double taps the table, the table opens in a new web view … the reader can pan and zoom". — https://help.apple.com/itc/booksassetguide/en.lproj/static.html [OPENED]
- KOReader: tables are set at 80% font size by default. — https://github.com/koreader/crengine/blob/master/cr3gui/data/epub.css [OPENED]
- A sideloaded plain EPUB on a Kobo, and AZW3 on a Kindle, get no table viewer; what they do with an over-wide table: **not found** in a primary source.
- **[JUDGEMENT] Fallback ladder for a scanned table:** (1) up to about four columns: a real HTML table with `<thead>`, `<th scope>`, `<caption>`, smaller type, no fixed widths; (2) five or more columns, or long cell text: still a real table in the markup, but offer a second rendering — the table rotated into "record" form (one block per row, header as label) or split into two narrower tables with the key column repeated; (3) last resort: the cropped scan of the table as an image, at 300 ppi for its display size, with the full table text in `alt` or in an adjacent visually plain table, never the image alone.

### 3.8 Hyphenation and justification

- Kindle justifies by default and hyphenates under Enhanced Typesetting; a publisher can set `hyphens: auto` or `manual`. Headings need their alignment set or they are justified too. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- KOReader justifies body text by default and sets `hyphens: none` on headings. Hyphenation is "done by crengine according to user's hyphenation settings", and a built-in tweak can "Allow hyphenation on all text (except headings), in case the publisher has disabled it." How crengine picks the hyphenation language for a tagged foreign passage: **not found** in the files I read. — https://github.com/koreader/crengine/blob/master/cr3gui/data/epub.css ; https://github.com/koreader/koreader/blob/master/frontend/ui/data/css_tweaks.lua ; https://github.com/koreader/koreader/blob/master/frontend/apps/reader/modules/readerlink.lua [OPENED]
- Kobo: the Kobo guidelines say nothing on hyphenation; Calibre's kepub step can add hyphenation CSS and has a "prefer justification" switch. — https://github.com/kobolabs/epub-spec ; https://github.com/kovidgoyal/calibre/blob/master/Changelog.txt [OPENED]
- Apple: "insert soft hyphens into long words and especially into linked text and headings" to stop clipping. — https://help.apple.com/itc/booksassetguide/en.lproj/static.html [OPENED]
- Standard Ebooks sets `hyphens: auto` on `body` and `hyphens: none` on headings, never sets `text-align: justify`, and adds soft hyphens only in the Kindle build because they break Kobo dictionary lookup. — https://github.com/standardebooks/tools/blob/master/se/data/templates/core.css ; https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]
- Language tags are what any engine has to go on when choosing a hyphenation dictionary, so a Latin passage should carry `lang="la" xml:lang="la"`; untagged it can only be treated as English. Whether each target engine actually switches dictionary per passage was not verified. — [JUDGEMENT]

### 3.9 Small caps and drop caps

- Kobo: use real `font-variant: small-caps`, not a font-size trick, and ideally embed a font that has small-cap glyphs. — https://github.com/kobolabs/epub-spec [OPENED]
- Kindle Enhanced Typesetting supports `font-variant: small-caps`. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- KOReader/crengine small-caps support: **not found** in the files I read.
- Drop caps on Kindle: Amazon's sample is `font-size: 320%; float: left; margin-top: -0.3225em; margin-bottom: -0.3245em` under `@media amzn-kf8`, and Enhanced Typesetting re-interprets "most drop caps from existing source content". — same Kindle source [OPENED]
- **[JUDGEMENT]** Skip drop caps. They are the least portable effect in the list, they break dictionary lookup of the first word on some readers, and the reward is small on a 6-inch screen. Use small caps sparingly and only through `font-variant`.

### 3.10 Font embedding and obfuscation across readers

- Kobo: TTF, OTF and WOFF 1.0; obfuscated fonts supported since 2017; the reader must choose "Publisher Default" to see embedded fonts; default fonts may lack non-Latin glyphs, so "embed a font that contains the glyphs" or tell readers to pick Georgia. — https://github.com/kobolabs/epub-spec [OPENED]
- Kindle: OTF or TTF; the reader can turn publisher fonts off; body text "should not have a forced font face". — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- Apple: needs `specified-fonts` true; supports obfuscation. — https://help.apple.com/itc/booksassetguide/en.lproj/static.html [OPENED]
- Calibre: the "MOBI then back to EPUB" trick for Amazon's intake "will remove all advanced formatting, embedded fonts, etc." — https://manual.calibre-ebook.com/faq.html [OPENED]

### 3.11 Dark mode and colour

- Kobo: "avoid specifying background colors"; they hurt in sepia and night modes and on e-ink. — https://github.com/kobolabs/epub-spec [OPENED]
- Kindle: body text "must not have a black or white background color"; no imposed text colour; greys between `#666` and `#999`. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- Apple: transparent images with dark line work can vanish in night mode: "we suggest you use a JPEG with a white background". — https://help.apple.com/itc/booksassetguide/en.lproj/static.html [OPENED]
- Standard Ebooks inverts only black-on-transparent line art, inside `@media (prefers-color-scheme: dark)`, and gives transparent PNGs a white background in the compatible build. — https://github.com/standardebooks/tools/blob/master/se/data/templates/core.css [OPENED]
- **[JUDGEMENT]** Set no colours at all. Give scanned plates an opaque white (or paper-coloured) background baked into the image.

### 3.12 File size per XHTML chunk, ToC depth, page breaks

- Kobo: "10 MB of embedded content/each HTML file", 1 GB per EPUB. — https://github.com/kobolabs/epub-spec [OPENED]
- Calibre: `--flow-size` "Split all HTML files larger than this size (in KB) … The default of 260KB is the size required for Adobe Digital Editions". — https://manual.calibre-ebook.com/generated/en/ebook-convert.html (9.21.0) [OPENED]
- Apple: "about 10 MB of un-encoded image data per XHTML file". — https://help.apple.com/itc/booksassetguide/en.lproj/static.html [OPENED]
- Kindle: no per-file limit found; EPUB at most 650 MB. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- ToC depth: Kindle two levels; Kobo e-ink flat; Standard Ebooks flattens deeper ToCs for Kindle. — sources as in 3.2, 3.3 and 1.15 [OPENED]
- Page breaks: the only break every target honours is a new XHTML file. — https://github.com/kobolabs/epub-spec ; https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf [OPENED]
- **[JUDGEMENT]** One XHTML file per chapter (per section that starts a new page), each kept under about 250 KB of markup, splitting very long chapters at a section break. A plain `.epub` on a Kobo uses the Adobe engine, which is where the 260 KB figure comes from.

---

## 4. Accessibility

### 4.1 What EPUB Accessibility 1.1 requires

- Conformance means meeting WCAG 2 plus EPUB-specific requirements (discovery metadata, page navigation where applicable). A publication "MUST, for whichever version of WCAG 2 selected, meet the requirements of Level A, but it is strongly recommended that it meet the requirements of Level AA". — https://www.w3.org/TR/epub-a11y-11/ (Rec, 17 Oct 2024) [OPENED]
- Discovery metadata: `accessMode`, `accessibilityFeature` and `accessibilityHazard` MUST be present; `accessibilitySummary` and `accessModeSufficient` SHOULD. — https://www.w3.org/TR/epub-a11y-11/ §2.2 [OPENED]
- The conformance claim is a fixed-form string in `dcterms:conformsTo`:

  ```xml
  <meta property="dcterms:conformsTo" id="conf">EPUB Accessibility 1.1 - WCAG 2.2 Level AA</meta>
  <meta property="a11y:certifiedBy" refines="#conf">Name of evaluator</meta>
  ```
  Valid combinations are WCAG 2.0, 2.1 or 2.2 with Level A, AA or AAA. — https://www.w3.org/TR/epub-a11y-11/ [OPENED]
- Coming in 1.2 (CR Draft, 11 Nov 2026): `accessModeSufficient` becomes required and `accessMode` recommended; a new `a11y:contactEmail`. — https://www.w3.org/TR/epub-a11y-12/ (change log) [OPENED]
- The metadata block for a text book with described images:

  ```xml
  <meta property="schema:accessMode">textual</meta>
  <meta property="schema:accessMode">visual</meta>
  <meta property="schema:accessModeSufficient">textual</meta>
  <meta property="schema:accessibilityFeature">alternativeText</meta>
  <meta property="schema:accessibilityFeature">displayTransformability</meta>
  <meta property="schema:accessibilityFeature">readingOrder</meta>
  <meta property="schema:accessibilityFeature">structuralNavigation</meta>
  <meta property="schema:accessibilityFeature">tableOfContents</meta>
  <meta property="schema:accessibilityFeature">pageBreakMarkers</meta>
  <meta property="schema:accessibilityFeature">pageNavigation</meta>
  <meta property="schema:accessibilityHazard">none</meta>
  <meta property="schema:accessibilitySummary">…</meta>
  ```
  Property names and patterns from https://www.w3.org/TR/epub-a11y-11/ [OPENED]; value definitions from the vocabulary below.
- What each value promises (Schema.org Accessibility Properties for Discoverability Vocabulary 1.2, Community Group final report, 10 Dec 2026) — https://www.w3.org/community/reports/a11y-discov-vocab/CG-FINAL-vocabulary-20261210/ [OPENED]:
  - `alternativeText`: "Alternative text is provided for visual content". — https://www.w3.org/community/reports/a11y-discov-vocab/CG-FINAL-vocabulary-20261210/ [OPENED]
  - `displayTransformability`: the user can control display properties (colours, font family and size, spacing). — https://www.w3.org/community/reports/a11y-discov-vocab/CG-FINAL-vocabulary-20261210/ [OPENED]
  - `readingOrder`: "The ordering of the content in the markup matches its visual presentation". — https://www.w3.org/community/reports/a11y-discov-vocab/CG-FINAL-vocabulary-20261210/ [OPENED]
  - `structuralNavigation`: "The use of headings in the resource fully and accurately reflects the document hierarchy". — https://www.w3.org/community/reports/a11y-discov-vocab/CG-FINAL-vocabulary-20261210/ [OPENED]
  - `tableOfContents`: there is a ToC linking to the major sections. — https://www.w3.org/community/reports/a11y-discov-vocab/CG-FINAL-vocabulary-20261210/ [OPENED]
  - `pageBreakMarkers` ("Formerly printPageNumbers") and `pageNavigation`: static page markers, and a way to navigate to them. — https://www.w3.org/community/reports/a11y-discov-vocab/CG-FINAL-vocabulary-20261210/ [OPENED]
  - `longDescription`: descriptions for complex images and structures such as tables and diagrams. — https://www.w3.org/community/reports/a11y-discov-vocab/CG-FINAL-vocabulary-20261210/ [OPENED]
  - `unlocked`: no DRM. — https://www.w3.org/community/reports/a11y-discov-vocab/CG-FINAL-vocabulary-20261210/ [OPENED]
- A claim is a promise. Do not emit `alternativeText` unless every meaningful image really has alt text; an automatic pipeline should set these values from what it actually produced. — [JUDGEMENT]

### 4.2 Content rules that matter for a scanned book

- Heading hierarchy must be consistent across the whole publication, even though it is split into files. — https://www.w3.org/TR/epub-a11y-tech-11/ (Note, 13 Mar 2025) [OPENED]
- Language: `xml:lang` on the `<package>` element, `dc:language` for the publication, and `lang`/`xml:lang` on each content document and on every passage in another language. Content documents do not inherit the package language. — https://www.w3.org/TR/epub-a11y-tech-11/ ; https://www.w3.org/TR/epub-33/#sec-opf-dclanguage [OPENED]
- The ToC order must match the reading order. Lists of illustrations and tables belong in their own nav, not at the end of the ToC. — https://www.w3.org/TR/epub-a11y-tech-11/ [OPENED]
- Alt text: Kindle asks for under 140 characters on meaningful images and `alt=""` on decorative ones. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- Standard Ebooks' rule is stricter in style: full descriptive sentences that describe the picture and do not repeat the caption. — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- Reading order: a two-column page (Scripture, indexes) must be linearised in true reading order in the markup. This is what the `readingOrder` value claims. — https://www.w3.org/community/reports/a11y-discov-vocab/CG-FINAL-vocabulary-20261210/ [OPENED]
- Tables: real header cells and captions. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3, accessibility section) [OPENED]

### 4.3 The European Accessibility Act

- "The EAA was enacted on 27 June 2019 to be forced from 28 June 2025." It covers e-books and the reading software, e-readers and shops that deliver them. — https://www.w3.org/TR/epub-a11y-eaa-mapping/ (W3C Group Note, 28 Aug 2025) [OPENED]
- The e-book requirements in Annex I Section IV(f), as quoted by W3C: (i) synchronised text and audio where audio is included; (ii) "e-book digital files do not prevent assistive technology from operating properly"; (iii) "access to the content, the navigation of the file content and layout including dynamic layout, the provision of the structure, flexibility and choice in the presentation of the content"; (iv) alternative renditions and interoperability with assistive technology; (v) "making them discoverable by providing information through metadata about their accessibility features"; (vi) DRM must "not block accessibility features". — same [OPENED]
- W3C's mapping says each of these is satisfied by EPUB Accessibility 1.1 plus WCAG (it cites the toc nav, page navigation, WCAG 1.3 and 1.4.10 Reflow for item iii, and the discovery metadata for item v). — same [OPENED]
- Exemptions can be declared in metadata with the `a11y:exemption` property; values include `eaa-microenterprise`, `eaa-disproportionate-burden` and `eaa-fundamental-alteration`. The Act's definition of a microenterprise is quoted as "an enterprise which employs fewer than 10 persons and which has an annual turnover not exceeding EUR 2 million or an annual balance sheet total not exceeding EUR 2 million", and "Microenterprises providing services shall be exempt". — https://www.w3.org/TR/epub-a11y-exemption/ (W3C Group Note, 4 Feb 2026) [OPENED]
- pandoc added default accessibility metadata to its EPUB output in 3.1.12 "to ensure that pandoc's EPUBs conform to the EU Accessibility Act requirements". — https://github.com/jgm/pandoc/blob/main/changelog.md [OPENED]
- Whether the Act applies to a person converting public-domain scans for their own reading: **not found**. I could not open the directive text itself (EUR-Lex returned an empty page to automated fetches). The practical point does not depend on the answer: the EAA made EPUB Accessibility 1.1 with WCAG AA the working definition of a properly made ebook, and every item it asks for is something the owner wants anyway. — [JUDGEMENT]

### 4.4 Ace by DAISY

- Version 1.4.6 (24 Apr 2026), MIT. Install with `npm install @daisy/ace -g`. The published package requires Node ≥ 20; the README on the development branch (1.4.7 alpha) says Node 24.9 or higher. — https://github.com/daisy/ace ; https://registry.npmjs.org/@daisy/ace [OPENED]
- Run: `ace -o out book.epub` (`Usage: ace [options] <input>`). It saves a JSON report and an HTML report in the output directory. `-E, --exiterror2` makes it "exit process with code 2 when fail", which is what a build script needs. `-f` overwrites an existing report; `-T` sets the per-document timeout (default 240000 ms). — https://daisy.github.io/ace/docs/cli/ [OPENED]
- "Under the hood, Ace currently runs the axe engine for automated testing of HTML" (packaged as `@daisy/axe-core-for-ace`); its documentation lists separate "HTML Rules" and "EPUB Rules", and the JSON report has outline and data sections. — https://github.com/daisy/ace ; https://daisy.github.io/ace/docs/report-json/ [OPENED]
- "Only a limited portion of accessibility checks can be automated, and therefore Ace is just a helper tool to assist in a broader, human-driven, evaluation process." — https://github.com/daisy/ace [OPENED]
- Standard Ebooks runs Ace in `se build --check` when it is installed, and filters two known false positives (private-use language tags; a `role` conflict with EPUBCheck on `<article>`). — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]

---

## 5. Validation and build tools

### 5.1 EPUBCheck

- Version 5.4.0, released 15 September 2026. Licence: BSD 3-Clause. — https://github.com/w3c/epubcheck ; https://github.com/w3c/epubcheck/releases/tag/v5.4.0 [OPENED]
- "EPUB 3 publications are checked against the EPUB 3.4 specification." 5.4.0 added support for the 3.4 Candidate Recommendation, reports font obfuscation as an outdated feature at usage level, and added a `--maxOfEachMessage` option. — same [OPENED]
- It "can be run as a standalone command-line tool or used as a Java library" (Maven `org.w3c:epubcheck`). Command line: `java -jar epubcheck.jar book.epub`; `--json output.json` writes a machine-readable report. — https://github.com/w3c/epubcheck (README) [OPENED]
- Java requirement: the sources disagree. The installation page says "EPUBCheck requires Java 7 or a later version"; the README says building needs JDK 1.7 or above; the project's `pom.xml` on the main branch sets `<java.version>1.8</java.version>`. Treat Java 8 as the floor and use any current JRE. — https://www.w3.org/publishing/epubcheck/docs/installation/ ; https://github.com/w3c/epubcheck/blob/main/pom.xml [OPENED]
- This machine has **no Java runtime** (`java -version` → "Unable to locate a Java Runtime"). A JRE is a real install step for the project. — [TESTED] 31 Dec 2026
- From Python, two routes:
  - The `epubcheck` wrapper on PyPI, version 5.4.0 (10 Nov 2026), BSD-3-Clause, Python ≥ 3.10. It bundles the jar; "You must have Python & Java installed". 

    ```python
    from epubcheck import EpubCheck

    result = EpubCheck("/path/to/book.epub")
    print(result.valid)
    print(result.messages)
    ```
    Also `uvx epubcheck /path/to/book.epub` with no install. — https://github.com/titusz/epubcheck ; https://pypi.org/project/epubcheck/ [OPENED]
  - `subprocess.run(["java", "-jar", jar, epub, "--json", out])` and read the JSON. No extra dependency, and the jar version is pinned by the project rather than by a wrapper. — [JUDGEMENT]
- Standard Ebooks bundles the jar and also runs the Nu HTML checker over each content file, ignoring its complaints about `epub:` attributes. — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]

### 5.2 Ace

See 4.4. In short: `ace -E -o out book.epub`, Node 20 or later, MIT, JSON and HTML reports. — https://daisy.github.io/ace/docs/cli/ [OPENED]

### 5.3 Kindle Previewer

- Amazon's current tool is Kindle Previewer 4: "Kindle Previewer 4 features a modernized interface with regular updates." It runs on Windows 10 (64-bit) and later and on macOS 12 and later (Intel or Apple Silicon). It opens `.epub`, `.htm`, `.html`, `.xhtml`, `.opf`, `.kpf`, `.doc` and `.docx`, and previews Enhanced Typesetting for reflowable books. — https://kdp.amazon.com/en_US/help/topic/G202131170 [OPENED]
- The Kindle Publishing Guidelines 2026.3 also name Kindle Previewer 4 ("KPR4") as the preview tool. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf [OPENED]
- Exact current build number: **not found**. Third-party download mirrors show 3.x numbers (3.103.0, 3.99.0), which may be stale. — winget and FileHorse listings [SNIPPET]
- A command-line mode for Previewer 4: **not found** on the pages I opened.
- **[JUDGEMENT]** Previewer is a manual, GUI check and the only free way to see Enhanced Typesetting (the Kindle table viewer, pop-ups, hyphenation) without a device. Make it a human step in the release checklist, not part of the automated build.

### 5.4 Calibre as a test tool

- `ebook-convert` 9.21.0 is installed on this machine, as is pandoc 3.15. EPUBCheck, Ace, kepubify and the `se` tools are not. — [TESTED] 31 Dec 2026
- `ebook-convert book.epub book.kepub` and `book.azw3` reproduce what Calibre will send to a Kobo or a Kindle, so the build can produce and inspect those files without a device. Output formats listed: AZW3, EPUB, KEPUB, MOBI and others. — https://manual.calibre-ebook.com/faq.html ; https://manual.calibre-ebook.com/generated/en/ebook-convert.html (9.21.0) [OPENED]
- `ebook-meta book.epub` prints the metadata Calibre reads (title, authors, series, languages, published date); it makes section 7 testable in a script. — [TESTED] Calibre 9.21.0 on this machine, 31 Dec 2026; see the end of section 7

### 5.5 Libraries that write EPUB, and their licences

| Library | Language | Version (date) | Licence | Notes | Source |
|---|---|---|---|---|---|
| EbookLib | Python | 0.21 (1 Nov 2026) | **AGPL-3.0-or-later** | Reads and writes EPUB 2/3; Python ≥ 3.10. | https://pypi.org/project/EbookLib/ ; https://github.com/aerkalov/ebooklib [OPENED] |
| pandoc | Haskell binary | 3.15 (16 Dec 2026) | **GPL-2.0-or-later** | `-t epub3`; rich YAML metadata; own stylesheet and note markup. | https://github.com/jgm/pandoc [OPENED], [TESTED] |
| Standard Ebooks tools | Python | 4.1.2 (repo 30 Dec 2026) | **GPL-3.0-or-later** (templates CC0) | Whole production toolchain; Python ≥ 3.14.4, Java ≥ 17. | https://github.com/standardebooks/tools [OPENED] |
| mkepub | Python | 1.2.2 (17 Jan 2026) | MIT | Minimal EPUB 3 writer. | https://pypi.org/project/mkepub/ [OPENED] |
| pypub3 | Python | 2.0.9 | MIT | HTML-to-EPUB helper. | https://pypi.org/project/pypub3/ [OPENED] |
| epub-utils | Python | 0.1.0a1 | Apache-2.0 | Alpha; inspection rather than writing. | https://pypi.org/project/epub-utils/ [OPENED] |
| epub-builder | Rust | 0.9.0 (20 Dec 2026) | MPL-2.0 | | https://crates.io/crates/epub-builder [OPENED] |
| go-epub | Go | version not retrieved | MIT | | https://github.com/go-shiori/go-epub [OPENED] |
| epub-gen-memory, nodepub, @lesjoursfr/html-to-epub, @storyteller-platform/epub | JS | 1.1.2, 5.1.1, 6.2.3, 1.1.0 | MIT | | https://registry.npmjs.org/ (package metadata) [OPENED] |
| kepubify | Go | 5.1.0 (7 Dec 2026) | MIT | EPUB → KEPUB only. | https://github.com/pgaskin/kepubify [OPENED] |
| Blitz (CSS framework for ebooks) | CSS | end of life 1 July 2020 | MIT | Useful to read, not to depend on. | https://github.com/FriendsOfEpub/Blitz [OPENED] |

What pandoc 3.15 actually emits for EPUB 3 — [TESTED] 31 Dec 2026, a two-paragraph test file:

- Files: `mimetype`, `META-INF/container.xml`, `META-INF/com.apple.ibooks.display-options.xml`, `EPUB/content.opf`, `EPUB/nav.xhtml`, `EPUB/toc.ncx`, `EPUB/styles/stylesheet1.css`, `EPUB/text/title_page.xhtml`, `EPUB/text/ch001.xhtml`. — [TESTED] pandoc 3.15
- Metadata: `title-type` main and subtitle, `marc:relators` role, `belongs-to-collection` with `collection-type` series and `group-position`, `dcterms:modified`, and a default accessibility block (`accessMode` textual, `accessModeSufficient` textual, features alternativeText/readingOrder/structuralNavigation/tableOfContents, hazard none). It claims `alternativeText` by default whether or not the images have alt text. It writes `dc:date` as the build time. — [TESTED] pandoc 3.15
- Nav: toc nav with `role="doc-toc"`, and a landmarks nav holding only the title page. No `bodymatter` landmark. — [TESTED] pandoc 3.15
- Notes: `aside epub:type="footnote"` at the end of the chapter file, no backlinks (3.1). — [TESTED] pandoc 3.15
- Stylesheet: a CSS reset plus `html{ line-height: 1.2; font-family: Georgia, serif; color: … }`, `@page{ margin: 10px }` and `light-dark()` colours. That forces a font, a line height and colours on body text, against the Kindle and Kobo guidance in 3.3 and 3.11. It can be replaced with `--css`. — [TESTED] pandoc 3.15

### 5.6 Hand-write the container, or use a library?

**[JUDGEMENT]** Hand-write it. The reasons, each resting on a fact above:

1. **The container is small.** The required parts are a `mimetype` entry stored first and uncompressed, `META-INF/container.xml`, one package document, one nav document, and the content (2.2). Standard Ebooks writes its ZIP in one short function over Python's `zipfile`: `mimetype` with `ZIP_STORED`, everything else `ZIP_DEFLATED`, through the `repro_zipfile` package so the archive is byte-for-byte reproducible. — https://github.com/standardebooks/tools/blob/master/se/epub.py [OPENED]
2. **Licence freedom.** The two capable Python-reachable options are AGPL (EbookLib) and GPL (pandoc, `se`). An open-source tool that imports EbookLib must be AGPL-compatible; shelling out to the pandoc binary avoids linking but still makes pandoc a runtime dependency. The MIT libraries (mkepub and the like) are too thin to express the metadata, landmarks, page list and note markup this project needs. Templates from Standard Ebooks are CC0 and can be copied outright (1.1).
3. **Every quality decision lives in the markup, not the ZIP.** Note patterns, `epub:type` and `role`, page-break markers, the page list, landmarks, heading levels, `xml:lang`, the OPF refinements — these are exactly the things libraries either do their own way (pandoc's notes, stylesheet and landmarks, 5.5) or do not do at all.
4. **Device variants are transforms of one source.** Section 1.15 shows the proven design: one clean EPUB, then per-target rewrites. That needs an XML tree (lxml) and templates, not an EPUB library.
5. **Validation covers the risk.** The usual argument for a library is that it gets the fiddly rules right. EPUBCheck 5.4.0 in the build, plus Ace, catches those errors mechanically (5.1, 5.2).

What a library is still good for: *reading* other people's EPUBs in tests, and pandoc as a comparison oracle ("does our output carry at least the metadata pandoc's does?").

---

## 6. Typography for reflowable e-ink

### 6.1 A default stylesheet: what to set and what to leave alone

- Leave to the reader: font family, font size, line height, page margins, text colour, background, and body justification. Kindle requires body text to "be all defaults" with no "imposed left/right margin or padding throughout the book". — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3, §11.3.2) [OPENED]
- Standard Ebooks' `core.css` sets none of those on `body`. — https://github.com/standardebooks/tools/blob/master/se/data/templates/core.css [OPENED]
- Relative units only. Apple: font sizes "in em or %", unitless `line-height`. Kindle: left/right margins on special blocks in `%`, top/bottom in `em`. Kobo: `em` margins larger than 1–2 grow badly at large font sizes, and `%` font sizes can trigger bugs on e-ink. — https://help.apple.com/itc/booksassetguide/en.lproj/static.html ; https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf ; https://github.com/kobolabs/epub-spec [OPENED]
- So: font sizes in `em` (satisfies Apple, avoids Kobo's `%` bug); horizontal margins on block quotes and verse small (Standard Ebooks uses `2.5em`; Kindle would prefer `%`). The two vendor rules pull in different directions; `margin: 1em 5%` is the form that offends neither. — [JUDGEMENT]
- Paragraphs: indent, not spacing. `p{ margin: 0; text-indent: 1em; }`, and no indent on the first paragraph after a heading or break. — https://github.com/standardebooks/tools/blob/master/se/data/templates/core.css [OPENED]
- Kindle accepts either "indents or extra line spacing", indent at most 4em, and says "Avoid double-spacing between paragraphs." KOReader's own default is `text-indent: 1.2em` with zero margins. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf ; https://github.com/koreader/crengine/blob/master/cr3gui/data/epub.css [OPENED]
- Alignment: do not set `text-align: justify` on body text; where left alignment must be forced (verse, tables), Standard Ebooks writes `text-align: initial` so the reader's choice still applies. Kindle justifies by default, so headings and verse need an explicit alignment. — https://github.com/standardebooks/manual/blob/master/5-general-xhtml-and-css-patterns.rst ; https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf [OPENED]
- Headings keep with next: `break-after: avoid; break-inside: avoid;` plus `page-break-*` twins, and `hyphens: none`. — https://github.com/standardebooks/tools/blob/master/se/data/templates/core.css ; https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]
- How far that works: Kobo e-ink ignores all page-break CSS; Kindle Enhanced Typesetting ignores `page-break-inside`, `widows` and `orphans`. Treat these rules as hints that help on Apple, Thorium and KOReader only. — https://github.com/kobolabs/epub-spec ; https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf [OPENED]
- Widows and orphans: `core.css` does not set them; Calibre's kepub step offers to strip them; KOReader exposes them as user tweaks. Not worth setting. — https://github.com/standardebooks/tools/blob/master/se/data/templates/core.css ; https://github.com/kovidgoyal/calibre/blob/master/src/calibre/ebooks/oeb/polish/kepubify.py ; https://github.com/koreader/koreader/blob/master/frontend/ui/data/css_tweaks.lua [OPENED]
- Figures: `figure{ break-inside: avoid; }`, `img{ max-width: 100%; max-height: 100vh; }` (with a `%` fallback for engines without viewport units). — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst ; https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]
- Avoid bare `div{}`/`span{}` selectors and inline `style` (Kobo). Avoid selectors that need CSS namespaces in the shipped file (Standard Ebooks rewrites `[epub|type~=…]` to classes for compatibility). — https://github.com/kobolabs/epub-spec ; https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]

### 6.2 Characters: spaces, joiners, ligatures

- Standard Ebooks uses hair spaces (U+200A), word joiners (U+2060) and no-break spaces freely. — https://github.com/standardebooks/manual/blob/master/8-typography.rst [OPENED]
- Kindle says only the normal space, no-break space and zero-width non-joiner are supported, and "Do NOT use Unicode format characters". — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- Standard Ebooks' own compatible build swaps the word joiner for other characters and strips zero-width spaces for Kindle. — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]
- **[JUDGEMENT]** Keep the source text conservative: ordinary spaces, no-break spaces where a line must not break (after `Mr.`, between a verse number and its first word), real curly quotes, em and en dashes, the ellipsis character. Leave hair spaces and word joiners out, or add them only in a non-Kindle variant.
- Latin and English ligatures `æ` and `œ`: Standard Ebooks expands them in English and Latin and keeps them in French (1.11). — https://github.com/standardebooks/manual/blob/master/8-typography.rst [OPENED]
- **[JUDGEMENT]** For a faithful edition of a 19th-century book, make this a per-book switch with "keep as printed" the default: `æ` and `œ` are single Unicode letters (U+00E6, U+0153) present in every reading font, they search and look up predictably when kept consistent, and expanding them silently changes the text. Typographic ligatures are different: `ﬁ`, `ﬂ`, `ﬀ` (U+FB00–FB06) coming out of OCR must always be decomposed to plain letters, because they break search and dictionary lookup and the font engine re-forms them anyway (Kindle Enhanced Typesetting applies "kerning and ligatures" itself).
- Long s (ſ): no Standard Ebooks policy found (1.11). **[JUDGEMENT]** Normalise `ſ` → `s` by default for readability and search, with a per-book option to keep it; record the choice in the colophon or `dc:description`.

### 6.3 Fonts: which are safe to embed, and whether to

- The OFL allows embedding: "So can I embed OFL fonts in my document? Yes, either in full or a subset. The restrictions regarding font modification and redistribution do not apply". — https://openfontlicense.org/ofl-faq/ (OFL-FAQ 1.1-update8, November 2026), Q 1.12 [OPENED]
- A font file placed unmodified inside a container such as an EPUB is "bundling (or mere aggregation) which the license explicitly allows"; keep the copyright and licence notice with it. — same, Q 1.15 and 1.16 [OPENED]
- Subsetting is modification. A subset of a font with a Reserved Font Name may not keep that name without permission. — same, Q 2.6 [OPENED]
- Candidate serif faces, licence files read directly (all SIL OFL 1.1):

  | Font | Reserved Font Name? | Licence file |
  |---|---|---|
  | Literata | none declared | https://github.com/googlefonts/literata/blob/main/OFL.txt [OPENED] |
  | EB Garamond | none declared | https://github.com/octaviopardo/EBGaramond12/blob/master/OFL.txt [OPENED] |
  | Crimson Pro | none declared | https://github.com/Fonthausen/CrimsonPro/blob/master/OFL.txt [OPENED] |
  | Junicode | none declared | https://github.com/psb1558/Junicode-font/blob/master/OFL.txt [OPENED] |
  | Noto Serif (Latin, Greek, Cyrillic) | none declared | https://github.com/notofonts/latin-greek-cyrillic/blob/main/OFL.txt [OPENED] |
  | Noto Serif Hebrew | none declared | https://github.com/google/fonts/blob/main/ofl/notoserifhebrew/OFL.txt [OPENED] |
  | Cardo | none declared | https://github.com/google/fonts/blob/main/ofl/cardo/OFL.txt [OPENED] |
  | Gentium | "Gentium" and "SIL" | https://github.com/silnrsi/font-gentium/blob/master/OFL.txt [OPENED] |
  | Charis | "Charis" and "SIL" | https://github.com/silnrsi/font-charis/blob/master/OFL.txt [OPENED] |
  | Source Serif | "Source" | https://github.com/adobe-fonts/source-serif/blob/release/LICENSE.md [OPENED] |
  | Libertinus | "Linux Libertine", "Biolinum", "STIX Fonts" | https://github.com/alerque/libertinus/blob/master/OFL.txt [OPENED] |
  | GFS Didot (Greek) | "GFS Didot" | https://github.com/google/fonts/blob/main/ofl/gfsdidot/OFL.txt [OPENED] |
- Fonts with no Reserved Font Name can be subset and embedded under their own name. Those with one must be embedded whole and unmodified, or renamed when subset. — follows from https://openfontlicense.org/ofl-faq/ Q 2.6 [OPENED]; the application to each font is [JUDGEMENT]
- SBL Greek and SBL Hebrew licences: **not checked**. Ezra SIL licence file: not found at the URL tried (404).
- Whether to embed a body font. Standard Ebooks embeds none. Kindle says body text "should not have a forced font face". On a Kobo the reader must pick "Publisher Default" to see an embedded font at all. — https://github.com/standardebooks/tools/blob/master/se/data/templates/core.css ; https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf ; https://github.com/kobolabs/epub-spec [OPENED]
- **[JUDGEMENT]** Do not embed a body font. Embed a fallback font only when the book contains a script the device fonts may lack (next item), declare it with `@font-face`, and apply it only to those passages by language selector, never to `body`.

### 6.4 Greek and Hebrew snippets

- Kobo: "Kobo reading platforms may not correctly render all glyphs … Creators may want to embed a font that contains the glyphs"; if not, tell readers to choose Georgia; built-in coverage on e-ink is still being worked on. — https://github.com/kobolabs/epub-spec (30 Jul 2026) [OPENED]
- Kobo supports the HTML `dir` attribute. — same [OPENED]
- Standard Ebooks: "Greek script is set in italics. All other scripts are not set in italics unless specially required by the text." Breathing marks use precomposed characters where they exist. — https://github.com/standardebooks/manual/blob/master/8-typography.rst [OPENED]
- **[JUDGEMENT]** Markup: `<span xml:lang="grc" lang="grc">λόγος</span>`, `<span xml:lang="he" lang="he" dir="rtl">בְּרֵאשִׁית</span>`; normalise to NFC; CSS `:lang(grc), :lang(he){ font-family: "Book Fallback", serif; }` where "Book Fallback" is an embedded, unsubsetted or renamed-subset OFL face covering polytonic Greek and pointed Hebrew (Noto Serif + Noto Serif Hebrew have no Reserved Font Name and can be subset to just the characters used). Test on the actual Kobo and Kindle: polytonic Greek and Hebrew points are where device fonts fail. Which glyphs each current device font lacks: **not found** in a primary source.

### 6.5 Note references that do not disturb line spacing

- Standard Ebooks: `a[epub|type~="noteref"]{ font-size: smaller; font-style: normal !important; vertical-align: super; }`, with no `<sup>`. — https://github.com/standardebooks/tools/blob/master/se/data/templates/core.css [OPENED]
- DAISY: `a[role~='doc-noteref']{ vertical-align: super; line-height: normal; font-size: smaller; }`, and advises CSS over `<sup>`. — https://kb.daisy.org/publishing/docs/html/notes.html [OPENED]
- Kindle's own example wraps the link in `<sup>`. KOReader's heuristics look for a superscripted or short numeric link, and its default is `sup{ font-size: 70% }`. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf ; https://github.com/koreader/koreader/blob/master/frontend/apps/reader/modules/readerlink.lua ; https://github.com/koreader/crengine/blob/master/cr3gui/data/epub.css [OPENED]
- **[JUDGEMENT]** `a.noteref{ font-size: 0.75em; line-height: 0; vertical-align: super; font-style: normal; font-weight: normal; text-decoration: none; }`. `line-height: 0` is the long-standing trick that stops a raised inline box from opening up the line; it is common practice, not something a primary source above prescribes. Keep the link text a bare number (no brackets) so KOReader's and Kobo's heuristics recognise it, and make sure the tap target is not tiny: a little horizontal padding helps on e-ink.

### 6.6 Verse

- Use the Standard Ebooks pattern in 1.7: each line a block `<span>`, `padding-left: 1em; text-indent: -1em` so a wrapped line hangs, extra classes for deeper indents. — https://github.com/standardebooks/manual/blob/master/7-high-level-structural-patterns.rst [OPENED]
- Kindle: a negative `text-indent` needs a matching `padding-left` or `margin-left`, which this pattern has. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3) [OPENED]
- Kobo wraps text in its own `<span class="koboSpan">`, and Standard Ebooks renames its own spans to `<se-span>` in the kepub build to keep the verse selectors working. With Calibre doing the kepub conversion instead, a class-based selector (`.verse > p > span.line`) is safer than a bare `p > span`. — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED] for the fact; the selector advice is [JUDGEMENT]

### 6.7 Scripture with verse numbers

- A published pattern for Scripture text in EPUB (verse-number markup): **not found**. Standard Ebooks has rules for *citing* the Bible only; the EPUB vocabularies have no verse-number term; one web search returned nothing specific. — https://github.com/standardebooks/manual/blob/master/8-typography.rst ; https://www.w3.org/TR/epub-ssv-11/ [OPENED]; search [SNIPPET]
- **[JUDGEMENT]** A workable pattern, to be tested:

  ```html
  <section id="john-3" epub:type="chapter" aria-label="John 3">
    <h3>Chapter 3</h3>
    <p><span class="v" id="john-3-16">16&#160;</span>For God so loved the world, …
       <span class="v" id="john-3-17">17&#160;</span>For God sent not his Son …</p>
  </section>
  ```
  ```css
  .v{ font-size: 0.7em; line-height: 0; vertical-align: 0.4em; font-weight: normal; font-style: normal; }
  ```
  - The two printed columns become one column in reading order; the column layout is not reproduced.
  - Every verse number carries a stable `id`, so cross-references and notes elsewhere in the book can link to the verse.
  - The no-break space keeps the number with the first word.
  - Whether each verse is its own paragraph or verses run on follows the printed source.
  - Open question for the owner: whether text-to-speech should read verse numbers. Hiding them from assistive technology (`aria-hidden`) is a real loss for navigation; leaving them is noisier. Leave them exposed by default.

### 6.8 Multi-level tables of contents

- The nav document can nest as deep as the book does. Kindle shows two levels; Kobo e-ink flattens everything; Kobo apps show three. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf ; https://github.com/kobolabs/epub-spec [OPENED]
- Standard Ebooks writes the true hierarchy and flattens to two levels only in the Kindle build. — https://github.com/standardebooks/tools/blob/master/se/se_epub_build.py [OPENED]
- Apple breaks on inline markup inside ToC entries (`<span>`, `<abbr>`) since iOS 18, per Standard Ebooks. — same [OPENED]
- **[JUDGEMENT]** Write the true hierarchy with plain-text entries. Make each entry self-sufficient when flattened: "Book II, Chapter 4: Of the Soul", not "Chapter 4", because on a Kobo e-ink screen the reader sees one flat list. Cap the nav at three levels and leave finer sub-heads out of it.

---

## 7. Metadata, and what Calibre reads from it

Calibre's reader for EPUB 3 package files is `opf3.py`. All "Calibre reads" lines are from that file — https://github.com/kovidgoyal/calibre/blob/master/src/calibre/ebooks/metadata/opf3.py [OPENED] (master, Dec 2026). Spec lines are from https://www.w3.org/TR/epub-33/ [OPENED].

| Field | What the spec says | What Calibre reads | What to write |
|---|---|---|---|
| **Identifier** | `dc:identifier` required; one of them is named by `<package unique-identifier="…">` and must have that `id`. Should change "as infrequently as possible" and not for minor revisions (#sec-opf-dcidentifier). | All `dc:identifier` values, parsed into Calibre identifiers by scheme: `urn:isbn:…`, `urn:uuid:…`, `scheme:value` pairs; an `http(s)` URL becomes a `url` identifier. | `<dc:identifier id="pub-id">urn:uuid:…</dc:identifier>`, the UUID derived deterministically from the source (for example from the scan's archive identifier) so a rebuild keeps the same id. Add the source's own identifiers as further `dc:identifier` elements. |
| **Title** | `dc:title` required; "The first dc:title element in document order is the main title"; "EPUB creators should use only a single dc:title element"; support for multiple titles "is inconsistent" (#sec-opf-dctitle). `title-type` values: main, subtitle, short, collection, edition, expanded. | The `dc:title` refined as `title-type` main, else the best untyped one; **Calibre then appends ": " and the first `subtitle`-typed title**. Sort title from the `file-as` refinement, else `<meta name="calibre:title_sort">`. | Main title first, with `<meta refines="#title" property="title-type">main</meta>` and `file-as` ("Decline and Fall of the Roman Empire, The"). Add a `subtitle`-typed second `dc:title` only if "Title: Subtitle" is what the owner wants to see in Calibre. |
| **Creators** | `dc:creator` for primary makers, in display order; `role` refinement with `scheme="marc:relators"`; `file-as`; `alternate-script`. Secondary makers in `dc:contributor` (#sec-opf-dccreator). | Authors are `dc:creator` elements with role `aut` or with no role; if there are none, creators with role `edt`. Order follows `display-seq` when present. Author sort from `file-as` (EPUB 3 refinement or the old `opf:file-as` attribute). Book producer from role `bkp`. | `<dc:creator id="cre1">Edward Gibbon</dc:creator>` + `<meta refines="#cre1" property="role" scheme="marc:relators">aut</meta>` + `<meta refines="#cre1" property="file-as">Gibbon, Edward</meta>`. Translator, editor, illustrator as `dc:contributor` with `trl`, `edt`, `ill`. The tool itself as a contributor with role `bkp`. |
| **Source** | `dc:source` is optional Dublin Core. | No reader for `dc:source` exists in `opf3.py` (searched; none). Calibre will not show it. | Still write it: the scan's stable URL, as Standard Ebooks does with two `dc:source` elements (transcription and page scans). Also put a human-readable source line in `dc:description` or the colophon, since Calibre drops `dc:source`. |
| **Dates** | "The dc:date element defines the publication date of the EPUB publication"; at most one; "EPUB creators should express additional dates using the specialized date properties available in the [dcterms] vocabulary" (#sec-opf-dcdate). | Published date = `dc:date`. Last modified = `dcterms:modified`. Calibre's own "date added" = `<meta name="calibre:timestamp">`. | See the note below the table. |
| **Modified** | Exactly one `dcterms:modified`, `YYYY-MM-DDThh:mm:ssZ`, UTC (#sec-metadata-last-modified). | Read as last-modified. | Build time in UTC; for reproducible builds derive it from the source's last-change time rather than the clock. |
| **Series** | `belongs-to-collection` with `collection-type` (`series` or `set`) and `group-position` refinements. | Series = `belongs-to-collection` whose `collection-type` is `series`, index = `group-position` (default 1). **Fallback:** `<meta name="calibre:series" content="…"/>` and `<meta name="calibre:series_index" content="…"/>`. | Write the EPUB 3 form; Calibre reads it. Add the two `calibre:` metas as well for other software that only knows those. Volume 2 of 6 of one work: `collection-type` `set`, and decide with the owner whether that should also surface as a Calibre series (Calibre only maps `series`). |
| **Subjects** | `dc:subject`, repeatable, optional `authority` and `term` refinements. | Tags = every `dc:subject`, and **each value is split on commas**. | One subject per element, **no commas inside a subject**. A Library of Congress heading such as "Rome -- History -- Empire, 30 B.C.-476 A.D." will be cut in two by Calibre; use short plain tags or replace the comma. |
| **Language** | `dc:language` required, BCP 47, repeatable; the first is the primary language; content documents do not inherit it (#sec-opf-dclanguage). | All `dc:language` values, canonicalised; `und` is dropped. | `en` (or `en-GB`) first. Add `la`, `grc`, `he` only if a substantial part of the book is in that language; passages are tagged inline. |
| **Description** | `dc:description` optional. | Comments = all `dc:description` values, joined. | A short description plus a provenance line (edition, year, scan source). |
| **Publisher** | `dc:publisher` optional. | Publisher. | The original publisher of the scanned edition is the most useful value in a library; say so in the plan and keep the tool's name in the `bkp` contributor. [JUDGEMENT] |
| **Cover** | Manifest `properties="cover-image"`, at most one (#sec-cover-image). | The item with `cover-image`; else the item named by `<meta name="cover" content="…"/>`. | Both. |
| **Rights** | `dc:rights` optional. | No reader in `opf3.py`. | A plain public-domain statement. |
| **Accessibility** | See section 4. | Not read into any Calibre field by `opf3.py`. | Write it anyway; other readers and stores display it. |

**Note on dates.** The spec and Standard Ebooks both treat `dc:date` as the date *this ebook* was published, and Calibre shows `dc:date` as "Published". A reader who wants "Published: 1776" in their library is asking for something the spec gives to a different property. Two honest options: (a) spec-pure — `dc:date` = ebook release, and the original year in a `dcterms` property such as `<meta property="dcterms:created">1776</meta>` (the spec says only "specialized date properties available in the dcterms vocabulary"; it does not name which one) plus the description; Calibre will then show the ebook's date; (b) library-first — put the original publication year in `dc:date`, which is what a Calibre user sees and sorts by, and accept the deviation from the spec's wording. EPUBCheck accepts both. This is a product decision for the owner. — [JUDGEMENT]; facts from https://www.w3.org/TR/epub-33/#sec-opf-dcdate and https://github.com/kovidgoyal/calibre/blob/master/src/calibre/ebooks/metadata/opf3.py [OPENED]

Kindle: for a reflowable book "<dc:language> and <dc:title> are required" in the OPF. — https://kindlegen.s3.amazonaws.com/AmazonKindlePublishingGuidelines.pdf (2026.3, §11.1) [OPENED]

**Confirmed by running it.** `ebook-meta` from Calibre 9.21.0, run on an EPUB 3 made by pandoc 3.15 with a `main` title "Test Book", a `subtitle` title "A Subtitle", one `aut` creator, `belongs-to-collection` "Example Series" with `group-position` 2 and no `calibre:` metas, printed: `Title: Test Book: A Subtitle`, `Author(s): Jane Example`, `Series: Example Series #2`, `Languages: eng`, `Published: 2026-12-31T13:32:49+00:00` (the `dc:date`). So Calibre does join title and subtitle, does read EPUB 3 series metadata without the `calibre:` fallback, and does show `dc:date` as Published. — [TESTED] 31 Dec 2026

---

## A checklist for a really well-made EPUB from a scanned book

Each item is written so a script or a person can answer yes or no. "Check" says how.

### Container and validity
1. `mimetype` is the first ZIP entry, stored (not deflated), exactly `application/epub+zip`, no extra field. Check: read the ZIP directory.
2. EPUBCheck 5.4.0 reports **zero errors and zero warnings**. Check: `java -jar epubcheck.jar book.epub --json r.json`.
3. Ace 1.4.6 reports no serious or critical violations. Check: `ace -E -o out book.epub`.
4. Every file in the ZIP is in the manifest and every manifest item exists. (EPUBCheck covers this; Apple rejects unmanifested files.)
5. Two builds from the same input are byte-identical (fixed timestamps, sorted entries).
6. No XHTML file is larger than about 250 KB; no image is larger than 5.6 million pixels; total size is far under 200 MB.

### Package metadata
7. `dc:identifier` is a stable URN, the same on every rebuild of the same book.
8. First `dc:title` is the main title, has `title-type` main and a `file-as`.
9. Every `dc:creator` has a `role` (`marc:relators`) and a `file-as` in "Surname, Forename" form.
10. `dc:language` is present and correct; `xml:lang` is set on `<package>`.
11. Exactly one `dcterms:modified` in `YYYY-MM-DDThh:mm:ssZ`.
12. At most one `dc:date`, holding whichever date the owner decided on (section 7).
13. At least one `dc:source` with the scan's URL.
14. No `dc:subject` contains a comma.
15. Series, if any, is expressed with `belongs-to-collection` + `collection-type` + `group-position`, and mirrored in `calibre:series` / `calibre:series_index`.
16. Accessibility block is present, and every claimed `accessibilityFeature` is true of the file (for example `alternativeText` only if no meaningful `<img>` lacks alt text).
17. `ebook-meta book.epub` shows the title, author, author sort, series, tags, languages, publisher and date the owner expects.

### Cover
18. One manifest item has `properties="cover-image"`; a legacy `<meta name="cover" content="…"/>` names the same item, with `name` before `content`.
19. The cover is a JPEG, RGB, at least 1400 pixels on the short side (Apple) and ideally 1600 × 2560 (Kindle), under 5.6 million pixels.

### Navigation
20. The nav document has exactly one `toc` nav, and its entries are in spine order.
21. Every heading that should be in the ToC is, and every ToC link resolves to an existing `id`.
22. ToC entries are plain text (no inline markup) and each makes sense alone in a flattened list.
23. The ToC is no deeper than three levels; a two-level view (Kindle) still makes sense.
24. A `landmarks` nav exists with at least `bodymatter` (start of the text) and `toc`; each `<a>` has `epub:type`; no type appears twice.
25. A `toc.ncx` and a `<guide>` are present and agree with the nav document.
26. If the scan's page numbers were kept: every page has a `pagebreak` marker with `role="doc-pagebreak"` and an `aria-label`; a `page-list` nav links to every marker; `pageBreakSource` names the print edition; `pageBreakMarkers` and `pageNavigation` are in the accessibility features.
27. Page numbers in the page list are those printed in the book (roman for front matter, arabic for the body), not a fresh sequence.

### Structure and headings
28. One XHTML file per chapter-level section; each chapter starts in a new file.
29. Exactly one `h1` in the book (title page) or a consistent rule; heading levels never skip; a section's level reflects its depth in the whole book.
30. Every content file has `lang` and `xml:lang` on `<html>` and a `<title>`.
31. `<body>` and top-level `<section>` elements carry `epub:type` (`frontmatter`, `bodymatter`, `backmatter`, `chapter`, `preface` …) and the matching ARIA `role` where one exists.
32. Front matter order is title page, then imprint/colophon information, then the book's own front matter; a half title precedes the body when there is front matter.
33. Running heads, printed page numbers, signature marks and catchwords from the scan are **not** in the text.
34. No paragraph is broken at a page boundary; words hyphenated across lines or pages are rejoined.

### Notes
35. Every note reference is an `<a>` with `epub:type="noteref"` and `role="doc-noteref"`, an `id`, and an `href` that resolves.
36. Every note has an `id`, the footnote/endnote semantics chosen in 3.1, and a backlink that resolves to its reference.
37. The count of references equals the count of notes, and the pairing is one-to-one.
38. Each note target comes after its reference in reading order, has at least nine characters of text, and (for pop-ups on Kobo) no more than 5000 characters; longer notes are listed in the build report.
39. Reference marks are numbered per chapter or per book consistently, with the original symbols (\*, †, ‡) replaced by numbers and that change recorded.
40. Notes do not contain "Ibid." pointing at a note the pop-up cannot show; or the report lists them.
41. Tested by hand: a note pops up on the owner's Kobo (kepub via Calibre), on a Kindle or in Kindle Previewer 4, and in KOReader; the return link works in each.

### Text and typography
42. No typographic ligature code points (U+FB00–FB06) in the text.
43. Quotation marks and apostrophes are curly; no straight `"` or `'` in prose.
44. Dashes are real em/en dashes; ellipses are consistent.
45. `æ`/`œ` and long s follow the per-book setting, consistently.
46. No Unicode format characters or exotic spaces in the Kindle variant.
47. The stylesheet sets no `font-family`, `font-size`, `line-height`, `color`, `background` or horizontal margin on `body` or on plain `p`.
48. Paragraphs are indented with no gap, and the first paragraph after a heading or break is not indented.
49. All lengths are relative (`em`, `%`); no `px`/`pt` on text.
50. Headings have `break-after: avoid` and `hyphens: none`, with `page-break-*` twins.
51. No inline `style` attributes; no bare `div`/`span` selectors.
52. No embedded font, unless the book has Greek, Hebrew or another script that needs a fallback; any embedded font is OFL, its licence text is in the EPUB, and it is applied by language selector only.

### Foreign language
53. Every run of Latin, Greek, Hebrew, French and so on carries `lang` and `xml:lang` with the right BCP 47 tag; Hebrew also `dir="rtl"`.
54. Greek and Hebrew are real Unicode text in NFC, not images and not transliteration unless printed so.
55. Tested by hand: Greek with breathings and pointed Hebrew display on the owner's device with its default font.

### Verse and Scripture
56. Each verse line is its own element; a long line wraps with a hanging indent at the narrowest test width.
57. Stanza breaks and indentation follow the print.
58. Two-column Scripture is one column in correct reading order; each verse number is marked up, has a stable `id`, and stays with its first word.

### Tables
59. Every table is a real `<table>` with `<thead>`/`<th>` and `scope`, and a caption or preceding heading.
60. No table is only an image. Where an image fallback is used, the data is also present as text.
61. Tables with more than four columns are listed in the build report and have been checked on a 6-inch screen.
62. No nested tables; no negative margins inside tables.

### Images and plates
63. Every `<img>` has an `alt` attribute: a description for meaningful images, `alt=""` for decoration.
64. Plates are in `<figure>` with the printed caption in `<figcaption>`, and placed at the nearest paragraph break to where they are referred to, not mid-sentence.
65. Images are JPEG (photographs, plates) or PNG (line art), RGB or greyscale, opaque background, at a resolution adequate for 300 ppi at display size.
66. If there are several plates, a list of illustrations exists and links to each figure.

### Provenance and honesty
67. A colophon or imprint page states the source edition, the scan's URL, the date and version of the tool, and every normalisation applied (ligatures, long s, spelling, note renumbering).
68. The build writes a report listing everything it was unsure of: low-confidence OCR regions, unmatched note marks, over-wide tables, long notes, images lacking descriptions.

### Device pass (manual, per release of the tool rather than per book)
69. Opened in Thorium, Apple Books, KOReader, Kindle Previewer 4, and on the owner's e-reader via Calibre: ToC, start position, notes, tables, verse, plates, Greek/Hebrew each checked.
70. Converted with `ebook-convert` to KEPUB and AZW3 without warnings.

---

## What I could not verify

Each of these is either "not found" or rests on something weaker than an opened primary source.

1. **Send to Kindle's conversion**: what it keeps or drops (embedded fonts, page list, pop-up notes, hyphenation), and its email size limit. Not found. The help page was read through an Amazon mirror host; amazon.com returned 503.
2. **Kindle Previewer 4**: exact current version number and whether it has a command-line mode. Not found. Version numbers seen (3.103.0, 3.99.0) are from third-party mirrors [SNIPPET].
3. **Calibre "KFX Output" plugin**: existence, its dependence on Kindle Previewer, and current compatibility are from forum search snippets only [SNIPPET].
4. **Kobo pop-ups in practice**: Kobo's guideline text and Standard Ebooks' code comment disagree in emphasis (heuristics versus "only `endnote`"), and neither says how a plain `.epub` on the Adobe engine behaves. Needs a device test.
5. **Over-wide tables** on a sideloaded Kobo `.epub`/kepub and on Kindle AZW3 (no Enhanced Typesetting): actual behaviour not found.
6. **KOReader**: which language it hyphenates a tagged foreign passage in; whether crengine honours `font-variant: small-caps`; whether v2026.07.2 is still the newest stable (stable builds are described as monthly, yet the release feed shows nothing newer than 2 Aug 2026).
7. **Thorium**: behaviour is from maintainer comments in one open issue (March 2025), not from documentation; release date of 3.5.1 not read.
8. **Device font coverage** for polytonic Greek and pointed Hebrew on current Kobo and Kindle hardware. Not found.
9. **Scripture verse-number markup**: no primary-source pattern found; the one given is my proposal.
10. **Long s**: no Standard Ebooks policy found.
11. **The European Accessibility Act's own text** (Directive (EU) 2019/882): not opened; EUR-Lex returned an empty page. Quotations are as reproduced in W3C Notes. Whether the Act reaches a private, non-commercial conversion tool: not found, and it is a legal question.
12. **EPUBCheck's minimum Java version**: documentation says 7, the build file says 1.8; not resolved. No Java was available on this machine, so EPUBCheck was not run here.
13. **Standard Ebooks tool versions bundled** (EPUBCheck jar version inside `se` 4.1.2): the changelog mention seen was 5.3.0; not confirmed against the jar.
14. **go-epub** current version; **pypub3**, **epub-utils** and the JS libraries' release dates. Not retrieved (GitHub API rate limit).
15. **SBL Greek / SBL Hebrew and Ezra SIL** font licences. Not checked or not found.
16. **`line-height: 0` on note references** and the `margin: 1em 5%` compromise are common practice and my judgement, not taken from a primary source.
17. **Apple Books behaviour** is from the Asset Guide 5.3.1 (February 2025), the latest version served; newer app behaviour (iOS 18+ ToC bug, landmark start page "as of 2026") is from Standard Ebooks code comments only.
18. **Manual chapter text** was read from the Standard Ebooks manual's source repository (commit of 31 Oct 2026), not page by page on the website; the website's index confirmed the version number 1.9.1 only.
19. **Readium CSS and the eBookPerfs support tables**, which would give per-engine CSS support data: both fetches returned 404 and were not retried.
20. **Calibre's reading of metadata** was tested only on a small pandoc-made file (title, subtitle, author, series, language, date). Author sort, title sort, tags with commas, identifiers and multiple languages are from reading `opf3.py`, not from a run.
