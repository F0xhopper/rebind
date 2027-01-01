# Rebind: the API

Start it with `rebind serve`. Every endpoint can be tried at `http://127.0.0.1:8765/docs`; the exact fields are in `/v1/openapi.json`.

## The short way

One request turns a file into a finished book:

```json
POST /v1/books
{ "source": { "type": "path", "path": "~/Books/My Scanned Book.pdf" }, "run": { "cap_usd": 5 } }

202 Accepted
{ "id": "my-scanned-book", "state": "running" }
```

Ask `GET /v1/books/my-scanned-book` until `state` is `built`, then fetch `/v1/books/my-scanned-book/files/epub`. To send the file itself: `PUT /v1/books/upload?filename=My%20Scanned%20Book.pdf&cap_usd=5` with the file as the body.

Leave `run` out to look at the title, page count and price first, and start it with `POST /run`.

## Ground rules

- JSON over HTTP, under `/v1`. Times are UTC. Money is US dollars.
- **For one person on one machine.** It listens on `127.0.0.1` only, has no accounts, and rejects requests whose `Host` or `Origin` is not local, so that a web page in the browser cannot drive it. Listening anywhere else requires a token.
- **`GET /books/{id}` always gives the whole state.** The event stream is a convenience on top, so a client that only polls is complete.
- **Starting work twice does no harm.** `POST` requests that create or start something accept an `Idempotency-Key`; the same key returns the first answer.
- Nothing is paid for before a cap is given.

## The life of a book

```mermaid
stateDiagram-v2
    [*] --> collecting: POST /books
    [*] --> running: POST /books with run
    collecting --> ready: details and page order known
    ready --> running: POST /run with a cap
    running --> built
    running --> paused: cap reached, no credit, or cancelled
    paused --> running: POST /run
    running --> failed: a page or file cannot be read
    failed --> running: POST /run after a fix
    built --> running: POST /build, or POST /run with new settings
```

| State | Meaning |
|---|---|
| `collecting` | Fetching the source and counting pages. Free. |
| `ready` | Waiting for you to confirm the details and the cost. |
| `running` | The worker has it, or it is in the queue. |
| `paused` | Stopped with everything kept. `reason` is `cap_reached`, `provider_credit`, `provider_down` or `cancelled`. |
| `built` | There is an EPUB. `open_items` counts the places that were hard to settle; each has been decided, and nobody has to look. |
| `failed` | Cannot go on. `error` says what and on which page. |

A built book is finished. The review is a record, there for anyone who wants to change something.

## Endpoints

### Books

| Request | Does |
|---|---|
| `POST /v1/books` | Create from a path on this machine or a link; with `run`, go on to a finished book |
| `PUT /v1/books/upload?filename=` | Create from a PDF, ZIP, CBZ or image sent as the raw body; with `&cap_usd=`, go on to a finished book |
| `GET /v1/books` | List, newest first |
| `GET /v1/books/{id}` | The whole state |
| `PATCH /v1/books/{id}` | Confirm or change `details`, and `settings`: `print` (`auto`, `old`, `modern`), `long_s` (`modern`, `keep`), `pages` (a range such as `1-40, 52`), `use_second` (pages to take from the checking engine) |
| `DELETE /v1/books/{id}` | Remove the book and its folder; needs `?confirm={id}` |

`source.type` is `link` or `path`. A link Rebind will not fetch from is refused with `source_not_supported` and the advice to download the PDF.

```json
GET /v1/books/francis
{
  "id": "francis",
  "state": "running",
  "reason": null,
  "details": { "title": "St. Francis of Assisi", "author": "G. K. Chesterton", "year": 1923,
               "language": "en", "confirmed": true, "from": ["title page", "catalogue"] },
  "print": "modern",
  "pages": { "total": 234, "text": 228, "blank": 5, "plate": 1 },
  "stages": [
    { "name": "collect", "state": "done" },
    { "name": "read", "state": "running", "done": 120, "total": 228 },
    { "name": "check", "state": "running", "done": 96, "total": 228 },
    { "name": "settle", "state": "waiting" },
    { "name": "label", "state": "waiting" },
    { "name": "build", "state": "waiting" }
  ],
  "cost": { "estimate_usd": [0.72, 2.74], "spent_usd": 0.21, "cap_usd": 5.00 },
  "leaves_machine": ["anthropic"],
  "open_items": null,
  "files": []
}
```

### Running

| Request | Does |
|---|---|
| `POST /v1/books/{id}/run` | Run every stage that is not up to date |
| `POST /v1/books/{id}/build` | Apply corrections and rebuild. Uses saved readings only |
| `POST /v1/books/{id}/cancel` | Stop after the current page; pauses the book |
| `GET /v1/books/{id}/events` | Server-sent events, numbered, resuming from `Last-Event-ID` |

```json
POST /v1/books/francis/run
{ "cap_usd": 5.00, "accept_details": true }
```

- `quality`: `standard` (Haiku reads), `careful` (Sonnet reads), `offline` (nothing leaves the machine).
- `checker`: `auto`, or `local` to ignore text that came with an Archive book and read it again here.
- `free`: spend nothing more. The book is finished from what has been read, and open doubts go to the review. Use it when the account or the cap has run out after the reading.
- `accept_details`: take the title and author from the title page. Without it they must be confirmed first, or the answer is `details_not_confirmed`.

