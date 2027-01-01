# 11. Covers

Checked on 31 December 2026. "Tested" means run locally on macOS with Python 3.13; nothing was run on Linux. Rules marked "own rule" are judgement.

## Recommendation

- **A typographic cover drawn by Typst** from the `typst` package, with bundled fonts and system fonts switched off. Fallback: Pillow.
- **One RGB JPEG, 1600×2560.** Five samples came to 0.2 to 0.4 MB.
- **Fonts:** EB Garamond, then Noto Serif. Both are under the Open Font License and cover the long s and polytonic Greek.
- Short title large, then author, then year. The full title stays on the title page and in the metadata.
- The scan's own binding or title page is an option the user picks, never automatic. No AI pictures.

## What the shops and readers ask for

| Target | Rule |
|---|---|
| Kindle store | JPEG or TIFF, RGB, ideally 1600×2560, under 50 MB; a thin grey border on very light covers (<https://kdp.amazon.com/en_US/help/topic/G200645690>) |
| Kindle, inside the book | no separate cover page: it may show twice (<https://kdp.amazon.com/en_US/help/topic/GPST5EKFJ6MX5UPK>) |
| Apple Books | JPEG or PNG, RGB, short side at least 1,400; inside the book at most 5.6 million pixels, and 1600×2560 is 4.1 (<https://help.apple.com/itc/booksassetguide/en.lproj/itc1bda991ba.html>) |
| Kobo | the cover must be in its own XHTML file, using `<img>` (<https://github.com/kobolabs/epub-spec>) |

Amazon and Kobo disagree about the cover page, so it is a switch: on for the EPUB, off for the Kindle file.

```xml
<meta name="cover" content="cover-img"/>
<item id="cover-img" href="images/cover.jpg" media-type="image/jpeg" properties="cover-image"/>
```

The property is recommended by EPUB 3.3; the `meta` is for older readers (<https://www.w3.org/TR/epub-33/>).

## What others do

- Standard Ebooks uses fixed size steps for longer titles, leaves out "Anonymous", and forbids AI images (<https://standardebooks.org/manual/latest/10-art-and-images>). The steps and the omissions are worth copying.
- Project Gutenberg draws covers from the title and author, so the same book always gets the same cover. Its library is GPL: copy the idea, not the code (<https://pypi.org/project/libgutenberg/>).

## Drawing it

| Option | Result | Size | Licence |
|---|---|---|---|
| **Typst 0.15.2** | wraps and measures text, so the size can step down until it fits; under 0.1 s a cover; identical files on two runs (tested) | 81 MB | Apache-2.0 |
| resvg | no line breaking of its own | 2 MB | MIT, Apache |
| CairoSVG, WeasyPrint | need system libraries | small plus those | LGPL, BSD |
| Headless Chromium | full browser layout (not tested) | about 281 MB | |
| Pillow | wrapping and fitting by hand; fine for Latin letters and precomposed Greek | already used | MIT-CMU |

Two traps found by testing:

- **EB Garamond changes Latin spelling.** With the language set to Latin it printed "Natvralis" for "Naturalis". Switching off its `locl` feature fixed it. The same could happen in the text of a book if this font were embedded.
- **A missing letter gives no warning.** Check every character against the font first.

Libre Caslon and Newsreader have no long s. Source Serif 4 and Cormorant Garamond lack polytonic Greek. For Hebrew, use Cardo.

## Layout rules (own rules)

- Keep `title_full` and `title_cover` apart. Cut a long title at its first strong break (`:`, `;`, "; or,", "containing"), never inside a phrase, and let the user change it.
- At most about 60 characters and five lines. Step the size down to a floor; at the floor shorten the title and do not shrink it further. Never hyphenate.
- No author: leave the line out and close the gap.
- Volumes of a set share one design and colour, with the volume number near the title.
- Check by machine that the title is readable at 100 and 160 pixels wide.

## Using the scan

Only when the short side is at least 1,400 pixels, the whole board or page shows, and no library label covers the title. Straighten, crop, correct the white balance; pad with a sampled colour, never stretch, never repair by generation. A flat title page is safer in law than an angled photograph of a binding: exact copies of public-domain pictures are not original in the US (<https://www.copyright.gov/comp3/chap300/ch300-copyrightable-authorship.pdf>), and the EU rule for visual art is similar (<https://eur-lex.europa.eu/eli/dir/2019/790/oj/eng>); whether it reaches bindings is unverified. This is not legal advice.

## Still open

Linux output, a real e-ink reader, and Kindle Previewer with and without the cover page.
