# Rebind: the API

The contract for step 4 of [`PLAN.md`](PLAN.md). Not built yet. The command line uses it first, a web page later. FastAPI will publish the same thing as OpenAPI, and this file is replaced by that once it exists.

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
| `built` | There is an EPUB. `open_items` says how much is left to review. |
| `failed` | Cannot go on. `error` says what and on which page. |

A built book with open items is still a book: review never blocks the build.

## Endpoints

### Books

| Request | Does |
|---|---|
| `POST /v1/books` | Create from a link or a path on this machine |
| `PUT /v1/books/upload?filename=` | Create from a PDF, ZIP or CBZ sent as the raw body |
| `GET /v1/books` | List, newest first |
| `GET /v1/books/{id}` | The whole state |
| `PATCH /v1/books/{id}` | Confirm or change details, page order and editorial settings |
| `DELETE /v1/books/{id}` | Remove the book and its folder; needs `?confirm={id}` |

```json
POST /v1/books
{ "source": { "type": "link", "url": "https://archive.org/details/francisofassisi00chesuoft" } }

202 Accepted
{ "id": "bk_7f3a", "state": "collecting" }
```

`source.type` is `link` or `path`. A link Rebind will not fetch from is refused with `source_not_supported` and the advice to download the PDF.

```json
GET /v1/books/bk_7f3a
{
  "id": "bk_7f3a",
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
    { "name": "structure", "state": "waiting" },
    { "name": "build", "state": "waiting" }
  ],
  "cost": { "estimate_usd": [0.70, 1.90], "spent_usd": 0.21, "cap_usd": 5.00 },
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
POST /v1/books/bk_7f3a/run
{ "cap_usd": 5.00, "quality": "standard", "checker": "local" }
```

- `quality`: `standard` (Haiku reads), `careful` (Sonnet reads), `offline` (nothing leaves the machine).
- `checker`: `local` (Kraken, or the Archive's text) or `cloud` (Google Cloud Vision, modern print only).
- Details must be confirmed first, or the answer is `details_not_confirmed`.

Events are `state`, `progress`, `spend`, `item` and `built`, each carrying its number, time and the changed part of the book.

### Pages

| Request | Does |
|---|---|
| `GET /v1/books/{id}/pages/{n}` | Lines with text, label, position, and how each word was settled |
| `GET /v1/books/{id}/pages/{n}/image?box=x0,y0,x1,y1` | The page, or part of it |

### Review

| Request | Does |
|---|---|
| `GET /v1/books/{id}/review?kind=&state=open` | Doubtful items, riskiest first |
| `POST /v1/books/{id}/review/{item}` | Decide one |
| `GET /v1/books/{id}/structure` | Outline beside the printed contents, removed lines, joins, hyphens |
| `GET`, `POST /v1/books/{id}/corrections` | List or add corrections of any kind |
| `DELETE /v1/books/{id}/corrections/{cid}` | Undo one |

`kind` is `omission`, `invention`, `word`, `number`, `footnote`, `label`, `join`, `heading`, `hyphen`, `unsupported` or `details`.

```json
GET /v1/books/bk_7f3a/review
{
  "counts": { "word": 3, "join": 1 },
  "items": [
    { "id": "it_19", "kind": "word", "page": 120, "box": [1310, 2204, 1466, 2240],
      "image": "/v1/books/bk_7f3a/pages/120/image?box=1240,2190,1900,2260",
      "candidates": [ { "text": "aeternum", "by": "claude-haiku-5-5" },
                      { "text": "aeviternum", "by": "kraken" } ],
      "used": "aeternum", "why": "the judge chose neither" }
  ]
}

POST /v1/books/bk_7f3a/review/it_19
{ "decision": "text", "text": "aeviternum", "note": "checked against scan" }
```

`decision` is `accept` (keep what was used), `text`, `label`, `join` or `split`. A correction to structure that no item asked for goes to `/corrections`, in the form given in PLAN section 5.4:

```json
{ "page": 84, "box": [402, 310, 1290, 356], "action": "label", "now": "heading:2" }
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
| `cap_too_low` | 409 | Below what has been spent already |
| `engine_not_ready` | 503 | No key, no sign-in or no model file |

Trouble during a run is not an HTTP error. It shows in the book's `state`, `reason` and `error`.

## What the web page will need

Everything above, and nothing else: a form for a link or file, a confirmation page with details, page order and price, a progress page, a review page showing the picture beside the choices, the structure page, and downloads. Browsers' built-in event reader cannot send a token, so a hosted version will read the stream with `fetch` or use a cookie.

## Tests that define "done"

1. Kill the worker in every stage; the book finishes and no saved page is paid for twice.
2. The same `Idempotency-Key` twice creates one book.
3. A provider out of credit gives `paused` with `provider_credit`, after one call and no retries.
4. A page that cannot be read gives `failed` and names the page. It never gives `built`.
5. `POST /build` after a correction makes no paid call.
6. A request with a foreign `Origin` is refused.