The checking engine is chosen for each page: text inside a PDF made on a computer; the Archive's own text when ABBYY made it; Kraken for print with the long s; the Mac's recogniser for other print, with RapidOCR on the pages where that does badly, or on every page on other systems.

Events are `state`, `stage`, `progress`, `note` and `built`, each with its number and time.

### Pages

| Request | Does |
|---|---|
| `GET /v1/books/{id}/pages/{n}` | Lines with text, label, position, and how each word was settled |
| `GET /v1/books/{id}/pages/{n}/image?box=x0,y0,x1,y1` | The page, or part of it |

### Review

| Request | Does |
|---|---|
| `GET /v1/books/{id}/review?kind=` | Doubtful items, riskiest first |
| `POST /v1/books/{id}/review/{item}` | Decide one |
| `GET /v1/books/{id}/structure` | Outline beside the printed contents, removed lines, joins, hyphens |
| `GET`, `POST /v1/books/{id}/corrections` | List or add corrections of any kind |
| `DELETE /v1/books/{id}/corrections/{cid}` | Undo one |

`kind` is `word`, `missing`, `unsupported` or `garbled` for doubts about words; `label`, `broken_paragraph`, `note_mark`, `note_alone`, `table`, `sideways`, `drawing`, `contents`, `short_chapter`, `empty_page`, `labels_unchecked` or `no_text` for doubts about structure; `correction_lost` when an earlier correction no longer finds its place.

`last_check` is a fault found by comparing the finished page with its scan that could not be mended. Its `fault` says which: `missing_text`, `extra_text`, `wrong_word`, `wrong_order`, `split`, `join`, `verse`, `heading_lost`, `heading_false`, `note_false`, `note_lost` or `italics`. What was mended is in the report, under `last_check`.

```json
GET /v1/books/francis/review
{
  "counts": { "word": 1 },
  "items": [
    { "id": "070ca7db9f", "kind": "word", "page": 21, "printed": "11", "box": [620, 1190, 1204, 1262],
      "image": "/v1/books/francis/pages/21/image?box=180,1140,1690,1310",
      "question": "Which word is printed?",
      "before": "and the famous", "now": "aeternum", "after": "of the",
      "candidates": ["aeternum", "aeviternum"] }
  ]
}

POST /v1/books/francis/review/070ca7db9f
{ "decision": "text", "text": "aeviternum", "note": "checked against scan" }
```

`decision` is `accept` (keep what was used), `text`, `label`, `join` or `split`. A correction to structure that no item asked for goes to `/corrections`, where `action` is `text`, `italic` (`now` is `yes` or `no`), `label`, `join`, `split`, `hyphen`, `metadata` or `accept`:

```json
{ "page": 84, "box": [402, 310, 1290, 356], "action": "label", "now": "section_heading" }
```

Deciding does not rebuild. `POST /build` does, once, when you are ready.

### Cover and files

| Request | Does |
|---|---|
| `GET /v1/books/{id}/cover` | The current cover |
| `PATCH /v1/books/{id}/cover` | `{ "style": "type" }` or `{ "style": "scan", "page": 1 }`; `title_cover`, `colour` |
| `GET /v1/books/{id}/files` | What has been made |
| `GET /v1/books/{id}/files/{format}` | `epub`, `kindle`, `kobo`, `report`, `report.json` |

### Service

| Request | Does |
|---|---|
| `GET /v1/engines` | Each engine: ready or not, price, whether pages leave the machine |
| `GET /v1/health` | API, worker and database |

## Errors

The standard problem format (RFC 9457), with a stable `code`:

```json
{ "type": "about:blank", "status": 409, "code": "details_not_confirmed",
  "title": "Confirm the book's details first", "detail": "The title page and the catalogue give different dates." }
```

| Code | Status | When |
|---|---|---|
| `source_not_supported` | 422 | A site Rebind does not fetch from, or a plain web page |
| `file_protected` | 422 | Password or copy protection |
| `file_unreadable` | 422 | Not a PDF or image archive, or damaged |
| `too_large` | 413 | Over the upload limit |
| `details_not_confirmed` | 409 | `run` before the details are confirmed |
| `wrong_state` | 409 | Not possible in this state; the state is included |
| `not_found` | 404 | No such book, page or item |
| `not_local`, `token_needed` | 403, 401 | A request from elsewhere, or without the token |
| `confirm_needed` | 409 | `DELETE` without `?confirm={id}` |
| `idempotency_mismatch`, `in_progress` | 422, 409 | The same key for a different request, or the first one has not finished |
| `invalid_request` | 422 | A field is missing or wrong; the text names it |
| `cap_too_low` | 409 | Below what has been spent already |
| `engine_not_ready` | 503 | No key, no sign-in or no model file |

Trouble during a run is not an HTTP error. It shows in the book's `state`, `reason` and `error`.

## What the web page will need

Everything above, and nothing else: a form for a link or file, a confirmation page with details and price, a progress page, a review page showing the picture beside the choices, the structure page, and downloads. Browsers' built-in event reader cannot send a token, so a hosted version will read the stream with `fetch` or use a cookie.

## Tests that define "done"

1. Kill the worker in every stage; the book finishes and no saved page is paid for twice.
2. The same `Idempotency-Key` twice creates one book.
3. A provider out of credit gives `paused` with `provider_credit`, after one call and no retries.
4. A page that cannot be read gives `failed` and names the page. It never gives `built`.
5. `POST /build` after a correction makes no paid call.
6. A request with a foreign `Origin` is refused.
