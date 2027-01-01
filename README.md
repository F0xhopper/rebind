# Rebind

Rebind turns scanned or badly OCR'd books into clean, reflowable, well-typeset EPUBs, and tells you how far the result can be trusted.

It is meant for old books, where the usual tools go wrong: footnotes set in columns, running heads, long-s type, Latin, pages a model "improves" while reading. The aim is an ebook whose words are the words on the page, with a real contents list, linked footnotes, printed page numbers and honest metadata.

## Use it

Needs Python 3.13, [uv](https://docs.astral.sh/uv/) and a Claude API account.

```
uv sync --extra kraken     # leave out --extra kraken if you have no books from before about 1800
uv run rebind setup        # models for the checking engines, EPUBCheck, and Java if it is missing
ant auth login             # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

One book, from the command line:

```
uv run rebind make "My Scanned Book.pdf" --cap 5
```

The same through the API:

```
uv run rebind serve        # http://127.0.0.1:8765, with a page to try it on at /docs

curl -X POST http://127.0.0.1:8765/v1/books -H 'content-type: application/json' \
  -d '{"source": {"type": "path", "path": "~/Books/My Scanned Book.pdf"}, "run": {"cap_usd": 5}}'
curl http://127.0.0.1:8765/v1/books/my-scanned-book                 # state, progress, cost
curl -OJ http://127.0.0.1:8765/v1/books/my-scanned-book/files/epub  # the finished book
```

It takes a PDF, a ZIP or CBZ of page images, a folder of images, or an Internet Archive or IIIF link. Each book gets a folder in `work/` with everything made on the way; stopping at any point loses nothing and nothing is paid for twice. `cap_usd` is the most the book may ever cost.

The page images go to Anthropic. Everything else, including the second reading, happens on your machine. Use it for books in the public domain or that you own.

## Status

The pipeline, the command line and the API work and have been run on whole books; [`docs/PLAN.md`](docs/PLAN.md#12-the-build-step-by-step) says what each showed. Known limits:

- Tables are shown as pictures of the page.
- Pages cannot be reordered, only left out.
- There is no web page yet. The API is complete without one.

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
src/rebind/           the pipeline, command line and API
tests/                free to run: no network, no paid calls
docs/                 plan, API, research and appendices
experiments/pilot/    measurement scripts, answer keys and results
```

Page images, engine outputs and local tools are kept out of git; `experiments/pilot/README.md` says how to fetch and regenerate them.

## Licence

Not chosen yet. The plan recommends Apache-2.0.
