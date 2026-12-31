# 08 — Web/API layer for the Python backend (checked 31 Dec 2026)

Markers: **[O:key]** opened by me today (key → URL under "Sources"); **[M]** memory, unverified; **[A]** my analysis. No [S]: no search snippets were used.
PyPI, npm and GitHub API responses were parsed directly. Docs pages were read through a fetch tool that summarises; quoted phrases are as it returned them.
"Date" = first upload of that version. "2026 releases" = versions first uploaded in 2026 (PyPI counts include pre-releases and maintenance branches; npm counts are stable only).

## Sources
- `P:x` = https://pypi.org/pypi/x/json · `N:x` = https://registry.npmjs.org/x · `G:o/r` = https://api.github.com/repos/o/r (plus `/commits?per_page=1`)
- FA1 https://fastapi.tiangolo.com/release-notes/ · FA2 https://fastapi.tiangolo.com/tutorial/server-sent-events/ · FA3 https://fastapi.tiangolo.com/reference/sse/
- FA4 https://fastapi.tiangolo.com/advanced/request-body-limits/ · FA5 https://fastapi.tiangolo.com/advanced/generate-clients/ · FA6 https://fastapi.tiangolo.com/how-to/extending-openapi/
- FA7 https://github.com/fastapi/fastapi/releases/tag/0.135.0 · ST1 https://github.com/Kludex/starlette/releases/tag/1.0.0
- ST2 https://starlette.dev/requests/ · ST3 https://starlette.dev/responses/
- LS1 https://github.com/litestar-org/litestar/releases · LS2 https://docs.litestar.dev/latest/usage/responses.html · LS3 https://docs.litestar.dev/latest/usage/requests.html
- DJ1 https://docs.djangoproject.com/en/6.1/releases/6.1/ · DJ2 https://docs.djangoproject.com/en/6.1/topics/http/file-uploads/
- DN1 https://github.com/vitalik/django-ninja/releases · DRF https://www.django-rest-framework.org/community/release-notes/
- UV1 https://uvicorn.dev/ · UV2 https://uvicorn.dev/settings/ · GR https://github.com/emmett-framework/granian
- MDN https://developer.mozilla.org/en-US/docs/Web/API/EventSource
- SQ1 https://sqlite.org/wal.html · SQ2 https://sqlite.org/lang_transaction.html · SQ3 https://sqlite.org/c3ref/busy_handler.html
- SA1 https://docs.sqlalchemy.org/en/21/dialects/sqlite.html · AL1 https://alembic.sqlalchemy.org/en/latest/batch.html
- TUS https://tus.io/protocols/resumable-upload · IETF https://datatracker.ietf.org/doc/draft-ietf-httpbis-resumable-upload/ · TPY https://github.com/edihasaj/tuspyserver
- CF https://developers.cloudflare.com/workers/platform/limits/ · NGX https://nginx.org/en/docs/http/ngx_http_core_module.html
- HEY https://github.com/hey-api/hey-api/releases · OTS https://github.com/openapi-ts/openapi-typescript · ORV https://github.com/orval-labs/orval · KUB https://github.com/kubb-labs/kubb
- AS1 https://astral.sh/blog · AS2 https://astral.sh/blog/ty-1.0 · AS3 https://astral.sh/blog/openai

## Recommendation

**Pick: FastAPI (pinned) on Starlette 1.x, served by Uvicorn, on Python 3.13.** Pydantic v2 models. Plain `GET` polling as the progress contract, with FastAPI's built-in SSE on top. SQLAlchemy 2.1 (sync) + Alembic on SQLite in WAL mode; Postgres later by changing the URL. Uploads as a raw streamed body written to disk. TypeScript client generated later with orval. uv + ruff + pytest + one type checker.

