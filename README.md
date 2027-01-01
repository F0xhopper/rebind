# Rebind

Rebind turns scanned or badly OCR'd books into clean, reflowable, well-typeset EPUBs, and tells you how far the result can be trusted.

It is meant for old books, where the usual tools go wrong: footnotes set in columns, running heads, long-s type, Latin, pages a model "improves" while reading. The aim is an ebook whose words are the words on the page, with a real contents list, linked footnotes, printed page numbers and honest metadata.

## Status

Research, tests and plan. No pipeline has been built yet. The next thing to build is step 0 and step 1 of the plan: one real book, from link to EPUB.

## Where to start

| Document | What it is |
|---|---|
| [`docs/PLAN.md`](docs/PLAN.md) | What is being built and how, [the build step by step](docs/PLAN.md#12-the-build-step-by-step), the test books, the cost per book, the risks, and the decisions still open |
| [`docs/API.md`](docs/API.md) | The HTTP API: every endpoint, the states a book goes through, errors |
| [`docs/RESEARCH.md`](docs/RESEARCH.md) | What the plan rests on: OCR engines compared, how these systems fail and how to catch it, what a well-made EPUB contains, existing tools, licences. Every claim from the web has its source; what was measured here is kept separate from what was read |
| [`docs/research/`](docs/research/README.md) | Twelve longer reports behind the research document |
| [`experiments/pilot/`](experiments/pilot/README.md) | The small measurements: some twenty OCR engines and models on pages from five old books, with scripts and results |

## The idea in one paragraph

Read every page twice, with readers that fail in different ways: a vision-language model, which is accurate but can quietly substitute a likely word for the printed one, and a conventional OCR engine, which makes visible mistakes but cannot invent fluent text and knows where every word sits on the page. Accept what both agree on. Settle the rest by a constrained choice made from the page image, or put it in a short review queue. Let models label and choose, and never let one retype the text. Then assemble a proper book and report what was confirmed, what was decided, and what still needs a look.

## Layout

```
docs/                 plan, API, research and appendices
experiments/pilot/    measurement scripts, answer keys and results
```

Page images, engine outputs and local tools are kept out of git; `experiments/pilot/README.md` says how to fetch and regenerate them.

## Licence

Not chosen yet. The plan recommends Apache-2.0.
