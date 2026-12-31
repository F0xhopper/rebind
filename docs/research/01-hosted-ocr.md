# Hosted OCR and document-parsing APIs — research slice 01

Research date: 31 December 2026. Anthropic/Claude is excluded (handled separately).

## How to read this file

- **[O]** = I opened the page (or its public price-list API) today. **[S]** = I saw only a search-result snippet; treat as a lead, not a fact.
- Pages were read through a fetch tool that returns a model-written extract, so "quoted" strings are quotes as that extract relayed them. Where I read the raw page or raw data myself (Azure retail price API, AWS price-list JSON, the CHURRO PDF, AWS and Microsoft docs pages) I say **[O, raw]**.
- Per-page cost estimates for Gemini and OpenAI are **my arithmetic** from list prices, and are labelled as such. Measured costs from independent benchmarks are given beside them, because they differ a lot.
- "Not found" means I looked and did not find it; it does not mean the feature does not exist.

## Cross-cutting findings (read these first)

1. **No hosted service has published or independent evidence on 18th-century English long-s print specifically.** The closest independent evidence is Clifford et al. (July 2026) on English print 1612–1807, which tested Gemini 3.5 Flash and four open models but none of Mistral OCR, Google Document AI, Azure, Textract, ABBYY or Transkribus. https://working-papers-in-critical-search.github.io/paper-004-ocr-benchmark/ [O]
2. **Silent normalisation is a documented failure of every model family that reads with a language model.** Evidence: "orthographic normalization, spurious content generation, semantic substitutions" (Gardella et al., ICDAR 2026 workshop) https://arxiv.org/abs/2607.24077 [O]; "selective linguistic regularization and orthographic normalization" for a VLM on 18th-century English print (Vesalainen et al., ICDAR 2026) https://arxiv.org/abs/2602.14524 [O]; "16 of 45 transcripts 'corrected' a deliberate misspelling" (OpenRouter test, 10 Nov 2026) https://openrouter.ai/blog/insights/best-ocr-model/ [O].
3. **Gemini's RECITATION block is live and unresolved on public-domain book text as of December 2026**, with no setting to disable it. Three forum threads and one paper, details in section 5.
4. **Only the three classic cloud OCR engines (Google Document AI, Azure, AWS Textract) return per-word bounding boxes and per-word confidence as standard.** Mistral OCR 4.1 returns per-word confidence but boxes only per block. Datalab sells word boxes with confidence as a paid add-on. General LLMs return neither.
5. **Mistral's own documentation concedes two things that matter here:** it can invent text on blank pages, and "The model can be wrong with high confidence." https://docs.mistral.ai/capabilities/document_ai/basic_ocr/ [O]
6. **Gemini 3.8 Flash doubles in price on 1 January 2027** (the day after this report). https://aistudio.google.com/docs/pricing [O]

---

## 1. Mistral OCR (deepest section)

### (a) Version and dates

- Current model: **OCR 4.1**, ids `mistral-ocr-4-1`, `mistral-ocr-4`, `mistral-ocr-latest`; labelled "Premier, GA". https://docs.mistral.ai/models/model-cards/ocr-4-1 [O]
- Timeline from Mistral's changelog: OCR 4 released 23 June 2026 ("block extraction and flexible page ranges"); OCR 4.1 released 16 July 2026, same day as "OCR API: block-level confidence score granularity"; OCR 4.1 GA 31 August 2026; deprecation notice for `mistral-ocr-4-0` 29 September 2026. https://docs.mistral.ai/resources/changelogs [O]
- OCR 4.0 card: "This model is deprecated since September 29, 2026." No retirement date given. https://docs.mistral.ai/models/model-cards/ocr-4-0 [O]
- Previous generation still available: OCR 3, `mistral-ocr-2512`, published 17 December 2025. https://mistral.ai/news/mistral-ocr-3 [O]
- Launch post for OCR 4 is dated 23 June 2026. https://mistral.ai/news/ocr-4 [O]

### (b) Price

- OCR 4.1: **$4 per 1,000 pages**. OCR 3: **$2 per 1,000 pages**. https://docs.mistral.ai/inference/pricing [O]
- Batch API: 50% off, so **$2 per 1,000 pages** for OCR 4. https://mistral.ai/news/ocr-4 [O]
- Annotations ("Document AI"): **$5 per 1,000 annotated pages**. https://docs.mistral.ai/models/model-cards/ocr-4-1 [O] and https://mistral.ai/news/ocr-4 [O]
- Batch annotated pages $2.50 per 1,000: third-party only. https://www.activepieces.com/blog/mistral-ocr-pricing-2026-cost-per-1000-pages [S]
- OCR 3 for comparison: $2 per 1,000, $1 batch, $3 annotated. https://mistral.ai/news/mistral-ocr-3 [O]
- Regional inference adds 10% on supported models. https://docs.mistral.ai/inference/pricing [O]
- **Free tier: contradictory.** Mistral's usage-limits page says "Free mode includes a monthly allowance for trying Vibe and Studio, but no API usage" and that requests from free-mode keys "fail with HTTP status 402 (code 2314)". https://docs.mistral.ai/admin/billing-usage/usage-limits [O]. A third-party pipeline published 15 December 2026 says "Experiment accounts are free through console.mistral.ai". https://zenodo.org/records/25255219 [O]. Mistral's help article on the Experiment plan returned HTTP 404 when I opened it. https://help.mistral.ai/en/articles/455206-how-can-i-try-the-api-for-free-with-the-experiment-plan [O, 404]. Working assumption: no free API tier for OCR; needs a check in the console.

### (c) Output