Facts that decide it:
1. **Everything on the needs list is now built into FastAPI.** OpenAPI 3.1 by default. [O:FA6] SSE since 0.135.0 (1 March 2026), with automatic 15-second pings and anti-buffering headers. [O:FA2] [O:P:fastapi] Per-route body size limits since 0.164.0 (18 Nov 2026). [O:FA1] [O:FA4]
2. **It is the most actively released, and its base is now 1.x.** FastAPI: 127 releases in 2026, latest 0.170.9 today. Starlette 1.0.0 shipped 22 March 2026; now 1.11.2. Litestar: 7 releases in 2026, latest 2.25.0 on 18 Oct, no 3.x release. [O:P:fastapi] [O:P:starlette] [O:P:litestar] [O:LS1]
3. **No services needed.** FastAPI has 7 direct dependencies, Uvicorn 2, SQLAlchemy 1; all plain wheels for Python 3.13. [O:P:fastapi] [O:P:uvicorn] [O:P:sqlalchemy]

**Risk to manage: FastAPI churn.** It is still 0.x and labelled "Beta". [O:P:fastapi] Twelve releases between 8 Oct and 13 Nov 2026 carried a "Breaking Changes" heading, and late December saw several releases a day. [O:FA1] [O:P:fastapi] Pin the exact version in `uv.lock` and upgrade on purpose. [A]

**Runner-up: Litestar 2.25.** Better if you value a slow, steady release line over pace: SSE, streaming and file responses are built in, and it is labelled "Production/Stable". [O:LS2] [O:P:litestar] Costs: 13 direct dependencies, a 3.0 with removals pending at an unknown date, and fewer add-ons (the tus package below is FastAPI-only). [O:P:litestar] [O:LS1] [O:TPY]

**When Django wins:** if the later website needs accounts, an admin screen and server-rendered pages. Then Django 6.1 + Django Ninja 1.8, with Django's ORM replacing SQLAlchemy and Alembic. [A]

## 1. Framework

| Package | Version | Date | 2026 releases | Licence | Python | Direct deps (no extras) |
|---|---|---|---|---|---|---|
| fastapi | 0.170.9 | 2026-12-31 | 127 | MIT | >=3.11 | 7: starlette, pydantic, anyio, typing-extensions, typing-inspection, annotated-doc, opentelemetry-api |
| starlette | 1.11.2 | 2026-12-19 | 23 | BSD-3-Clause | >=3.11 | 1: anyio |
| litestar | 2.25.0 | 2026-10-18 | 7 | MIT | >=3.8 | 13, incl. msgspec, httpx, multipart, rich, pyyaml, polyfactory |
| Django | 6.1.4 | 2026-12-02 | 33 | BSD-3-Clause | >=3.12 | 2: asgiref, sqlparse |
| django-ninja | 1.8.0 | 2026-11-08 | 18 | MIT | >=3.7 | Django, pydantic 2 |
| djangorestframework | 3.18.3 | 2026-10-06 | 7 | BSD-3-Clause | >=3.10 | django>=5.2 |
| drf-spectacular | 0.30.0 | 2026-07-06 | 1 | BSD-3-Clause | >=3.8 | 6: Django, DRF + 4 |
| blacksheep | 2.7.0 | 2026-12-23 | 12 | MIT | >=3.10 | 9 |
| sanic | 25.12.1 | 2026-05-31 | 2 | MIT | >=3.10 | 11 |
| Quart | 0.23.1 | 2026-08-29 | 4 | MIT | >=3.13 | 9 |
| robyn | 0.88.0 | 2026-06-25 | 16 | BSD | not stated | labelled "Alpha" |
| Flask | 3.1.3 | 2026-02-19 | 1 | BSD-3-Clause | >=3.9 | 6 |

All rows [O:P:&lt;package, lower case&gt;]. All of these list Python 3.13 support or have a floor at or below it. [O]

