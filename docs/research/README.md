# Research appendices

The first seven reports are the detail behind [`../RESEARCH.md`](../RESEARCH.md). Each was compiled on 30 and 31 December 2026 by a separate research pass with one question, then read in full and used to write the main document. A handful of their key claims were checked again against the primary source (listed in section 11 of the main document).

| File | Question |
|---|---|
| [`01-hosted-ocr.md`](01-hosted-ocr.md) | Hosted OCR and document APIs: Mistral, Google, Azure, AWS, Gemini, OpenAI, Datalab, ABBYY, Transkribus |
| [`02-open-ocr.md`](02-open-ocr.md) | Open-weight and locally runnable OCR models and engines, the two leaderboards, licences, what runs on Apple Silicon |
| [`03-faithfulness.md`](03-faithfulness.md) | How vision-language OCR goes wrong on old print, how to detect it, and whether LLM correction helps |
| [`04-epub-craft.md`](04-epub-craft.md) | What a well-made EPUB 3 contains, how Standard Ebooks does it, reading-system behaviour, a 70-item checklist |
| [`05-existing-tools.md`](05-existing-tools.md) | pdf-craft, Marker, MinerU, olmOCR, Docling, the Internet Archive's tools, Calibre, and human workflows |
| [`06-testset-eval.md`](06-testset-eval.md) | Test books with matching reference texts, and how to score output |
| [`07-licences-law.md`](07-licences-law.md) | Software, model and API licences; copyright in old books; terms of the source sites |
| [`08-api-layer.md`](08-api-layer.md) | The web and API layer: framework, live progress, database, large uploads, typed web client, tooling |
| [`09-job-runner.md`](09-job-runner.md) | How to run long, multi-stage jobs: workflow engines, task queues, or a small worker loop |
| [`10-book-sources.md`](10-book-sources.md) | Links, libraries, PDFs and image folders: what each allows and how to fetch it safely |
| [`11-covers.md`](11-covers.md) | Cover sizes, drawing a typographic cover, fonts, using the scan's own |
| [`12-lessons-from-an-earlier-service.md`](12-lessons-from-an-earlier-service.md) | What an earlier OCR service of the owner's got wrong and fixed |

Reports 08 and 09 were added on 31 December 2026, after the plan, when the owner asked for Rebind to be built as an API first. Reports 10 to 12 followed the same day. The plan was rewritten to use all five. For 08 and 09, their recommendations were read and these claims checked again at the source: the current versions, dates and licences of FastAPI, Starlette, Uvicorn, SQLAlchemy, Alembic, Litestar, SQLModel, Huey and DBOS on PyPI; that FastAPI has had server-sent events built in since 0.135.0; and DBOS's statement that its Conductor service is required for correct recovery with more than one process.

## How to read the markers

Every report marks where each claim came from. The letters differ slightly between files; each file's opening section defines its own. In general:

- **OPENED** or **[O]**: the page, file or API response was opened and read during the research.
- **SNIPPET** or **[S]**: seen only as a search-result snippet. Treat as a lead.
- **[M]**: background knowledge, not verified. Treat as a lead.
- **[A]** or "my reading": the report's own analysis or recommendation.

Quotations from web pages reached the reports through a fetch tool that summarises pages, so wording inside quotation marks should be checked against the source before it is quoted anywhere else.

The reports were written before the pilot's second set of pages was measured. Where a report and the pilot disagree, the main document says so and goes with the measurement. One known case: report 02 records that the CATMuS-Print model keeps the long s, following its Zenodo record; in the pilot it wrote a plain s throughout.