- Request: `POST /v1/ocr`. Parameters include `pages`, `table_format` (`markdown` or `html`), `include_image_base64`, `image_limit`, `image_min_size`, `include_blocks` (default `true`), `extract_header`, `extract_footer`, `confidence_scores_granularity` (`page`, `block` or `word`). https://docs.mistral.ai/capabilities/document_ai/basic_ocr/ [O]
- Response per page: `index`, `markdown`, `images`, `dimensions` (`dpi`, `height`, `width`), `tables`, `hyperlinks`, `header`, `footer`, `confidence_scores`, `blocks`. Same URL [O]
- **Bounding boxes are block-level (paragraph-level) for text, plus image boxes.** Each block has `top_left_x`, `top_left_y`, `bottom_right_x`, `bottom_right_y`, `content`, `type`, `confidence_scores`. "Each block has a type, a content, and a bounding box." No word-level or line-level boxes are documented. Same URL [O]. The model card says "paragraph-level bounding boxes, structural block labels, and block-level confidence scores". https://docs.mistral.ai/models/model-cards/ocr-4-1 [O]
- Block `type` values: `text`, `title`, `list`, `image`, `table`, `equation`, `caption`, `code`, `references`, `aside_text`, `header`, `footer`, `signature`. **There is no footnote type.** https://docs.mistral.ai/capabilities/document_ai/basic_ocr/ [O]
- **Confidence scores exist at three levels.** Page: `average_page_confidence_score`, `minimum_page_confidence_score`. Block: `average_content_confidence_score`, `minimum_content_confidence_score`, `block_type_confidence_score`. Word: `word_confidence_scores`, "one entry per word, with its text, confidence, and start_index in the page's Markdown". Same URL [O]. So a low-confidence word can be located in the Markdown by character offset, but not on the page image except through its enclosing block.
- Blocks require OCR 4.1; OCR 3 returns an empty `blocks` list. Same URL [O]
- Reading order: "Each page has a blocks list, in reading order". Multi-column handling is not described. Same URL [O]
- Tables: Markdown, or HTML with colspan/rowspan. https://mistral.ai/news/mistral-ocr-3 [O]
- Headers and footers: returned in separate `header` / `footer` fields when `extract_header` / `extract_footer` are set. https://docs.mistral.ai/capabilities/document_ai/basic_ocr/ [O]
- Images: cropped image regions with coordinates and optional base64; referenced from the Markdown. Same URL [O]
- **Annotations (structured output).** `bbox_annotation_format` gives "one annotation for each image that Mistral OCR extracts from the document" (charts, logos, stamps, signatures, photos). **It applies to extracted images, not to text.** `document_annotation_format` returns one JSON object for the whole document, filled against a JSON schema you supply; `document_annotation_prompt` adds instructions. "Document annotation reads only the first eight extracted images." A second model (`mistral-small-2603`) fills the schema. https://docs.mistral.ai/capabilities/document_ai/annotations/ [O] and https://mistral.ai/news/ocr-4 [O]. The earlier 8-page limit on document annotations was removed on 27 January 2026. https://docs.mistral.ai/resources/changelogs [O]
- Relevance to this project: annotations are a schema-extraction feature (invoice fields, figure captions). They add a second LLM pass over the text, which is the opposite of what a fidelity-first pipeline wants. Plain OCR output with `include_blocks` and `confidence_scores_granularity: "word"` is the relevant mode.

### (d) Languages and historical type

- "supports 170 languages across 10 language groups". The post names English, Western Europe, Eastern Europe, Middle Eastern, Chinese, East Asian, Southeast Asian and a "Specialized" group; **Latin is not named, and I found no full language list.** https://mistral.ai/news/ocr-4 [O]
- The OCR 4 post does not mention handwriting, historical documents or old print. Same URL [O]. The OCR 3 post lists "digitizing handwritten or historical documents" as a use case with no numbers. https://mistral.ai/news/mistral-ocr-3 [O]
- Long s, ligatures (æ, œ): not found in any Mistral source.

### (e) Independent evidence

- **CHURRO (Stanford, EMNLP 2025; tested the original March 2025 Mistral OCR).** Printed subset, normalised Levenshtein similarity, higher is better: Mistral OCR English 79.3, Latin 79.8, average 64.0. Same table: Azure OCR English 86.1, Latin 82.6, average 71.9; Gemini 2.5 Pro English 93.3, Latin 87.5, average 80.9; fine-tuned CHURRO 3B English 91.0, Latin 92.0, average 82.3. Handwritten average: Mistral OCR 29.4, Azure OCR 47.7. https://arxiv.org/pdf/2509.19768 [O, raw PDF, Table 1 and Table 2]. Two model generations old.
- **METATR (Boillet, Tarride, Kermorvant; 26 May 2026; "Mistral OCR", version unstated, predates OCR 4).** Average rank: Gemini 3 Pro 1, Claude Opus 4.5 2, Azure Layout 5, Mistral OCR 7, GPT-5.1 9. On German historical newspapers 1868/1877 (BnL): Gemini 5.7% CER, **Mistral OCR 73.4% CER**. On English/French newspapers 1925–1930 (FINLAM): Gemini 0.5%, Mistral OCR 1.5%. "Mistral models perform significantly worse" than Gemini and Claude. Hallucination check on five documents: Mistral OCR 0/5. https://arxiv.org/html/2605.26712 [O]
- **Independent olmOCR-Bench rerun of OCR 4 (single author, unreviewed, 2026).** 223 tests over 40 documents. Pass rates: Mistral OCR 4 overall 74.9 (first of nine), tables 94.3, reading order 73.3, **old scans 57.4** (Qwen3-VL 235B scored 61.7 there), math 68.4. Comparators overall: Qwen3-VL 72.6, GPT-5.5 71.3, Claude Opus 4.8 71.3, Gemini 3.1 Pro 70.4, Marker 55.2, LlamaParse 32.7. https://github.com/ukanwat/ocr4-structure-benchmark [O]
- **Public olmOCR-Bench leaderboard.** OCR 4 "currently ranks third, behind open models like Chandra OCR 2", against Mistral's claim of the top score (85.20). https://venturebeat.com/data/mistral-launches-ocr-4-turning-document-extraction-into-a-full-enterprise-ai-play [O], 24 June 2026
- **Practitioner pipeline for historical print periodicals pinned to `mistral-ocr-4-1` (Research Library for the History of Education, v3.0.0, 15 December 2026).** It runs a Tesseract cross-check that "detects text that Mistral OCR invents, above all on blank pages." No error rates reported. https://zenodo.org/records/25255219 [O]
- **Vendor's own admissions.** "Mistral OCR can return text for a page that is blank or nearly blank, although the document has no such text." "A high score doesn't guarantee that the text is correct. The model can be wrong with high confidence." Blank pages, complex tables, handwriting and sideways scans are named as sources of "incomplete or incorrect" results. https://docs.mistral.ai/capabilities/document_ai/basic_ocr/ [O]
- **Modern degraded scans (not historical).** OpenRouter, 10 November 2026: "Mistral OCR" 258 of 264 key values, second of 17, at $2.02 per 1,000 pages (the price suggests OCR 3). https://openrouter.ai/blog/insights/best-ocr-model/ [O]
- Vendor benchmarks, for the record only: OlmOCRBench 85.20, OmniDocBench 93.07, 72% human-preference win rate; Mistral itself calls them "directional rather than definitive". https://mistral.ai/news/ocr-4 [O]
- 2025 Hacker News reports of looping hallucination and dropped content concern the first release. https://news.ycombinator.com/item?id=43282905 [S]
- **Not found:** any test of OCR 4 or 4.1 on long-s type, on Latin, on footnote-heavy pages, or on two-column books.

### (f) Limits and terms

- "Each document that you send to Mistral OCR must be 50 MB or less." "A PDF can have up to 1,000 pages". Files API upload limit 512 MB. https://docs.mistral.ai/resources/known-limitations [O]
- **Resolution trap:** "Mistral OCR renders each PDF page with its long side at about 1,024 pixels, and keeps an image at its own size." A 1,500×2,300 px page sent inside a PDF would be read at under half its linear resolution, which matters for small-type footnotes. Sending page images avoids the downscale. https://docs.mistral.ai/capabilities/document_ai/basic_ocr/ [O]
- Rate limits: pages per minute and requests per minute, both enforced, numbers shown only in the account console (header `x-ratelimit-limit-ocr-pages-minute`). Batch requests do not count against them. https://docs.mistral.ai/resources/known-limitations [O]
- Batch: file up to 512 MB; inline batch fewer than 10,000 requests and 2.5 MiB body. Same URL [O]
- Retention: no default retention period is stated on the pages I opened. Zero data retention covers `/v1/ocr` but must be requested, pay-as-you-go only, approved at Mistral's discretion; the Files API and batch files are outside it. https://docs.mistral.ai/admin/monitor-comply/zero-data-retention [O]. A 30-day abuse-monitoring window is reported by third parties only. https://www.developersdigest.tech/models/data-retention/mistral [S]
- Training: in Studio free mode "we may use your data (input and output) to train our artificial intelligence models"; pay-as-you-go customers "have the right to opt out at any time" (so it is an opt-out, not a default exclusion). https://help.mistral.ai/en/articles/323757-do-you-use-my-user-data-to-train-your-artificial-intelligence-models [O]
- Self-hosting of OCR 4: "available to enterprise customers" only. https://mistral.ai/news/ocr-4 [O]
- Bring-your-own-key: nothing found that restricts it. Users need a paid account, and should be told to opt out of training.