**FastAPI** (repo `fastapi/fastapi`; the SSE feature was written by its original author) [O:P:fastapi] [O:FA7]
- Async and sync handlers. [M] OpenAPI 3.1.0 generated by default. [O:FA6]
- SSE built in: `from fastapi.sse import EventSourceResponse, ServerSentEvent`, "Added in FastAPI 0.135.0". [O:FA2] [O:FA3]
- Body limits: `max_body_size` on app, router or route; unlimited if never set; 413 when exceeded. [O:FA4]
- 2026 changes: SSE (0.135.0, 1 Mar); native OpenTelemetry (0.142.0, 29 Sep) and `opentelemetry-api` is now a required dependency; Python 3.10 dropped (0.162.6, 13 Nov); body limits (0.164.0); MCP support (0.169.0, 27 Dec); `app.frontend()` for serving a built web front end (0.139–0.141). [O:FA1] [O:P:fastapi]
- No mention of a 1.0 in the release notes I read (0.138 to 0.170). [O:FA1]

**Starlette** (repo `Kludex/starlette`, same owner as Uvicorn) [O:P:starlette] [O:P:uvicorn]
- 1.0.0 on 22 March 2026. [O:ST1] [O:P:starlette]
- `request.stream()` yields body chunks "without storing the entire body to memory". [O:ST2]
- `FileResponse` streams from disk and "supports HTTP range requests". [O:ST3]
- No SSE of its own; its docs point to sse-starlette. [O:ST3]

**Litestar** (repo `litestar-org/litestar`; last commit 30 Dec 2026) [O:G:litestar-org/litestar]
- No 3.x alpha, beta or stable on PyPI or GitHub. v2.18.0 deprecates a module "for v3 removal". [O:P:litestar] [O:LS1]
- Built-in `ServerSentEvent` and `ServerSentEventMessage` (ids, retry, comment pings), `Stream` and `File` responses. [O:LS2]
- Request body limit defaults to 10 MB; raise it per route with `request_max_body_size`. [O:LS3]
- Async-first with built-in OpenAPI generation. [M] msgspec is a required dependency. [O:P:litestar]

**Django 6.1** (released 5 Aug 2026; Python 3.12–3.15) [O:DJ1]
- No SSE helper in the 6.1 notes; the tasks framework gained small changes but no new backends. [O:DJ1]
- Versioning changes: the releases planned as 7.0 and 7.1 "are now Django 2028 and 2029". [O:DJ1]
- Uploads above 2.5 MB are streamed to a temp file by default. [O:DJ2]
- Django Ninja 1.7–1.8 notes show no built-in SSE; 1.8.0 added OpenAPI 3.1 webhooks and multipart fixes. [O:DN1]
- DRF 3.17–3.18 notes mention no async views. [O:DRF] OpenAPI 3 for DRF comes from drf-spectacular, one release in 2026. [M] [O:P:drf-spectacular]

**Others.** Plain Starlette has no OpenAPI generation, so it fails one requirement. [A] BlackSheep is active; Sanic, Robyn and Flask are slow, alpha or sync. [O, table] None changes the answer. [A]

**Servers**
- uvicorn 0.58.0, 2026-12-16, BSD-3-Clause; deps click + h11. [O:P:uvicorn] HTTP/2 only through an experimental backend: "Enable HTTP/2. This requires `--http zttp`". [O:UV2]
- granian 3.0.0, 2026-12-29, BSD-3-Clause; "HTTP/1 and HTTP/2 protocols"; Python 3.11+. [O:P:granian] [O:GR]
- hypercorn 0.19.2, 2026-12-30, MIT; needs Python 3.13; depends on `h2`. [O:P:hypercorn]
- Start with Uvicorn; on the server put Caddy or nginx in front for TLS and HTTP/2. [A]

## 2. Live progress: SSE, WebSocket or polling

