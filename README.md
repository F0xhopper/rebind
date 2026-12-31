# Rebind

Rebind turns scanned or badly OCR'd books into clean, reflowable, well-typeset EPUBs, and tells you how far the result can be trusted.

It is meant for old books, where the usual tools go wrong: footnotes set in columns, running heads, long-s type, Latin, pages a model "improves" while reading. The aim is an ebook whose words are the words on the page, with a real contents list, linked footnotes, printed page numbers and honest metadata.

## Status

Research and plan only. No pipeline has been built yet.

## Where to start

| Document | What it is |
|---|---|
| [`docs/PLAN.md`](docs/PLAN.md) | The architecture, the phases, what gets built first, the test set, how quality is measured, the cost per book, the risks, and the decisions still open |
| [`docs/RESEARCH.md`](docs/RESEARCH.md) | What the plan rests on: OCR engines compared, how these systems fail and how to catch it, what a well-made EPUB contains, existing tools, licences. Every claim from the web has its source; what was measured here is kept separate from what was read |
| [`docs/research/`](docs/research/README.md) | Seven longer reports behind the research document |
| [`experiments/pilot/`](experiments/pilot/README.md) | The small measurements: several OCR engines and four Claude models on pages from three old books, with scripts and results |

## The idea in one paragraph

Read every page twice, with readers that fail in different ways: a vision-language model, which is accurate but can quietly substitute a likely word for the printed one, and a conventional OCR engine, which makes visible mistakes but cannot invent fluent text and knows where every word sits on the page. Accept what both agree on. Settle the rest by a constrained choice made from the page image, or put it in a short review queue. Let models label and choose, and never let one retype the text. Then assemble a proper book and report what was confirmed, what was decided, and what still needs a look.

## Layout

```
docs/                 plan, research and appendices
experiments/pilot/    measurement scripts, answer keys and results
```

Page images, engine outputs and local tools are kept out of git; `experiments/pilot/README.md` says how to fetch and regenerate them.

## Licence

Not chosen yet. The plan recommends Apache-2.0.