---

## 2. Google Cloud: Document AI (Enterprise Document OCR, Layout Parser) and Cloud Vision

### (a) Versions and dates

- Enterprise Document OCR: latest stable `pretrained-ocr-v2.1-2024-08-07`; release candidate `pretrained-ocr-v2.1.1-2025-01-31` (not in US, EU or asia-southeast1). No newer OCR processor version in two years. https://docs.cloud.google.com/document-ai/docs/processors-list [O]
- Layout Parser: stable GA `pretrained-layout-parser-v3.5-2026-07-09`, built on Gemini 3.5 Flash, release date listed as 18 November 2026. Older stable `v1.0-2024-06-03` is not Gemini-based. Release candidates run on Gemini 2.5, 3.0 and 3.1 Flash-Lite. https://docs.cloud.google.com/document-ai/docs/layout-parse-chunk [O]
- Cloud Vision `DOCUMENT_TEXT_DETECTION`: model version and date not found.

### (b) Price

- Enterprise Document OCR: first 1,000 pages $0; **$1.50 per 1,000 pages** to 5,000,000; $0.60 above. OCR add-ons $6 per 1,000. **Layout Parser $10 per 1,000 pages.** No batch discount; 1-year and 3-year savings plans take 10% and 20% off. Page does not say whether the free 1,000 is monthly. https://cloud.google.com/document-ai/pricing [O]
- Cloud Vision text detection and document text detection: first 1,000 units per month free; **$1.50 per 1,000** to 5,000,000; $0.60 above. Each PDF page is one unit. https://cloud.google.com/vision/pricing [O]

### (c) Output

- Enterprise OCR returns a `Document` with `pages[]` containing `blocks`, `paragraphs`, `lines`, `tokens` (words) and optionally `symbols` (`enableSymbol`). https://docs.cloud.google.com/document-ai/docs/enterprise-document-ocr [O]
- Each of those carries a `layout` with `textAnchor`, `confidence` (0–1), `boundingPoly` and `orientation`. So **word-level and character-level boxes and confidence are both available**. https://docs.cloud.google.com/document-ai/docs/reference/rest/v1/Document [O]
- Extras: `detectedLanguages` with confidence, `detectedBreak` on tokens, `styleInfo` (font size, bold, italic, handwriting) as a paid add-on, and an image-quality score per page with eight defect types. https://docs.cloud.google.com/document-ai/docs/enterprise-document-ocr [O]
- Reading order: v2.1 claims "more accurate reading order"; column logic is not described. Same URL [O]
- Enterprise OCR has no footnote, header or footer labels. Not stated on the page; it is a text-and-geometry engine.
- Layout Parser returns a `DocumentLayout` tree of blocks with `blockId`, `pageSpan`, `boundingBox` and one of `textBlock`, `tableBlock`, `listBlock`, `imageBlock`. `textBlock.type` options are `paragraph`, `subtitle`, `heading-1` to `heading-5`, `header`, `footer`. **No footnote type and no confidence field.** https://docs.cloud.google.com/document-ai/docs/reference/rest/v1/Document [O]
- Cloud Vision returns `fullTextAnnotation` as Pages → Blocks → Paragraphs → Words → Symbols with bounding boxes at block, paragraph, word and symbol level. https://docs.cloud.google.com/vision/docs/fulltext-annotations [O]. Per-word confidence in Vision: not confirmed on the pages I opened.

### (d) Languages

- Enterprise OCR and Layout Parser language table (about 70 languages) **does not include Latin**, despite a "more than 200 languages" description. https://docs.cloud.google.com/document-ai/docs/processors-list [O]
- Cloud Vision lists Latin (`la`) as **Experimental**; Old English (`ang`) and Middle English (`enm`) are "Mapped" to the Latin-script model; Ancient Greek (`grc`) Experimental. https://docs.cloud.google.com/vision/docs/languages [O]
- Latin-alphabet languages need no hint; a wrong hint can hurt. https://docs.cloud.google.com/vision/docs/ocr [O]
- Long s and ligatures: not found in any Google source.

### (e) Independent evidence

- Hegghammer (2022), Tesseract vs Textract vs Document AI on English and Arabic with synthetic noise: "Document AI delivered the best results, and the server-based processors performed substantially better than Tesseract, especially on noisy documents." Not a historical-book corpus. https://www.researchgate.net/publication/356446235_OCR_with_Tesseract_Amazon_Textract_and_Google_Document_AI_a_benchmarking_experiment [S]
- A 2026 paper on modern Arabic/English/French documents reports mean CER 0.145 for Azure and 0.152 for Document AI, no significant difference. https://arxiv.org/pdf/2610.25235 [S]
- A 2010 mailing-list observation that Google's book OCR "fairly reliably" read 18th-century long s as f. Old, and about Google Books, not the current API. https://listserv.linguistlist.org/pipermail/ads-l/2010-August/101819.html [S]
- **Not found:** any 2025–2026 independent test of Document AI or Cloud Vision on historical print.

### (f) Limits and terms

- Document AI: 40 MB online, 1 GB batch; Enterprise OCR and Layout Parser 15 pages per online request (30 in imageless mode), 500 pages per batch document; 5,000 files per batch. https://docs.cloud.google.com/document-ai/limits [O]. The Layout Parser page gives 20 MB online, which conflicts with the 40 MB on the limits page. https://docs.cloud.google.com/document-ai/docs/layout-parse-chunk [O]
- Cloud Vision PDF/TIFF: up to 2,000 pages per file, and files must be in a Cloud Storage bucket. https://docs.cloud.google.com/vision/docs/pdf [O]
- "At Google Cloud, we never use customer data to train our Document AI models." Online requests are processed in memory; batch inputs deleted after processing with a one-day failsafe. https://docs.cloud.google.com/document-ai/docs/data-usage [O]
- Bring-your-own-key friction: Document AI needs a Google Cloud project, billing, a service account and a created processor; batch and Vision PDF input need a Cloud Storage bucket. That is a heavy setup for a casual user.

---

## 3. Azure AI Document Intelligence (Read and Layout)

### (a) Version and dates