**Polling is the contract; SSE is the live layer; no WebSocket.** [A]
- Jobs last minutes to hours and one stage can wait 24 hours. No connection lasts that long, so `GET /jobs/{id}` must always return the full state. The command-line client can simply poll every 2–5 s. [A]
- SSE fits the web page: one-way, plain HTTP, and the browser reconnects and sends `Last-Event-ID`. FastAPI passes that header to your handler; resuming is your code's job. [O:FA2]
- WebSocket adds two-way traffic that is not needed, has no automatic reconnect, and is not described by OpenAPI. [M]
- The web process and the worker are separate, so events must come from shared storage: tail a per-job event log file, or poll the index table about once a second. Number the events so a reconnect can resume. Redis pub/sub is available on this machine but should stay optional. [A]

What each framework gives:
- FastAPI: built in. It sends "a keep alive ping comment every 15 seconds", sets `Cache-Control: no-cache` and `X-Accel-Buffering: no`, and works with any HTTP method. [O:FA2]
- sse-starlette 5.0.1 (2026-12-30, BSD-3-Clause) is no longer needed with FastAPI. It also jumped two major versions in December (4.0.0 on the 15th, 5.0.0 on the 27th). [O:P:sse-starlette] [A]
- Litestar: built in. Django and Django Ninja: write the stream yourself. [O:LS2] [O:DJ1] [O:DN1]

Known problems:
- Without HTTP/2, a browser allows 6 SSE connections per browser and domain, across all tabs. With HTTP/2 the stream limit is negotiated (default 100). [O:MDN]
- Browser `EventSource` documents only `withCredentials`; it cannot send an `Authorization` header. Use a cookie, or read the stream with `fetch`. [O:MDN] [M]
- Proxies may buffer or drop idle streams. FastAPI's header and pings cover nginx and most idle timeouts. [O:FA2] [M]
- FastAPI emits OpenAPI 3.1. I could not confirm that event payload types reach the schema, so plan to declare event models by hand for the web client. [O:FA6] [A]
- Open streams delay shutdown; set Uvicorn's `--timeout-graceful-shutdown`. [O:UV2]

## 3. Data layer

| Package | Version | Date | 2026 releases | Licence | Notes |
|---|---|---|---|---|---|
| SQLAlchemy | 2.1.10 | 2026-12-04 | 30 | MIT | 2.1.0 on 2026-09-24; 2.0.59 released the same day as 2.1.10 |
| sqlmodel | 0.0.69 | 2026-12-31 | 38 | MIT | "Beta"; pins SQLAlchemy <2.2 and pydantic >=2.13; 22 releases since October |
| alembic | 1.20.1 | 2026-10-22 | 11 | MIT | needs SQLAlchemy >=2.0 |
| aiosqlite | 0.22.1 | 2025-12-23 | 0 | MIT | no release in 2026 |
| psycopg | 3.3.11 | 2026-12-23 | 9 | LGPL-3.0-only | Postgres driver for later |
| peewee | 4.5.5 | 2026-12-27 | 29 | not in the fields read | now 4.x |
| tortoise-orm | 1.2.0 | 2026-12-19 | 13 | Apache-2.0 | labelled "Alpha" |
| piccolo | 1.40.0 | 2026-12-03 | 10 | MIT | |

All rows [O:P:&lt;package, lower case&gt;].

**Choice: SQLAlchemy 2.1 directly, sync engine, Alembic.** [A]
- The index is a few small tables. SQLModel saves little and adds a fast-moving 0.0.x package that ties SQLAlchemy and Pydantic versions together. [O:P:sqlmodel] [A]
- Use sync sessions in both web process and worker. The async SQLite driver "uses a background thread for each connection" anyway, and had no release in 2026. [O:SA1] [O:P:aiosqlite]
- Keep API models (Pydantic) separate from table models. [A]

