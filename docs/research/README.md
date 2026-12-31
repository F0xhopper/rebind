# Research appendices

These seven reports are the detail behind [`../RESEARCH.md`](../RESEARCH.md). Each was compiled on 30 and 31 December 2026 by a separate research pass with one question, then read in full and used to write the main document. A handful of their key claims were checked again against the primary source (listed in section 11 of the main document).

| File | Question |
|---|---|
| [`01-hosted-ocr.md`](01-hosted-ocr.md) | Hosted OCR and document APIs: Mistral, Google, Azure, AWS, Gemini, OpenAI, Datalab, ABBYY, Transkribus |
| [`02-open-ocr.md`](02-open-ocr.md) | Open-weight and locally runnable OCR models and engines, the two leaderboards, licences, what runs on Apple Silicon |
| [`03-faithfulness.md`](03-faithfulness.md) | How vision-language OCR goes wrong on old print, how to detect it, and whether LLM correction helps |
| [`04-epub-craft.md`](04-epub-craft.md) | What a well-made EPUB 3 contains, how Standard Ebooks does it, reading-system behaviour, a 70-item checklist |
| [`05-existing-tools.md`](05-existing-tools.md) | pdf-craft, Marker, MinerU, olmOCR, Docling, the Internet Archive's tools, Calibre, and human workflows |
| [`06-testset-eval.md`](06-testset-eval.md) | Test books with matching reference texts, and how to score output |
| [`07-licences-law.md`](07-licences-law.md) | Software, model and API licences; copyright in old books; terms of the source sites |

## How to read the markers

Every report marks where each claim came from. The letters differ slightly between files; each file's opening section defines its own. In general:

- **OPENED** or **[O]**: the page, file or API response was opened and read during the research.
- **SNIPPET** or **[S]**: seen only as a search-result snippet. Treat as a lead.
- **[M]**: background knowledge, not verified. Treat as a lead.
- **[A]** or "my reading": the report's own analysis or recommendation.

Quotations from web pages reached the reports through a fetch tool that summarises pages, so wording inside quotation marks should be checked against the source before it is quoted anywhere else.

The reports were written before the pilot's second set of pages was measured. Where a report and the pilot disagree, the main document says so and goes with the measurement. One known case: report 02 records that the CATMuS-Print model keeps the long s, following its Zenodo record; in the pilot it wrote a plain s throughout.