- Current API is still **v4.0, `2024-11-30` (GA)**; Microsoft says to use it "for all new development". The what's-new page was updated 11 December 2026. https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/whats-new [O, raw]
- November 2026: "Azure Document Intelligence and Content Understanding are now unified as a single platform". Same URL [O, raw]. No new Read or Layout model since November 2024.
- Model ids: `prebuilt-read`, `prebuilt-layout`.

### (b) Price

- The HTML pricing page rendered every price as "$-". https://azure.microsoft.com/en-us/pricing/details/document-intelligence/ [O]
- From Microsoft's public retail price API, region eastus, queried today: **Read $1.50 per 1,000 pages** (first 1M), $0.60 after; **Prebuilt/Layout $10 per 1,000 pages**; add-ons (high resolution, formulas, font) $6 per 1,000; query fields $10 per 1,000. Batch Read $1.50 and Batch Layout $10, so **no batch discount**. https://prices.azure.com/api/retail/prices?$filter=productName%20eq%20'Azure%20Document%20Intelligence'%20and%20armRegionName%20eq%20'eastus' [O, raw]
- Commitment tiers exist (for example Read 500K pages for $375 per month). Same source [O, raw]
- Free tier F0: 4 MB files, **only the first two pages of each document are processed**, 1 request per second. Monthly page allowance not shown on the pages I could read. https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/service-limits [O, raw]

### (c) Output

- JSON, or Markdown from Layout with `outputContentFormat=markdown`; in v4.0 tables come as HTML inside the Markdown. https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/prebuilt/layout [O, raw]
- **Words carry `content`, `polygon` and `confidence`**; lines carry `content` and `polygon`; paragraphs carry `content`, bounding regions and `spans` into the full text. Same URL [O, raw]
- **Layout assigns paragraph roles including `footnote`** ("Text near the bottom of the page"), `pageHeader`, `pageFooter`, plus title, section heading and page number. Same URL [O, raw]. This is the only service in this slice with a documented footnote label.
- Layout also returns tables (cells with polygons), figures (with bounding regions, downloadable as images), selection marks with confidence, and a section hierarchy. Same URL [O, raw]
- Reading order: "Natural reading order" is listed as a feature; Feb 2024 notes say "reading order and logical roles detection is also improved". Same URL and https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/whats-new [O, raw]
- Read returns pages, words, lines, paragraphs, languages and handwriting style, and can emit a searchable PDF at no extra cost. https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/prebuilt/read [O, raw]

### (d) Languages

- **Latin (`la`) is in the printed-text language list for both Read and Layout** (a long list; I did not count it). https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/language-support/ocr [O, raw]
- Mixed text: "extract all multi-lingual text in your documents, including text lines with mixed languages, and don't require specifying a language code." Same URL [O, raw]
- No Old English, Middle English, Fraktur or long-s statement on that page. Same URL [O, raw]

### (e) Independent evidence

- CHURRO printed subset: "Among OCR systems, Azure OCR achieves the best average performance (71.9%)". English 86.1, Latin 82.6. It beat Mistral OCR in English and Latin and beat every GPT and Claude model of the time on average; it trailed Gemini 2.5 Pro (80.9). https://arxiv.org/pdf/2509.19768 [O, raw PDF]
- METATR (May 2026): Azure Layout average rank 5, behind Gemini 3 Pro and Claude Opus 4.5, ahead of Mistral OCR and GPT-5.1. https://arxiv.org/html/2605.26712 [O]
- Not found: any test on long-s type. As a conventional OCR engine it cannot reword, but it can substitute characters (long s as f) and nothing I found measures that.

### (f) Limits and terms

- Paid tier: 500 MB per file, 2,000 pages, images 50×50 to 10,000×10,000 px, minimum text height about 12 px at 1024×768 (8-point at 150 dpi). https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/prebuilt/layout [O, raw]
- 15 analyze requests per second by default. https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/service-limits [O, raw]
- "The service stores submitted input data and analyze results for 24 hours after an analysis operation completes. The submitted input data and analyze results are not used for any other purpose." https://learn.microsoft.com/en-us/azure/ai-foundry/responsible-ai/document-intelligence/data-privacy-security [O, raw]
- Bring-your-own-key: needs an Azure subscription and a created resource (endpoint plus key). Simpler than Google, heavier than a single API key.

---

## 4. AWS Textract

### (a) Version and dates

- Unversioned service, now split into "Textract Core" (OCR, layout, tables, forms) and "Textract Insights" (generative extraction). Date of the split not found. https://aws.amazon.com/textract/faqs/ [O, raw]
- AWS's price file for Textract was last published 18 November 2026. https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/textract/USD/current/textract.json [O, raw]

### (b) Price (US West Oregon)

- Detect Document Text: **$0.0015 per page ($1.50 per 1,000)** for the first 1M pages a month, $0.0006 after. https://aws.amazon.com/textract/pricing/ [O]
- Analyze Document, Layout: **$0.004 per page ($4 per 1,000)** first 1M, $0.003 after. Not visible in the rendered pricing page; taken from the JSON that feeds it. https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/textract/USD/current/textract.json [O, raw]
- "Layout is available for free when used with the Tables feature"; Tables is $0.015 per page. https://aws.amazon.com/textract/pricing/ [O]
- No batch discount. Free tier: 3 months for new customers, 1,000 pages a month of Detect Document Text and 100 pages of Layout. Same URL [O]

### (c) Output

- JSON list of `Block` objects (`PAGE`, `LINE`, `WORD`, and so on) linked by `Relationships`. Every block has `Confidence` (0–100) and `Geometry` with `BoundingBox` and `Polygon`. https://docs.aws.amazon.com/textract/latest/dg/how-it-works-document-layout.html [O, raw]
- "Every word and line comes with a bounding box and a confidence score". https://aws.amazon.com/textract/faqs/ [O, raw]
- Layout types: `LAYOUT_TITLE`, `LAYOUT_HEADER`, `LAYOUT_FOOTER`, `LAYOUT_SECTION_HEADER`, `LAYOUT_PAGE_NUMBER`, `LAYOUT_LIST`, `LAYOUT_FIGURE`, `LAYOUT_TABLE`, `LAYOUT_KEY_VALUE`, `LAYOUT_TEXT`. **No footnote type.** https://docs.aws.amazon.com/textract/latest/dg/layoutresponse.html [O, raw]
- Columns: "For multi-column pages, elements are returned from the top of the leftmost column, moving left to right until the bottom of the column is reached." Same URL [O, raw]
- No Markdown or HTML output from Core; you assemble text from blocks.

### (d) Languages

- Printed text detection and Layout now cover "more than 40 languages" (Category 3). **Latin is not in the list.** https://docs.aws.amazon.com/textract/latest/dg/supported-languages.html [O, raw]
- The documented character set is a-z, A-Z, 0-9, a fixed list of accented letters, punctuation, and "ø Ø œ Œ". **It lists œ but not æ, and not ſ.** https://docs.aws.amazon.com/textract/latest/dg/limits-document.html [O, raw]. That list sits oddly beside the 40-language claim (it has no Cyrillic or Arabic either), so it may be stale; either way nothing promises æ or long s.

### (e) Independent evidence

- Hegghammer (2022) only: cloud engines well ahead of Tesseract, Document AI ahead of Textract. https://www.researchgate.net/publication/356446235_OCR_with_Tesseract_Amazon_Textract_and_Google_Document_AI_a_benchmarking_experiment [S]
- Not found: any test on historical print.