**SQLite with a web process and a worker both writing**
- Turn on WAL once: "PRAGMA journal_mode=WAL is persistent". Then "readers do not block writers and a writer does not block readers". [O:SQ1]
- "There can only be one writer at a time", across all processes. [O:SQ1]
- Set a busy timeout on every connection; the busy handler is per connection. [O:SQ3]
- The trap: a transaction that reads first and then writes. If another connection wrote meanwhile, the write "will fail with SQLITE_BUSY", and SQLite may skip the busy handler entirely to avoid a deadlock. [O:SQ2] [O:SQ3]
- Fix: every write transaction either starts with its write statement or uses `BEGIN IMMEDIATE`. [A] In WAL mode IMMEDIATE and EXCLUSIVE are the same. [O:SQ2]
- SQLAlchemy 2.1 recommends `connect_args={"autocommit": False}` on Python 3.12+ and uses a connection pool (QueuePool) for file databases. [O:SA1]
- The older documented recipe (set `isolation_level = None`, emit `BEGIN` in a begin hook) is still there; swapping in `BEGIN IMMEDIATE` is the usual way to get immediate mode. [O:SA1] [A]
- "All processes using a database must be on the same host computer; WAL does not work over a network filesystem." [O:SQ1]
- A reader that never finishes stops checkpoints and "the WAL file will grow without bound". Keep sessions short. [O:SQ1]
- Never hold a transaction open across an LLM call or OCR run. [A]
- Do not write a row per page per stage (up to 1,000 × 10). Keep page progress in the book folder; write stage changes and totals to the database. [A]

**Path to Postgres**
- SQLite "has almost no support for the ALTER statement", so Alembic uses batch mode (copy the table). Set `render_as_batch=True`. On other databases the same operations emit normal `ALTER`, so one set of migrations serves both. [O:AL1]
- SQLAlchemy ships a `postgresql-psycopg` extra; only the URL and driver change. [O:P:sqlalchemy] [A]
- psycopg is LGPL; importing it from permissively licensed code is normally fine, but note it. [O:P:psycopg] [A]
- Avoid SQLite-only SQL in queries, and test migrations on Postgres in Docker before the move (Docker is on the machine). [A]

## 4. Large uploads (up to about 500 MB)

**Plain streaming to disk is enough now. Add tus only for public uploads.** [A]
- On the Mac the client and server share a disk: pass a path or a URL and skip uploading. [A]
- For the API: a `PUT` with a raw PDF body. Loop over `request.stream()`, write to a temp name in the job folder, check the `%PDF-` header, then rename. Memory stays flat. [O:ST2] [A]
- Set `max_body_size` on that one route (for example 600 MB) and a small limit on the app. FastAPI counts bytes even without `Content-Length` and returns 413. [O:FA4]
- FastAPI warns that a handler reading the body itself may start before the size is known, so finish reading before "publishing" the file. The temp-then-rename step covers this. [O:FA4] [A]
- Multipart `UploadFile` also works (a spooled temp file), but it lands in the system temp directory and must be copied again. [O:ST2] [A]
- Litestar: same pattern, after raising its 10 MB default. Django: temp-file handler above 2.5 MB. [O:LS3] [O:DJ2]
- Later, behind a proxy: nginx defaults to a 1 MB body limit, and Cloudflare caps bodies at 100 MB on Free and Pro and 200 MB on Business. [O:NGX] [O:CF] A 500 MB single request will not pass Cloudflare on those plans. [A]
- That is the point where tus (or chunked uploads) earns its place, along with weak mobile connections. [A]
- tus is at protocol 1.0.0 (2016). The IETF replacement, "Resumable Uploads for HTTP", is draft 16 (Nov 2026), in working-group last call, not yet an RFC. [O:TUS] [O:IETF]
- tuspyserver 4.4.8 (2026-12-30, MIT) is "a FastAPI router implementing a tus upload protocol server", local or S3 storage. It is a small project (36 stars) releasing on every push. [O:P:tuspyserver] [O:TPY] Review it before trusting it. [A]

## 5. Typed TypeScript client from OpenAPI