### (f) Limits and terms

- Synchronous: 10 MB, single page. Asynchronous: PDF or TIFF up to 500 MB and 3,000 pages, input from S3. Images up to 10,000 px a side. Minimum text height 15 px. https://docs.aws.amazon.com/textract/latest/dg/limits-document.html [O, raw]
- **Training default is on.** "You may opt out of having your document and image inputs used to improve or develop the quality of Amazon Textract and other Amazon machine-learning/artificial-intelligence technologies using an AWS Organizations opt-out policy." https://aws.amazon.com/textract/faqs/ [O, raw]
- Bring-your-own-key: AWS account, IAM credentials, and an S3 bucket for anything over one page. Heavy.

---

## 5. Google Gemini used directly as OCR

### (a) Current models

- Line-up on the pricing page today: **Gemini Carbon** (`gemini-4-carbon`, flagship), Gemini Neon (`gemini-4-neon`), Gemini Helium (`gemini-helium`), Gemini 4 Hydrogen (`gemini-4-hydrogen`), **Gemini 3.8 Flash** (`gemini-3.8-flash`), Gemini 3.6 Flash, **Gemini 3.5 Flash-Lite** (`gemini-3.5-flash-lite`), older 3.1 and 2.5 Flash-Lite. https://aistudio.google.com/docs/pricing [O]
- `gemini-2.5-pro` and `gemini-2.5-flash` are deprecated and rerouted; `gemini-4-argon` rerouted to Carbon on 15 December 2026. Release dates are not shown. https://aistudio.google.com/docs/models [O]

### (b) Price

List prices per 1M tokens, standard / batch (batch is 50% off). https://aistudio.google.com/docs/pricing [O]

| Model | Input | Output (includes thinking tokens) | Batch in / out |
|---|---|---|---|
| Gemini Carbon | $4.00 | $20.00 | $2.00 / $10.00 |
| Gemini 4 Hydrogen | $1.50 | $7.50 | $0.75 / $3.75 |
| Gemini 3.8 Flash | "$0.75 through December 31, 2026. $1.50 starting January 1, 2027." | "$3.75 through December 31, 2026. $7.50 starting January 1, 2027." | half of each |
| Gemini 3.5 Flash-Lite | $0.30 | $2.50 | $0.15 / $1.25 |

- Image tokens for Gemini 3 and 4 models are fixed by `media_resolution`, not by pixel size: `low` 280, `medium` 560, `high` 1,120, `ultra_high` 2,240; the default for an image is 1,120. https://aistudio.google.com/docs/media-resolution [O]
- PDF pages default to 560 tokens and are rendered at "2-megapixel images (288 DPI)". https://aistudio.google.com/docs/document-processing [O]

**My estimate** for a 1,500×2,300 px page as an image at the default 1,120 tokens, about 150 prompt tokens, 600 output tokens, no thinking:

| Model | Per 1,000 pages | Batch | At `ultra_high` (2,240 tokens) |
|---|---|---|---|
| Gemini Carbon | $17.08 | $8.54 | $21.56 |
| Gemini 4 Hydrogen | $6.41 | $3.20 | $8.09 |
| Gemini 3.8 Flash, 2026 price | $3.20 | $1.60 | $4.04 |
| Gemini 3.8 Flash, from 1 Jan 2027 | $6.41 | $3.20 | $8.09 |
| Gemini 3.5 Flash-Lite | $1.88 | $0.94 | $2.22 |

**Measured costs are higher because thinking tokens bill as output.** InkBench 2.0 (20 December 2026) reports per 1,000 pages: Gemini 4 Hydrogen (low effort) $10.50, **Gemini 3.8 Flash $22.09**, Gemini 3.5 Flash-Lite $1.49. https://github.com/nealcaren/InkBench [O]. OpenRouter measured Gemini 3.8 Flash at $7.50 per 1,000 pages and notes it "ran out mid-fax because reasoning consumed the budget" at a 4,000-token cap. https://openrouter.ai/blog/insights/best-ocr-model/ [O]

- Free tier exists for Flash, Flash-Lite, Hydrogen and Helium, but free-tier content "may be used to improve Google's products". https://aistudio.google.com/docs/pricing [O]

### (c) Output

- Whatever the prompt asks for: text, Markdown, HTML or JSON. No native word or line boxes and no OCR confidence scores.
- The model can emit boxes on request as `box_2d` `[ymin, xmin, ymax, xmax]` normalised to 0–1000; these are generated, not measured. https://aistudio.google.com/docs/image-understanding [O]
- Reading order, footnotes, headers: only as instructed, and only as reliably as the model follows instructions.

### (d) Languages and historical type

- No language list applies. Evidence below covers English 1612–1807, German Fraktur, Old Russian and Latin.

### (e) Independent evidence

- **Clifford, Polay, Jack, Humphries, Leddy, "Reading the Archive by Machine", 10 July 2026.** Early-modern English print 1612–1807 (100 pages, long s and archaic spelling present): Gemini 3.5 Flash **2.15% CER, 4.53% WER, 0.40% hallucinated words**, best of six, on 96 pages; Tesseract 20.90% CER. 19th-century newspaper crops: 0.57% CER. Multi-column full pages: F1 82.0, third, and "Gemini over-reads, emitting text not on the page". https://working-papers-in-critical-search.github.io/paper-004-ocr-benchmark/ [O]
- **InkBench 2.0, 20 December 2026**, 200 printed pages from Library of Congress collections (late 1700s to early 1900s), accuracy = 1 − CER after heavy normalisation: Gemini 4 Hydrogen 0.952, Gemini 3.8 Flash 0.941, Gemini 3.5 Flash-Lite 0.927, Tesseract 5.5.5 0.753. Failures 0.0% for all three on the printed track, so RECITATION did not fire on this corpus (one failed page in 400 for Hydrogen overall). The metric folds case, accents and punctuation, so it under-reports small character-level changes. https://github.com/nealcaren/InkBench [O]
- **Greif et al., April 2025**, German city directories 1754–1870, mostly Fraktur: Gemini 2.0 Flash 1.27% normalised CER vs Transkribus Print M1 3.67%, Text Titan I 4.16%, GPT-4o 6.31%, Tesseract 30.22%. https://arxiv.org/html/2504.00414 [O]
- **CHURRO, September 2025**: Gemini 2.5 Pro best zero-shot model on printed historical text, English 93.3, Latin 87.5. https://arxiv.org/pdf/2509.19768 [O, raw PDF]
- **Levchenko, October 2025**, 18th-century Russian print: Gemini and Qwen beat traditional OCR, but models show "over-historicization" (archaic characters from the wrong period) and "Post-OCR correction degrades rather than improves performance." https://arxiv.org/abs/2510.06743 [O]
- **RECITATION, paper evidence.** Clifford et al.: Gemini refused three early-modern documents (1643, 1646, 1677) with a `RECITATION` block and truncated one page with `MAX_TOKENS`; it "does not attempt about 4% of the corpus". https://working-papers-in-critical-search.github.io/paper-004-ocr-benchmark/ [O]
- **RECITATION, forum evidence, all unanswered by Google.**
  - 14 December 2026: Leopardi edition, "6 of 18 pages" blocked on gemini-3.8-flash and gemini-3.5-flash, failing "every one of 3 retries per page"; "no setting to turn this check off". https://discuss.ai.google.dev/t/recitation-blocks-ocr-of-a-public-domain-text/213664 [O]
  - 12 October 2026: 1897 British Columbia statute page; HTTP 200 with `finishReason` RECITATION and empty content on gemini-3.8-flash; the Interactions endpoint returned HTTP 400 "Request blocked due to copyright/recitation content." Supplying licence context did not fix it reliably. Thread auto-closed 11 December 2026. https://discuss.ai.google.dev/t/recitation-blocks-supplied-1897-statute-scan-on-both-gemini-api-endpoints/188358 [O]
  - 28 April 2026: batch OCR of centuries-old public-domain books on gemini-3-flash-preview; false-positive rate rose "from about 1 in 2,000 to about 1 in 50"; retrying failed pages still failed about 90% of the time; stating the book is public domain had no effect. https://discuss.ai.google.dev/t/new-recitation-false-positives-in-public-domain-works/142749 [O]
- API reference: RECITATION = "The response candidate content was flagged for recitation reasons." Safety settings cover harm categories only; no documented switch for recitation. https://aistudio.google.com/api-reference/generate-content [O]
- The blocks hit exactly this project's material: well-known public-domain texts that exist online. A pipeline using Gemini needs a fallback engine for blocked pages.

### (f) Limits and terms

- Up to 3,600 images per request; 20 MB inline request limit; PDFs up to 1,000 pages and 50 MB; Files API uploads kept 48 hours. https://aistudio.google.com/docs/image-understanding [O] and https://aistudio.google.com/docs/document-processing [O]
- Paid tier: "Google doesn't use your prompts ... or responses to improve our products"; logged "for a limited period of time" for abuse detection (number of days not stated). Unpaid tier: content is used to improve products and "human reviewers may read, annotate, and process your API input and output." Terms effective 23 March 2026. https://aistudio.google.com/docs/terms [O]
- For a tool distributed to users: "You may use only Paid Services when making API Clients available to users in the European Economic Area, Switzerland, or the United Kingdom"; users must be 18 or over. Same URL [O]

---

## 6. OpenAI models used directly as OCR

### (a) Current models

- Pricing page lists `gpt-6.3-astra` (flagship), `gpt-6.2-astra`, `gpt-6-astra`, `gpt-6.2-sol`, `gpt-6.1-sol`, `gpt-6-sol`, `gpt-6.1-terra`, **`gpt-6-luna`** (cheapest), plus GPT-5.x and GPT-4.x legacy models. Latest dated item on the page is 30 July 2026. Release dates not shown. https://developers.openai.com/api/docs/pricing [O]

### (b) Price

Per 1M tokens, standard; Batch API is half. Same URL [O]

| Model | Input | Output | Batch in / out |
|---|---|---|---|
| gpt-6.3-astra | $8.00 | $40.00 | $4.00 / $20.00 |
| gpt-6.2-sol | $2.00 | $10.00 | $1.00 / $5.00 |
| gpt-6.1-terra | $1.00 | $5.00 | $0.50 / $2.50 |
| gpt-6-luna | $0.10 | $0.50 | $0.05 / $0.25 |

- Image tokens for current models: 32×32 px patches, `patch_count = ceil(width/32) × ceil(height/32)`, times a model multiplier. `high` detail caps at 2,500 patches; `original`/`auto` on the newest models keeps full size; images over 30,000 patches are rejected. Multiplier 1.2 is documented for `gpt-6-astra` and the GPT-5.x family. **The page does not list multipliers for `gpt-6.3-astra`, `gpt-6.2-sol`, `gpt-6.1-terra` or `gpt-6-luna`.** https://developers.openai.com/api/docs/guides/images-vision [O]

**My estimate** for a 1,500×2,300 px page (3,384 patches): about 3,000 image tokens at `high`, about 4,061 at `original`, assuming the 1.2 multiplier applies to all GPT-6 models; plus 150 prompt tokens and 600 output tokens, no reasoning tokens:

| Model | Per 1,000 pages at `high` | Batch | At `original` |
|---|---|---|---|
| gpt-6.3-astra | $49.20 | $24.60 | $57.69 |
| gpt-6.2-sol | $12.30 | $6.15 | $14.42 |
| gpt-6.1-terra | $6.15 | $3.08 | $7.21 |
| gpt-6-luna | $0.61 | $0.31 | $0.72 |

Measured: InkBench reports GPT-6 Luna at $1.73 per 1,000 pages; OpenRouter reports GPT-6 Luna $0.54 and GPT-6.1 Sol $6.03. https://github.com/nealcaren/InkBench [O], https://openrouter.ai/blog/insights/best-ocr-model/ [O]

### (c) Output

- Prompt-defined text, Markdown, HTML or JSON. No word boxes, no OCR confidence. Token log-probabilities as a confidence proxy: not found on the pages I opened.

### (d) Languages and historical type

- No list. See evidence.

### (e) Independent evidence

- InkBench 2.0 printed track: GPT-6 Luna 0.919, eleventh of twenty, below Gemini 3.5 Flash-Lite (0.927) and Claude Haiku 5.5 (0.923); on handwriting it drops to 0.797. No larger OpenAI model is on the board. https://github.com/nealcaren/InkBench [O]
- OpenRouter, 10 November 2026: "GPT-6 Luna and GPT-6.1 Sol produced card digits, a wifi password, and a server name that aren't on the page"; Luna changed a name and a year in all three runs. https://openrouter.ai/blog/insights/best-ocr-model/ [O]
- METATR, May 2026: GPT-5.1 average rank 9, below Azure Layout and Mistral OCR; hallucinated on 1 of 5 checked documents. https://arxiv.org/html/2605.26712 [O]
- CHURRO, September 2025, printed English / Latin: GPT-4.1 81.8 / 76.9, GPT-5 81.1 / 78.2, below Azure OCR (86.1 / 82.6). https://arxiv.org/pdf/2509.19768 [O, raw PDF]
- Greif et al., 2025: GPT-4o 6.31% CER against Gemini 2.0 Flash 1.27% on Fraktur directories. https://arxiv.org/html/2504.00414 [O]
- Refusals on book text: no documented OpenAI equivalent of RECITATION found. https://community.openai.com/t/does-openai-prohibit-ocr/1232508 [S]
- Pattern across four independent sources: OpenAI models have been the weakest of the three frontier families at historical transcription.

### (f) Limits and terms

- Up to 1,500 images and 512 MB per request; PNG, JPEG, WEBP, GIF. https://developers.openai.com/api/docs/guides/images-vision [O]
- "data sent to the OpenAI API is not used to train or improve OpenAI models" unless you opt in; abuse-monitoring logs up to 30 days; Batch and Files are not eligible for zero data retention. https://developers.openai.com/api/docs/guides/your-data [O]

---

## 7. Datalab, Reducto, LlamaParse, Mathpix (brief)