| Tool | Version | Date | 2026 releases | Licence | State |
|---|---|---|---|---|---|
| orval | 8.57.0 | 2026-12-27 | 77 | MIT | active; repo pushed 31 Dec |
| @kubb/core | 5.45.7 | 2026-12-31 | 281 | MIT | active; v6 in beta |
| @hey-api/openapi-ts | 0.99.0 | 2026-06-22 | 37 | MIT | **stalled**: last commit 30 Sep, nothing published since |
| openapi-typescript | 7.13.0 | 2026-02-11 | 2 | MIT | **dead**: npm-deprecated, repo archived 30 Dec 2026 |
| openapi-fetch | 0.17.0 | 2026-02-11 | 3 | MIT | lives in the same archived repo |
| @openapitools/openapi-generator-cli | 2.45.0 | 2026-12-24 | 30 | Apache-2.0 | active; wrapper around a Java tool |
| swagger-typescript-api | 13.15.0 | 2026-11-23 | 40 | MIT | active |

Rows [O:N:&lt;name&gt;]; state from [O:G:orval-labs/orval] [O:G:hey-api/hey-api] [O:G:openapi-ts/openapi-typescript] [O:HEY] [O:OTS] [O:KUB].

- openapi-typescript's npm notice: "in maintenance mode, and will not be getting any new updates or security fixes. please move to an alternative package." [O:N:openapi-typescript]
- FastAPI's docs still name Hey API as the TypeScript choice, but it has not shipped since June. [O:FA5] [O:N:@hey-api/openapi-ts]
- orval generates models and requests for "native fetch", React Query, SWR, Vue Query, Zod and mocks from "any valid OpenAPI v3" file. [O:ORV]
- Kubb "reads OpenAPI 2.0, 3.0, 3.1, and 3.2" and generates types, fetch or axios clients, query hooks, Zod and MSW. [O:KUB]
- **Pick orval with the fetch client when the web page starts; Kubb is the alternative.** [A] This area moved a lot in 2026, so re-check on the day. [A]
- Nothing to decide now. The Python side only has to export a stable `openapi.json`; commit it and regenerate in CI. [A]

## 6. Developer tooling

| Tool | Version | Date | 2026 releases | Licence | Milestone |
|---|---|---|---|---|---|
| uv | 0.14.0 | 2026-12-17 | 100 | MIT OR Apache-2.0 | matches the installed version |
| ruff | 0.17.8 | 2026-12-17 | 47 | MIT | 0.17.0 on 2026-10-09 |
| ty | 1.5.0 | 2026-12-17 | 113 | MIT | **1.0.0 on 2026-12-01** |
| pyrefly | 1.5.3 | 2026-12-08 | 63 | MIT | 1.0.0 on 2026-05-12 |
| mypy | 2.5.0 | 2026-12-16 | 11 | MIT | 2.0.0 on 2026-05-06 |
| pyright | 1.1.414 | 2026-09-10 | 7 | MIT | slowed: nothing since September |
| basedpyright | 1.40.3 | 2026-12-23 | 25 | MIT | |
| zuban | 0.11.2 | 2026-12-07 | 22 | AGPL-3.0-only | |
| pytest | 9.2.0 | 2026-10-27 | 4 | MIT | |
| pytest-asyncio | 1.5.0 | 2026-11-12 | 8 | Apache-2.0 | 2.0.0a1 pre-release exists |
| httpx | 0.29.0 | 2026-11-26 | 4 | BSD-3-Clause | first release since Dec 2024 |

All rows [O:P:&lt;name&gt;]; pyright also [O:N:pyright] [O:G:microsoft/pyright].