- **Datalab (hosted Marker / Chandra / Surya).** Convert Lite $0.50, Fast $1.33, **Balanced $4**, Accurate $10 per 1,000 pages. "Word bounding boxes with confidence scores are a +$2 per 1,000 pages add-on." 25% off if you let them train on your data. $5–$10 signup credit. https://www.datalab.to/pricing [O]. Returns Markdown, HTML, JSON or chunks with typed blocks and boxes; headers and footers dropped from Markdown/HTML by default, kept in JSON as `PageHeader` / `PageFooter`; 200 MB and 7,000 pages per request; results deleted after about a day. Which model powers each mode is not stated. https://docs.datalab.to/docs/recipes/conversion/conversion-api-overview [O]
  - Evidence for the underlying Chandra 2 model, run locally: 2.58% CER on English print 1612–1807 (2.33% with a diplomatic-transcription prompt), 0.76% hallucinated words; "Chandra largely preserves spellings" but once modernised "Suggar" to "Sugar". https://working-papers-in-critical-search.github.io/paper-004-ocr-benchmark/ [O]. InkBench printed track: Chandra OCR 2 (local) 0.914, 1.5% failures. https://github.com/nealcaren/InkBench [O]
- **Reducto.** r-1 Parse **$10 per 1,000 pages**, r-1 mini Parse $1 per 1,000; $150 free usage. Lists "Bounding Box Support"; output format and confidence not stated on the pricing page. https://reducto.ai/pricing [O]
- **LlamaParse.** $1.25 per 1,000 credits pay-as-you-go; Fast 1 credit per page, Cost-effective 3, Agentic 10, Agentic Plus 25, so **$1.25 to $31.25 per 1,000 pages**; 10,000 free credits a month. Returns Markdown, text, per-page JSON, HTML tables, with layout boxes; confidence listed under Extract, not Parse. https://www.llamaindex.ai/pricing [O]. In the independent olmOCR-Bench rerun LlamaParse scored 32.7 overall and 48.9 on old scans. https://github.com/ukanwat/ocr4-structure-benchmark [O]
- **Mathpix.** PDF **$0.005 per page ($5 per 1,000)**, image $0.002 each; $19.99 one-time setup fee. Returns Mathpix Markdown, LaTeX, DOCX, HTML or "line-level JSON". Built for maths and science; no historical evidence found. https://mathpix.com/pricing/api [O]

---

## 8. ABBYY

### (a) Products

- FineReader PDF 16 for Windows is current; a Mac edition exists without a stated version. https://pdf.abbyy.com/pricing/ [O]
- Cloud: ABBYY's cloud OCR page now presents the **Vantage OCR Skill** and offers only "Schedule a demo". https://www.abbyy.com/cloud-ocr-sdk/licensing-and-pricing/ [O]
- ABBYY Document AI API: in technical preview, "free during the technical preview", capped at 1,000 pages. https://docs.abbyy.com/technical-preview [S; the page returned 404 when opened]
- The old Cloud OCR SDK site did not resolve (DNS failure) today. https://www.ocrsdk.com/plans-and-pricing/ [O, failed]

### (b) Price

- FineReader PDF, UK prices: Standard £84 a year; **Corporate £139 a year** (includes Hot Folder automation "up to 5,000 pages per month"); Mac £59 a year. Subscription only; 7-day trial. https://pdf.abbyy.com/pricing/ [O]
- Vantage, FineReader Engine: quote only. Third-party estimates of $0.04–$0.08 per page at 100k–500k pages a year. https://erpresearch.com/erp-add-ons/ocr/abbyy-vantage/pricing [S]
- Cloud OCR SDK "$99 per month for 5,000 pages": third-party, unverified. https://www.mindee.com/blog/ocr-api-pricing-free-vs-paid [S]

### (c) Output

- FineReader Engine and the desktop product are known for word and character coordinates and character confidence in XML and ALTO export, but I did not open a 2026 primary page that states the field names. Not verified.

### (d) Languages and historical type

- ABBYY says it supports "Black Letter, Schwabacher, and most other Gothic fonts in English, German, French, Italian, Spanish, and Latvian Gothic" for books of the 18th to 20th centuries; available in FineReader PDF for Windows, FineReader Server and the Engine SDK. No accuracy claim. https://pdf.abbyy.com/old-fonts-recognition/ [O]
- FineReader 16 recognition languages include Old English, Old French, Old German, Old Italian, Old Spanish; ABBYY advises against combining, say, English with Old English. https://help.abbyy.com/en-us/finereader/16/user_guide/gothicrecognition [S]
- Specifications page: 198 recognition languages. Whether Latin is in the current list: not verified today. https://pdf.abbyy.com/specifications/ [S]
- Long s: last explicit claim is a 2005 press release. https://www.abbyy.com/news/abbyy-ships-first-omnifont-ocr-software-package-for-fraktur-and-old-european-language-recognition [S]

### (e) Reputation on old print

- OCR4all paper (2019): on a 19th-century Fraktur case ABBYY reached 2.80% CER against 0.61% for a trained Calamari model, and ABBYY "usually produces highly erroneous and therefore unusable output on considerably older printings". https://arxiv.org/pdf/1909.04032 [S]
- Not found: any 2025–2026 independent comparison of ABBYY with LLM-based readers on historical print. ABBYY has dropped out of the recent literature.

### (f) Terms

- Desktop product runs locally, so no data leaves the machine. No bring-your-own-key story: it is a per-seat licence with no self-serve API.

---

## 9. Transkribus

### (a) Models

- **Transkribus Print M1** (model ID 39995, PyLaia, published 19 February 2022): 14 languages including English and Latin; "antiqua and blackletter prints"; trained on 10,281 pages; 2.2% CER on its own validation set. Long s not mentioned. https://www.transkribus.org/models/transkribus-print-multi-language-dutch-german-english-finnish-french-swedish-etc [O]
- **Text Titan I ter** (super model, June 2025): general model for Latin-script historical documents, printed and handwritten, trained on 31 million words. https://www.transkribus.org/blog/new-text-titan-i-ter-and-how-it-compares-to-chatgpt-gemini-and-other-llms [O], 20 June 2025
- Newer models in 2026: not found.

### (b) Price

- Free: 50 credits a month. Scholar: €99 a year for 900 credits. Team: €449 a year for 1,500 credits (the FAQ on the same page says €399). Organisation: custom, 75,000+ credits. On-demand: 250 credits for €59.50. Prices include Austrian VAT. https://www.transkribus.org/plans [O]
- Credits per page: "Printed text + lines: 0.5 Credits"; "Handwritten text + lines: 1 Credit". https://help.transkribus.org/credit-system [O]
- "API jobs use plan credits at half the rate of the same job in the app." API included from Scholar upward. https://transkribus.org/metagrapho [O]
- **My arithmetic:** a printed page through the API is 0.25 credit. On Scholar that is about €27.50 per 1,000 pages, but the plan holds only 3,600 such pages a year. On top-up credits it is about €59.50 per 1,000 pages. The free plan has no API access, so it cannot serve this tool.

### (c) Output