- ty 1.0: "now stable and ready for production use", with "built-in support for ... Pydantic, Django, pytest, and attrs". SQLAlchemy is not mentioned. [O:AS1] [O:AS2]
- The vendor reports 14 false positives and 13 false negatives for ty on the typing conformance suite, against 190 and 109 for mypy. [O:AS2]
- Astral (uv, ruff, ty) announced on 19 March 2026 that it is joining OpenAI: "OpenAI will continue supporting our open source tools". The post does not mention licences; PyPI still shows MIT / Apache. [O:AS3] [O:P:uv] [O:P:ruff] [O:P:ty]
- Pyright's last release was 9 Sep 2026 on npm (10 Sep for the PyPI wrapper); the last commit (10 Dec) is "Push Pylance changes to Pyright". Not archived. [O:N:pyright] [O:G:microsoft/pyright]
- zuban is AGPL; avoid it in a project that may be published under a permissive licence. [O:P:zuban] [A]
- **Pick:** uv + ruff + pytest, and ty as the checker with mypy 2.x as the fallback if ty mishandles SQLAlchemy models. The checker choice does not affect the framework choice. [A]
- Python 3.13 is fine everywhere: FastAPI, Starlette, SQLAlchemy 2.1 and Uvicorn need 3.11+; Kraken 7.3 needs >=3.10,<3.15; torch 2.16.0 needs 3.11+. [O:P:fastapi] [O:P:kraken] [O:P:torch]
- Test the API in-process with pytest and httpx. [M]

## 7. Is there a reason not to write the API in Python?

No. [A] Every engine is Python, and the API does little work itself: it reads an index table, serves files from job folders and relays progress. A TypeScript or Go front would add a second toolchain and install step (against the single-command goal), a hand-made job protocol between two languages, and two copies of every model. What it would buy is raw request throughput, which does not matter for one user and a few jobs. End-to-end types come anyway from the OpenAPI file. [A] The Python option is light (ten direct dependencies for FastAPI + Uvicorn + SQLAlchemy) and, as of 2026, FastAPI covers SSE, body limits and static front-end serving itself. [O:P:fastapi] [O:P:uvicorn] [O:P:sqlalchemy] [O:FA1] The one real cost is FastAPI's release churn, which a lockfile contains. [A]

## Not verified

- **Nothing was installed or run.** No code was tested on Python 3.13; compatibility is from package metadata only.
- **FastAPI:** whether SSE event types appear in the OpenAPI schema; why `opentelemetry-api` is a hard dependency; what `app.frontend()` does in detail; the `httpx2` package named in its extras; release notes older than 0.138 (apart from 0.135.0).
- **Starlette 1.0:** the list of breaking changes (the release page only links out). The in-memory threshold of `UploadFile` is from memory.
- **Litestar:** 3.0 timing; who maintains it today; its OpenAPI version; its pub/sub "channels".
- **Django / DRF:** async and streaming behaviour beyond what the release notes say. "DRF views are sync" is from memory.
- **SSE:** that `EventSource` cannot set headers, and typical proxy idle timeouts, are from memory. WebSocket claims are from memory.
- **Uvicorn HTTP/2:** maturity of the `zttp` backend and whether it needs TLS. Granian 3.0's changes.
- **SQLite / SQLAlchemy:** the exact 2.1 recipe for `BEGIN IMMEDIATE` and for setting WAL and busy-timeout pragmas (not in the parts of the page I read); how Python's `sqlite3` behaves with `autocommit=False`; `UPDATE … RETURNING` and `SKIP LOCKED` for job claiming.
- **TypeScript tools:** why Hey API stopped and whether it will resume; how well orval and Kubb handle FastAPI's 3.1 output; SSE typing in any of them. None was run.
- **tus:** tuspyserver's code quality; browser client status (tus-js-client's last stable release is from January 2025 [O:N:tus-js-client]).
- **Type checkers:** ty's handling of SQLAlchemy; pyrefly and mypy feature comparisons; pyright's future.
- **Licences and maintainers:** only the licence fields on PyPI, npm and GitHub were read. No licence texts, and no governance pages.
- **Counts:** "2026 releases" on PyPI include pre-releases and old-branch releases, so they overstate Django and SQLAlchemy.