- JSON, PAGE XML, ALTO XML or a ZIP; layout as regions, baselines, lines and reading order. Word coordinates and confidence are not mentioned on the API page. https://transkribus.org/metagrapho [O]

### (d) Languages

- Print M1 lists Latin and English; Text Titan targets Latin-script historical material generally. Sources as above [O]

### (e) Independent evidence

- Greif et al. (2025), German directories 1754–1870: Print M1 3.67% and Text Titan I 4.16% normalised CER against Gemini 2.0 Flash 1.27%. Cost per page: Print M1 about $0.054, Text Titan I about $0.109. https://arxiv.org/html/2504.00414 [O]
- 18th-century Russian print: an untuned Transkribus PyLaia model scored 26.93 against 3.36 for Gemini 2.5 Pro. https://arxiv.org/pdf/2510.06743 [S]
- Clifford et al. used Transkribus output as gold for the 1612–1807 corpus and flag errors in it ("lnclining", "Aucther", "Manor Woman" for "Man or Woman"). https://working-papers-in-critical-search.github.io/paper-004-ocr-benchmark/ [O]
- Vendor's own comparison: Text Titan I ter 3.9% CER on print against 10.2% for Gemini 2.5 Pro, on Transkribus's test set, with LLM refusals scored as 100% CER. https://www.transkribus.org/blog/new-text-titan-i-ter-and-how-it-compares-to-chatgpt-gemini-and-other-llms [O, vendor]
- Net: the independent results put general Transkribus print models behind Gemini on print. Its strength remains trainable models for one hand or one typeface.

### (f) Limits and terms

- API images: JPEG, PNG or TIFF, up to 20 MB, one image per job. "Processed on our own servers in Austria." Images and results deleted 48 hours after the job. https://transkribus.org/metagrapho [O]
- A new API or developer platform was announced for mid-2026; status unclear. https://www.transkribus.org/handwriting-recognition-api [S]
- Whether user uploads train shared models: not found.

---

## Comparison table

Prices are list prices per 1,000 pages. "Est." marks my arithmetic.

| Service | $ per 1,000 pages (standard / batch) | Word boxes | Confidence | Evidence on historical print |
|---|---|---|---|---|
| Mistral OCR 4.1 | $4 / $2 | No (block boxes only) | Yes: page, block, word | No test of 4.1 on old books. Older versions weak: English 79.3, Latin 79.8 (CHURRO 2025); 73.4% CER on 1870s German newspapers (METATR 2026). Old-scans pass rate 57.4 for OCR 4. Invents text on blank pages (vendor docs). |
| Google Enterprise Document OCR | $1.50 / none | Yes (token and symbol) | Yes, per token and symbol | None recent. Latin not in language list. |
| Google Layout Parser (Gemini 3.5 Flash) | $10 / none | No | No | None |
| Google Cloud Vision DOCUMENT_TEXT_DETECTION | $1.50 / none | Yes | Not confirmed | None recent. Latin "experimental". |
| Azure Read | $1.50 / same | Yes (`polygon`) | Yes, per word | Best OCR engine in CHURRO: English 86.1, Latin 82.6. Latin supported. |
| Azure Layout | $10 / same | Yes | Yes, per word | Rank 5 in METATR. Only service with a `footnote` role. |
| AWS Textract Detect Text | $1.50 / none | Yes | Yes, word and line | None. Latin not listed; æ and ſ not in documented character set. |
| AWS Textract Layout | $4 / none | Yes | Yes | None |
| Gemini Carbon | est. $17 / $8.50 | No | No | Not tested by name. |
| Gemini 4 Hydrogen | est. $6.40 / $3.20; measured $10.50 | No | No | 0.952 on printed pages (InkBench), top of board. |
| Gemini 3.8 Flash | est. $3.20 now, $6.40 from 1 Jan 2027; measured $7.50–$22 | No | No | 0.941 printed (InkBench). RECITATION blocks on public-domain text. The earlier Gemini 3.5 Flash scored 2.15% CER on English 1612–1807, with 3 RECITATION refusals in 100 pages. |
| Gemini 3.5 Flash-Lite | est. $1.90 / $0.95; measured $1.49 | No | No | 0.927 printed (InkBench). |
| OpenAI gpt-6.3-astra | est. $49 / $25 | No | No | Not tested. |
| OpenAI gpt-6.2-sol | est. $12 / $6 | No | No | Not tested; 6.1 Sol invented values on a faded receipt. |
| OpenAI gpt-6-luna | est. $0.60 / $0.30; measured $0.54–$1.73 | No | No | 0.919 printed (InkBench); invents content on degraded input. |
| Datalab Convert | $0.50–$10; Balanced $4 | Paid add-on (+$2) | Paid add-on | Chandra 2: 2.58% CER on English 1612–1807, mostly preserves spelling. |
| Reducto | $10 (r-1), $1 (mini) | Boxes, level not stated | Not stated | None |
| LlamaParse | $1.25–$31.25 | Layout boxes | Not in Parse | 48.9 on old scans; weak overall. |
| Mathpix | $5 | Line-level | Not stated | None |
| ABBYY FineReader PDF 16 | £139 a year, 5,000 pages a month automated | Not verified | Not verified | 2019: 2.80% CER on Fraktur, poor on older prints. Nothing recent. |
| Transkribus (Print M1 / Text Titan) | est. €27.50–€59.50 via API | Not stated (lines, baselines) | Not stated | 3.67% / 4.16% CER on German print vs Gemini 1.27% (2025). |

---

## What I could not verify

- Whether Mistral OCR 4.1 handles long s, æ/œ ligatures, Latin passages, footnotes or two-column books correctly. No test exists that I could find; it has to be run.
- Whether Latin is among Mistral's 170 languages. No list published.
- Mistral's default retention period for API inputs, and whether any free API tier for OCR still exists (sources conflict).
- Mistral's batch price for annotated pages ($2.50) — third-party only.
- Azure's free-tier monthly page allowance, and current prices on the HTML pricing page (it rendered blank; figures are from Microsoft's retail price API).
- Per-word confidence in Cloud Vision `fullTextAnnotation`, and the current Cloud Vision model version.
- Whether Document AI's free 1,000 pages is monthly.
- Image-token multipliers for `gpt-6.3-astra`, `gpt-6.2-sol`, `gpt-6.1-terra` and `gpt-6-luna`; my OpenAI estimates assume 1.2.
- Release dates for the current Gemini and OpenAI models; neither pricing page shows them.
- How often RECITATION fires on Gemini Carbon or Hydrogen; the reports concern Flash models.
- Whether Vertex AI exposes a way to relax recitation checks.
- ABBYY cloud pricing, FineReader Engine pricing, and ABBYY's current output field names for word boxes and confidence.
- Whether Transkribus's API returns word coordinates or confidence, whether it trains on user uploads, and the status of its announced new API.
- Hegghammer (2022) numbers for Document AI and Textract; seen as a snippet only (publisher page was behind a login redirect).
- InkBench's and METATR's model names are reproduced as printed on those pages; I did not cross-check each against vendor catalogues.
- Any independent 2025–2026 evaluation of Google Document AI, Cloud Vision, Textract or ABBYY on historical printed books. I found none.
