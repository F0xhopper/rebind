# 02 — Open-weight and locally runnable OCR engines and document-parsing models

Research slice for Rebind (scanned public-domain books → EPUB 3). All pages read on **2026-12-31**.

**Source markers used on every line**

- **[O]** = I opened the page or file and read it (model card, LICENSE, README, paper HTML, API JSON).
- **[S]** = seen only as a search-result snippet; not opened. Treat as unconfirmed.
- **[L]** = measured locally on this Mac (no network), e.g. asking the Vision framework what it supports.
- "not found" = I looked and could not find it. Nothing here is a guess unless it says "my reading".

How pages were read: raw files from `raw.githubusercontent.com`, Hugging Face model API (`/api/models/<id>?blobs=true`) and model cards, PyPI JSON, GitHub `releases.atom` feeds, arXiv HTML. No sign-ups, no paid calls, no model weights downloaded. Sizes are the sum of weight files reported by the Hugging Face API.

Target machine: MacBook Pro, Apple M4 Pro (12 cores), 24 GB unified memory, macOS 27, no NVIDIA GPU.

---

## 1. Headline findings

1. **The leaderboard contradiction is a timing difference, not an error.** TeleOCR was first on OmniDocBench v1.6 when it was added on 2026-09-11; PaddleOCR-VL-1.8 was first from 2026-12-07 to 2026-12-17; today DT-OCR-1.0 is first (97.74), PaddleOCR-VL-1.8 is fourth (97.43) and TeleOCR is ninth (96.91). The top nine are within 0.83 points. Details in §2.1.
2. **Neither public benchmark measures what Rebind cares about.** OmniDocBench is modern Chinese and English documents. olmOCR-Bench has one relevant slice, "Old scans", and it is the worst category for every system: the best open model scores 52.5 out of 100 there (§2.2).
3. **Silent rewording is measured, and it is bad for every OCR model.** On CHAOS-Bench (pages with small planted character edits), the best specialised OCR model, PaddleOCR-VL-1.8, reproduces the page faithfully on only 31.41% of edits; most others are between 5% and 27% (§3). These numbers are self-reported by Baidu, on a benchmark built by a Tencent team.
4. **Datalab's weights (Surya 2.5, Chandra 2, Indra — everything Marker 2.2.1 runs) are not permissively licensed.** The licence has a revenue/funding cap ($5M; $2M for Chandra 2), a no-compete clause, and a share-alike clause that names the model's **Output**. This matters for a hosted version and for publishing EPUBs (§5.1).
5. **No VLM OCR model gives word boxes or per-word confidence in its normal mode.** They give block boxes at best (Surya 2.5 adds one confidence per block). Word boxes and word or character confidences come only from the non-generative engines: Tesseract, Kraken, docTR, Indra, Apple Vision.
6. **Stock Tesseract `eng` and `lat` cannot output ſ, æ or œ** (their character sets lack them); `script/Latin` and `enm` can. **Apple Vision has no Latin language.**
7. **Three small Apache-2.0 models have an official Apple Silicon path:** PaddleOCR-VL (MLX-VLM, "verified … on the Apple M4"), Granite Docling V2 (official MLX weights), MinerU 4.5 (llama.cpp with Metal). Published Apple Silicon speed numbers are almost absent; the one solid figure is Surya 2.5 at 0.19 pages per second on an M4 Max.

---

## 2. The two leaderboards

### 2.1 OmniDocBench — official leaderboard

Source for the whole subsection: https://github.com/opendatalab/OmniDocBench (README, raw file read and parsed) **[O]**, read 2026-12-31.

- The table is captioned "OmniDocBench (v1.6_full)". **[O]**
- Overall = ((1 − TextEdit) × 100 + TableTEDS + FormulaCDM) / 3. **[O]**
- The changelog says 2026/04/10 "v1.5 → v1.6" (+296 pages, new matching) and 2026/04/30 "Updated from v1.6 to v1.7", yet the table is still labelled v1.6. I could not tell which dataset revision the current rows use. **[O]**

**Top ten as of 2026-12-31**

| # | Model | Size | Overall | TextEdit ↓ | FormulaCDM | TableTEDS | ReadOrderEdit ↓ | Added |
|---|---|---|---|---|---|---|---|---|
| 1 | DT-OCR-1.0 | 0.8B | 97.74 | 0.0256 | 98.8844 | 96.9075 | 0.1121 | 2026/12/30 |
| 2 | Lingee-OCR | 1.3B | 97.61 | 0.0244 | 98.2887 | 96.9815 | 0.1195 | 2026/12/17 (updated 12/30) |
| 3 | Uzhi-OCR Luma 3.1 | 0.85B | 97.52 | 0.0231 | 98.8063 | 96.0696 | 0.1074 | 2026/12/17 |
| 4 | PaddleOCR-VL-1.8 | 0.9B | 97.43 | 0.0259 | 98.2547 | 96.6264 | 0.1129 | 2026/12/07 |
| 5 | Ki-OCR | 1.3B | 97.27 | 0.0241 | 97.5894 | 96.6351 | 0.1203 | 2026/12/04 |
| 6 | Sangfor-OCR | 1.2B | 97.12 | 0.0288 | 98.5932 | 95.6527 | 0.1174 | 2026/11/26 |
| 7 | Youtu-Parsing-Omni | 5B | 97.11 | 0.026 | 96.84 | 97.13 | 0.11 | 2026/11/26 |
| 8 | OXR-1.0 | 1.3B | 97.03 | 0.0244 | 96.93 | 96.61 | 0.1216 | not noted |
| 9 | TeleOCR | 1.2B | 96.91 | 0.0267 | 96.5895 | 96.8183 | 0.1184 | 2026/09/11 |
| 10 | OvisOCR3 | 0.8B | 96.6861 | 0.025846 | 97.6571 | 94.9858 | 0.113291 | 2026/11/23 |

All rows: https://github.com/opendatalab/OmniDocBench **[O]**.

**Rows below the top ten that matter for Rebind** (same source **[O]**): OvisOCR2 96.47; MiniCPM-OCR 1.0 96.44; PaddleOCR-VL-1.6 96.34; MinerU2.5-Pro 95.75; GLM-OCR 95.22; PaddleOCR-VL-1.5 94.93; Unlimited-OCR 94.00; Qianfan-OCR 93.90; MinerU-2.5 93.04; Gemini 3 Pro 92.91; Gemini 3 Flash 92.62; MonkeyOCR V2 91.80; dots.ocr 90.77; DeepSeek-OCR 2 90.25; HunyuanOCR 89.95; Qwen3-VL-235B 89.78; GPT-5.2 86.59; MinerU-Pipeline 86.47; olmOCR 85.74; Mistral OCR 85.66; Nanonets-OCR-s 83.61; Marker (v1.8.2) 78.44. Chandra, Surya, LightOnOCR and Granite Docling are **not on this board**.

**The contradiction, settled**

- TeleOCR (96.91), OvisOCR2 (96.47) and Unlimited-OCR were added on 2026/09/11; the best earlier row was PaddleOCR-VL-1.6 at 96.34. So "TeleOCR is first" was true from 2026-09-11. https://github.com/opendatalab/OmniDocBench **[O]**
- PaddleOCR-VL-1.8 was added on 2026/12/07 at 97.43, above everything then listed (Ki-OCR 97.27, Sangfor-OCR 97.12). So "PaddleOCR-VL-1.8 tops OmniDocBench v1.6 at 97.43" was true from 2026-12-07 until Lingee-OCR and Uzhi-OCR were added on 2026/12/17. Same source **[O]**
- Baidu's own card and paper say **97.44**; the official board says **97.43**. https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8 **[O]**
- TeleOCR's own card says **96.87**; the official board says **96.91**. https://huggingface.co/StarDoc-AI/TeleOCR **[O]**

**Who reports the numbers.** Developers submit results through a GitHub issue. In the one case I opened, the maintainer re-ran the model: Uzhi submitted 97.5645 on 2026-12-09, the maintainer got 97.52126, and the issue was closed on 2026-12-21. https://github.com/opendatalab/OmniDocBench/issues/289 **[O]**. The README does not say which rows were reproduced by maintainers and which were taken as submitted. **[O]**

**Why this board is a weak guide for old books**

- The dataset is "1651 PDF pages, covering 10 document types, 5 layout types, and 5 language types … academic papers, financial reports, newspapers, textbooks, and handwritten notes". https://github.com/opendatalab/OmniDocBench **[O]** There is no historical-print category.
- It is saturated: several leaders are derivatives of each other. Lingee-OCR is a LoRA fine-tune of OXR-1.0 for display formulas (https://huggingface.co/sharonjunjun/Lingee-OCR **[O]**); Uzhi-OCR is built on OvisOCR3 (https://huggingface.co/Uzhi-AI/Uzhi-OCR-Luma-3.1 **[O]**); DT-OCR-1.0 and PaddleOCR-VL-1.8 both use the PP-DocLayoutV4 layout model (https://huggingface.co/inclusionAI/DT-OCR-1.0 **[O]**).
- A third of the score is formulas and a third is tables, which old prose books barely contain.

### 2.2 olmOCR-Bench — official table and the community leaderboard

**There is no maintained official leaderboard.** The only table published by the Allen Institute is in the olmOCR README, frozen at olmOCR v0.4.0 (2025-10-21). https://github.com/allenai/olmocr **[O]**

Official README table (footnote in the bench README: "Results are reproduced in-house, except those marked with *, which are reported by model authors." https://github.com/allenai/olmocr/blob/main/olmocr/bench/README.md **[O]**):

| Model | ArXiv | Old scans math | Tables | **Old scans** | Headers & footers | Multi column | Long tiny text | Base | Overall |
|---|---|---|---|---|---|---|---|---|---|
| Chandra OCR 0.1.0* | 82.2 | 80.3 | 88.0 | **50.4** | 90.8 | 81.2 | 92.3 | 99.9 | 83.1 ± 0.9 |
| Infinity-Parser 7B* | 84.4 | 83.8 | 85.0 | **47.9** | 88.7 | 84.2 | 86.4 | 99.8 | 82.5 |
| olmOCR v0.4.0 | 83.0 | 82.3 | 84.9 | **47.7** | 96.1 | 83.7 | 81.9 | 99.7 | 82.4 ± 1.1 |
| PaddleOCR-VL* | 85.7 | 71.0 | 84.1 | **37.8** | 97.0 | 79.9 | 85.7 | 98.5 | 80.0 ± 1.0 |
| Marker 1.10.1 | 83.8 | 66.8 | 72.9 | **33.5** | 86.6 | 80.0 | 85.7 | 99.3 | 76.1 ± 1.1 |
| DeepSeek-OCR | 77.2 | 73.6 | 80.2 | **33.3** | 96.1 | 66.4 | 79.4 | 99.8 | 75.7 ± 1.0 |
| MinerU 2.5.4* | 76.6 | 54.6 | 84.9 | **33.7** | 96.6 | 78.2 | 83.5 | 93.7 | 75.2 ± 1.1 |
| Mistral OCR API | 77.2 | 67.5 | 60.6 | **29.3** | 93.6 | 71.3 | 77.1 | 99.4 | 72.0 ± 1.1 |
| Nanonets-OCR2-3B | 75.4 | 46.1 | 86.8 | **40.9** | 32.1 | 81.9 | 93.0 | 99.6 | 69.5 ± 1.1 |

All rows: https://github.com/allenai/olmocr **[O]**.

**Community leaderboard on the dataset page** — https://huggingface.co/datasets/allenai/olmOCR-bench **[O]** (HTML opened, embedded leaderboard data parsed, "base model only" view). **Every one of the 25 rows is flagged `verified: false`** — these are numbers the model authors attached to their own model cards.

| # | Model | Overall | Note |
|---|---|---|---|
| 1 | SoMarkAI/OXR-1.0 | 87.84 | no source link |
| 2 | infly/Infinity-Parser2-Pro | 87.6 | 35.1B parameters |
| 3 | ProKope-AI/ProKope-4B-Eagle-Eye | 87.06 | card note: "across 7 document OCR splits" (not all 8) |
| 4 | lightonai/LightOnOCR-3-4B | 86.3 | |
| 5 | datalab-to/chandra-ocr-2 | 85.8 | |
| 6 | lightonai/LightOnOCR-3-0.8B | 85.5 | |
| 7 | AminiTech/Soma-1X-lite | 84.82 | |
| 8 | lightonai/LightOnOCR-3-1B | 84.5 | |
| 9 | dots-studio/dots.mocr | 83.9 | |
| 10 | datalab-to/surya-ocr-2.5 | 83.7 | |

Further down the same list **[O]**: jinaai/jina-ocr-v1 83.4; surya-ocr-2 83.3; LightOnOCR-2-1B 83.2; datalab-to/chandra 83.1; Infinity-Parser-7B 82.5; tiiuae/Falcon-OCR 80.3 (English subset only); baidu/Qianfan-OCR 79.8; dots.ocr 79.1; DeepSeek-OCR-2 76.3 (the source link is a tweet); DeepSeek-OCR 75.7; MinerU2.5-2509-1.2B 75.2; GLM-OCR 75.2 (excludes headers & footers; run through an API); kraken-ppocrv6-medium 36.77.

Numbers quoted elsewhere but not on that list: Datalab hosted API 86.7 (https://github.com/datalab-to/chandra **[O]**); olmOCR-2 82.4 (https://github.com/allenai/olmocr **[O]**); Nanonets OCR-3 87.4 (**[S]**; a second snippet from Nanonets' own research page says 93.1 — the two conflict and I opened neither).

**The "Old scans" column is the one to read.** It is 98 PDFs of Library of Congress historical letters and typewritten documents with 526 tests; "Old scans math" is 36 PDFs of Internet Archive public-domain maths textbooks with 458 tests. https://github.com/allenai/olmocr/blob/main/olmocr/bench/README.md **[O]** That is still not typeset 18th–19th-century book prose, but it is the nearest thing in either benchmark.

| Model | Old scans | Source |
|---|---|---|
| Infinity-Parser2-Pro (35.1B) | 58.2 | self-reported, via LightOn's table https://huggingface.co/blog/lightonai/lightonocr-3 **[O]** |
| Datalab hosted API | 54.6 | https://huggingface.co/datalab-to/chandra-ocr-2 **[O]** |
| LightOnOCR-3-4B | 52.5 | https://huggingface.co/blog/lightonai/lightonocr-3 **[O]** |
| Chandra OCR 2 | 51.1 | https://huggingface.co/datalab-to/chandra-ocr-2 **[O]** |
| LightOnOCR-3-0.8B / -1B | 48.7 / 48.3 | https://huggingface.co/blog/lightonai/lightonocr-3 **[O]** |
| dots.mocr | 48.2 | https://huggingface.co/dots-studio/dots.mocr **[O]** |
| olmOCR-2 | 47.7 | https://github.com/allenai/olmocr **[O]** |
| Surya OCR 2.5 (Marker `vllm` mode) | 44.3 | https://huggingface.co/datalab-to/surya-ocr-2.5 **[O]** |
| Marker `fast` and `balanced` | 43.2 | https://github.com/datalab-to/marker **[O]** |
| PaddleOCR-VL (first version) | 37.8 | https://github.com/allenai/olmocr **[O]** |
| DeepSeek-OCR | 33.3 | https://github.com/allenai/olmocr **[O]** |
| Kraken 7.3 + PP-OCRv6 medium | 24.1 | https://github.com/davanstrien/ocr-bench **[O]** (independent) |
| Indra OCR / Tesseract 4 | 20.0 / 18.4 | https://github.com/datalab-to/indra/blob/main/docs/benchmarks.md **[O]** (Datalab's harness, 200 dpi) |

Contradiction: Surya OCR 2 "Old scans" is 43.2 in Datalab's table and 41.8 in LightOn's table. https://github.com/datalab-to/marker **[O]**, https://huggingface.co/blog/lightonai/lightonocr-3 **[O]**

**Plain caveat.** Both benchmarks are mostly modern documents. olmOCR-Bench is 1,403 PDFs and about 7,010 pass/fail tests. Its headers-and-footers category passes a model for leaving text out; LightOn's note on its LightOnOCR-2-1B row says: "H&F rewards omission, not transcription thus a model that outputs nothing scores perfectly." https://huggingface.co/datasets/allenai/olmOCR-bench **[O]** A tool that must keep running heads for page mapping, or footnotes at the page foot, is working against that category. Neither tests long s, Latin passages, or footnote-to-anchor linking. PaddleOCR-VL-1.8, the OmniDocBench-era leader with the best faithfulness score, has **no olmOCR-Bench number** that I could find: not found.

---

## 3. Evidence on fidelity: rewording, hallucination, loops

These findings cut across all the VLM models, so they come first.

**CHAOS-Bench (character-level faithfulness).** 500 academic pages with 1,025 small planted character edits; a model is "faithful" if it transcribes the edited character rather than the expected spelling. Built by the Tencent HunyuanOCR-1.5 team; the table below is **Baidu's run**, from Table 5 of the PaddleOCR-VL-1.8 paper. https://arxiv.org/html/2612.04209 **[O]**

| Model | Faithful % | Hallucinated % | Missing % | Pages fully right % |
|---|---|---|---|---|
| Claude Opus 5.5 (general model) | 42.24 | 53.95 | 3.80 | 27.40 |
| **PaddleOCR-VL-1.8** | 31.41 | 63.32 | 5.27 | 12.60 |
| MiniCPM-OCR 1.0 | 30.83 | 63.71 | 5.46 | 12.20 |
| Claude Opus 5 (general model) | 30.83 | 64.00 | 5.17 | 16.40 |
| OXR-1.0 | 26.73 | 66.73 | 6.54 | 10.20 |
| TeleOCR | 23.12 | 71.51 | 5.37 | 6.20 |
| Xiaomi-OCR-0 | 17.85 | 77.07 | 5.07 | 5.60 |
| HunyuanOCR-1.5 | 16.29 | 75.51 | 8.20 | 5.40 |
| MinerU2.5-Pro-2605 | 13.85 | 81.56 | 4.59 | 3.60 |
| DeepSeek-OCR 2 | 13.66 | 78.63 | 7.71 | 2.60 |
| GLM-OCR | 13.46 | 78.34 | 8.20 | 4.40 |
| PaddleOCR-VL-1.6 | 10.73 | 83.71 | 5.56 | 1.40 |
| DeepSeek-OCR | 9.85 | 83.22 | 6.93 | 2.20 |
| OvisOCR3 | 5.56 | 88.78 | 5.66 | 1.00 |

All rows: https://arxiv.org/html/2612.04209 **[O]**. Other general models in the same table are all below 15% faithful (Grok 4.6 14.54; Kimi K3 7.71; Qwen3.8-Max-0902 4.78; GPT-6 Astra 3.61; GPT-6.1 Sol 2.83). **[O]**

- The paper's own reading: "Absolute scores are low across the board, since the edits are visually tiny and language priors pull models toward the expected spelling." https://arxiv.org/html/2612.04209 **[O]**
- **Not in the table:** Chandra, Surya, LightOnOCR, Granite Docling, olmOCR, dots.mocr. No CHAOS number found for any of them.
- What this means for Rebind (my reading): an unusual historical spelling is, to these models, the same thing as a planted edit. A model that "fixes" two thirds of planted edits will modernise old spellings at some rate. A high OmniDocBench rank does not protect against it: OvisOCR3 is tenth on OmniDocBench and last here.

**"Do VLMs Read or Rewrite?" (FaithC4).** 1,455 pages in English, Chinese and Korean; text is perturbed to see whether the model reads or guesses. Extra word-error under perturbation: general VLMs up to 6.9 points; OCR-specialised VLMs 0.1–3.4; traditional OCR under 0.8 (English). Rewriting reaches 10% for words of 4–6 characters and 0% at 8 or more. https://arxiv.org/abs/2607.21617 **[O]**

**"Reading or Guessing?" (Ancient Greek editions).** VLM errors "remain fluent even when wrong, producing plausible Greek substitutions"; traditional engines produce local noise that is easy to spot. https://arxiv.org/abs/2605.27750 **[O]**

**18th-century English print, TrOCR against Qwen** (ICDAR 2026; line-level 18th-century English printed text). The general VLM has lower character and word error and is more robust to damage, but shows "selective linguistic regularization and orthographic normalization"; the dedicated OCR transformer keeps spelling more consistently but its errors cascade. I read the abstract page only; it gives no numbers and does not name the Qwen version. https://arxiv.org/abs/2602.14524 **[O]**

**Britannica 1771, 50 pages, six VLM OCR models** (independent, a librarian-developer's open benchmark; ranking by a VLM judge, **no ground truth**). ELO: NuExtract3 (4B) 1734; GLM-OCR 1588; LightOnOCR-2 1588; FireRed-OCR 1426; dots.ocr 1409; DeepSeek-OCR 1255. "21 of 300 Britannica outputs exceed 8,000 characters, and 20 of those are repetition loops." A first dots.ocr run produced only `[OCR ERROR]`. https://github.com/davanstrien/ocr-bench **[O]** This is the only test I found of these models on 18th-century English print with long s, and it predates every model on my shortlist.

**Repetition loops, vendor-admitted.** DeepSeek reports the share of production outputs with repetition: 6.25% → 4.17% for user images and 3.69% → 2.88% for PDFs, DeepSeek-OCR → DeepSeek-OCR 2. https://arxiv.org/html/2601.20552 **[O]**

**Not found:** any ground-truth benchmark of a 2026 VLM OCR model on long-s English print or on Latin passages inside English books.

---

## 4. VLM OCR models

### 4.1 PaddleOCR-VL-1.8 (Baidu)

- **(a) Version, date, size.** PaddleOCR-VL-1.8; 958,588,736 parameters; `model.safetensors` 1.92 GB. https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8 **[O]** The card's news line says released 2026.12.03 with paper arXiv 2612.04209; the Hugging Face API says the repository was created 2026-08-31 and last modified 2026-12-17. The two dates disagree and I could not resolve it. **[O]** The card also still contains unresolved authoring comments ("TODO: confirm license string…", "TODO: confirm release date"). **[O]** Toolkit: `paddleocr` 3.8.0 on PyPI, 2026-12-03. https://pypi.org/pypi/paddleocr/json **[O]**
- **(b) Licence.** Code: Apache License 2.0. https://github.com/PaddlePaddle/PaddleOCR/blob/main/LICENSE **[O]** Weights: tagged `apache-2.0`. https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8 **[O]** No revenue cap or hosted-use restriction found.
- **(c) Apple Silicon.** Official tutorial: run the recogniser through MLX-VLM (`mlx-vlm>=0.3.11`, `mlx_vlm.server --port 8111`, then `--vl_rec_backend mlx-vlm-server`); "verified for accuracy and speed on the Apple M4". The examples name PaddleOCR-VL-1.6, not 1.8; no speed figure is given; the layout model runs on CPU through PaddlePaddle; Docker and the CLI launcher are not supported on Mac. https://www.paddleocr.ai/v3.8.0/en/version3.x/pipeline_usage/PaddleOCR-VL-Apple-Silicon.html **[O]** Official GGUF also exists: 0.94 GB model + 0.88 GB vision projector. https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8-GGUF **[O]** Speed on Apple Silicon: not found. Single GPU: 4.34 pages per second on one A100 80 GB (3.22 / 3.87 / 4.34 at concurrency 16 / 100 / 160), self-reported. https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8 **[O]**
- **(d) Output.** Two stages: PP-DocLayoutV4 finds and orders blocks (quadrilateral boxes, reading order), then the 0.9B model reads each block (512 new tokens per element in the Transformers example). **[O]** same card. Markdown and JSON. JSON `parsing_res_list` items carry `block_bbox`, `block_label`, `block_content`, `block_id`, `block_order`; layout boxes carry a `score`. https://www.paddleocr.ai/v3.8.0/en/version3.x/pipeline_usage/PaddleOCR-VL.html **[O]** Word or line boxes: a "spotting" task prompt exists; not documented as part of the page pipeline. Text confidence: none documented. **Footnotes are dropped from the Markdown by default**: the default `markdown_ignore_labels` is number, footnote, header, header_image, footer, footer_image, aside_text. Same docs page **[O]** — the JSON still has them, and the list is configurable.
- **(e) Benchmarks.** OmniDocBench v1.6: 97.43 official (https://github.com/opendatalab/OmniDocBench **[O]**), 97.44 self-reported. Self-reported only: Real5-OmniDocBench 94.67; Wild-OmniDocBench 91.18; MDPBench 91.02 (Latin-script languages 90.93); CHAOS-Bench faithful 31.41. https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8 and https://arxiv.org/html/2612.04209 **[O]** olmOCR-Bench for 1.8: not found (the first PaddleOCR-VL scored 80.0, old scans 37.8). Datalab's OmniParseBench gives PaddleOCR-VL-1.6 78.7 (vendor-run by a competitor). https://github.com/datalab-to/marker **[O]**
- **(f) Old books, Latin, long s, failures.** The paper's "ancient books" set is Chinese block prints, not relevant. https://arxiv.org/html/2612.04209 **[O]** Long s, Latin-language text: not found. Failure reports: a Hugging Face discussion on 1.6 asks for repetition-penalty settings **[S]**; nothing specific to historical print found.

### 4.2 TeleOCR (StarDoc-AI / XingChen-AGI; formerly NaviDC-OCR)

- **(a)** About 1.2B (1,415,072,768 parameters in safetensors; 2.83 GB). Released 2026/08/17 as NaviDC-OCR, renamed TeleOCR 2026/09/10. Paper arXiv 2608.12898. Built on MinerU, Qwen2.5-VL and Qwen3. https://huggingface.co/StarDoc-AI/TeleOCR **[O]**
- **(b)** Apache-2.0 tag on the weights; code at https://github.com/caipeng328/TeleOCR (LICENSE file not opened). **[O]** card.
- **(c)** No official Apple path. Community conversions exist: GGUF (`nandraj/NaviDC-OCR-GGUF`, `rleo/TeleOCR-GGUF`), MLX (`groxaxo/TeleOCR-oQ8-MLX`). Listed via the Hugging Face API **[O]**; none tested. Speed: not found.
- **(d)** MinerU-style two-step parse to Markdown/JSON with block boxes; word boxes and confidence: not found.
- **(e)** OmniDocBench v1.6 96.91 official, 96.87 self. Self-reported: Wild_OmniDocBench 88.53, Dr.DocBench 67.96. https://huggingface.co/StarDoc-AI/TeleOCR **[O]** CHAOS faithful 23.12 (Baidu's run). https://arxiv.org/html/2612.04209 **[O]**
- **(f)** Languages listed: Chinese and English; aimed at camera-captured documents. **[O]** card. Historical print: not found.

### 4.3 Chandra OCR 2 (Datalab)

- **(a)** `datalab-to/chandra-ocr-2`, repository created 2026-03-16; 5,295,564,288 parameters; 10.59 GB; built on Qwen 3.5. https://huggingface.co/datalab-to/chandra-ocr-2 **[O]** Package `chandra-ocr` v0.3.0 (2026-11-16); v0.2.0 on 2026-03-18 was "Chandra OCR 2". https://github.com/datalab-to/chandra/releases.atom **[O]** No Chandra 3 found.
- **(b)** Code: Apache-2.0. Weights: "AI PUBS OPEN RAIL-M LICENSE (MODIFIED)" with a **$2,000,000** revenue/funding threshold, a no-compete clause and an output share-alike clause — full wording in §5.1. https://huggingface.co/datalab-to/chandra-ocr-2/blob/main/LICENSE **[O]** Card summary: "free for research, personal use, and startups under $2M funding/revenue. Cannot be used competitively with our API." **[O]** The README adds: "Commercial self-hosting requires a license". https://github.com/datalab-to/chandra **[O]**
- **(c)** Official methods are a vLLM server ("needs an NVIDIA GPU and Docker or Podman") or Hugging Face Transformers (`--method hf`). No MLX, llama.cpp or MPS path is documented. https://github.com/datalab-to/chandra **[O]** Community GGUFs exist (e.g. `prithivMLmods/chandra-ocr-2-GGUF`) — untested. At 10.6 GB in bf16 it would need quantising to sit comfortably in 24 GB. Speed: H100 with vLLM 1.44 pages per second (self); IBM measured 1.8 (https://huggingface.co/ibm-granite/granite-docling-v2-2b **[O]**). Apple Silicon speed: not found.
- **(d)** Markdown, HTML, and `_chunks.json` ("layout blocks with bounding boxes and labels"). https://github.com/datalab-to/chandra **[O]** Word boxes: no. Confidence: not documented.
- **(e)** olmOCR-Bench 85.8 ± 0.8 (old scans 51.1; headers & footers 91.4), self-reported. Datalab's own 43-language benchmark: 77.8% average; **Latin: 73.8%** (Datalab API 78.0%, Chandra 1 55.9%, Gemini 2.5 Flash 70.5%). https://huggingface.co/datalab-to/chandra-ocr-2 **[O]** OmniParseBench (Datalab's own) 90.1. https://github.com/datalab-to/marker **[O]** IBM's pooled content score: 88.4. https://huggingface.co/ibm-granite/granite-docling-v2-2b **[O]**
- **(f)** The Latin score is the only per-language Latin number I found for any model, and 73.8% is well below its English score. Long s: not found. Failure reports: not found.

### 4.4 olmOCR 2 (Allen Institute for AI)

- **(a)** Toolkit v0.4.27 (2026-03-12). https://github.com/allenai/olmocr/releases.atom **[O]** Model is still `olmOCR-2-7B-1025`: created 2025-10-06; 8,292,166,656 parameters; 16.6 GB (BF16), FP8 variant 10.08 GB; base Qwen2.5-VL-7B; language tag English. https://huggingface.co/allenai/olmOCR-2-7B-1025 **[O]** No new olmOCR model since October 2025: the newest 14 allenai repositories contain none. Hugging Face API **[O]**
- **(b)** Code Apache-2.0 (https://github.com/allenai/olmocr/blob/main/LICENSE **[O]**); weights Apache-2.0 tag. **[O]**
- **(c)** README requires an NVIDIA GPU with at least 12 GB for local use and does not mention Apple Silicon. https://github.com/allenai/olmocr **[O]** Community: `mlx-community/olmOCR-2-7B-1025-mlx-8bit` (9.46 GB) and GGUFs. Hugging Face API **[O]** Speed on Apple Silicon: not found.
- **(d)** Plain Markdown in reading order. No boxes, no confidence. Headers and footers are removed by design.
- **(e)** olmOCR-Bench 82.4 ± 1.1 (in-house, old scans 47.7). https://github.com/allenai/olmocr **[O]** OmniDocBench v1.6 85.74 (official board **[O]**). OmniParseBench 42.6, scoring 0 on layout because it emits no boxes (Datalab **[O]**).
- **(f)** Trained with historical scans in mind (the "old scans" splits are its own). Failure reports for this model on historical print: not found. Superseded on its own benchmark by smaller Apache-2.0 models.

### 4.5 DeepSeek-OCR 2 (DeepSeek)

- **(a)** `deepseek-ai/DeepSeek-OCR-2`, created 2026-01-27; 3,389,119,360 parameters; 6.78 GB; paper arXiv 2601.20552. https://huggingface.co/deepseek-ai/DeepSeek-OCR-2 **[O]** No DeepSeek-OCR-3: the newest 14 deepseek-ai repositories contain none. Hugging Face API **[O]**
- **(b)** Apache-2.0 (version 2); the original DeepSeek-OCR is MIT. **[O]** both cards.
- **(c)** Card requires CUDA and flash-attn. **[O]** Community GGUF (`sabafallah/DeepSeek-OCR-2-GGUF`, `ggml-org/DeepSeek-OCR-GGUF` for v1) and `mlx-community/DeepSeek-OCR-8bit`. Hugging Face API **[O]** Speed on Apple Silicon: not found.
- **(d)** Markdown; a grounding prompt (`<|grounding|>Convert the document to markdown.`) adds block boxes; `Free OCR.` gives plain text. **[O]** card. No word boxes or confidence.
- **(e)** OmniDocBench v1.6 90.25 (official board **[O]**); the paper reports 91.09 on v1.5 (https://arxiv.org/html/2601.20552 **[O]**). olmOCR-Bench 76.3 (source is a tweet; dataset page **[O]**). CHAOS faithful 13.66. **[O]**
- **(f)** Vendor-admitted repetition rate of 2.88–4.17% (§3). A Hugging Face discussion on the first version reports endless repetition on some pages, also under Ollama. https://huggingface.co/deepseek-ai/DeepSeek-OCR/discussions/89 **[S]** Last of six on the Britannica 1771 test (version 1). **[O]** Not a candidate.

### 4.6 MinerU 2.5-Pro VLM (OpenDataLab) — see also §5.4

- **(a)** `opendatalab/MinerU2.5-Pro-2605-1.2B`, created 2026-05-20; 1,156,026,624 parameters; 2.31 GB; paper arXiv 2604.04771; languages Chinese and English. https://huggingface.co/opendatalab/MinerU2.5-Pro-2605-1.2B **[O]**
- **(b)** Weights tagged Apache-2.0. **[O]** The MinerU toolkit has its own licence (§5.4). The older MinerU2.5-2509 weights were AGPL-3.0.
- **(c)** Through the MinerU toolkit on a Mac the VLM runs under llama.cpp with Metal (§5.4). **[O]** Single GPU: 2.12 pages per second on an A100 (self). **[O]** card.
- **(d)** Two-step: layout, then per-block content. Block boxes; no word boxes or confidence documented.
- **(e)** OmniDocBench v1.6 95.75 official, 95.72 self. **[O]** olmOCR-Bench: 75.2 for MinerU 2.5.4 (author-reported, 2025). **[O]** OmniParseBench 87.1 (Datalab). **[O]** CHAOS faithful 13.85. **[O]**
- **(f)** Historical print: not found. Low CHAOS score is a warning sign for fidelity.

### 4.7 dots.mocr / dots.ocr (rednote-hilab; Hugging Face namespace now `dots-studio`)

- **(a)** dots.mocr ("dots.ocr 1.5"), created 2026-03-19; 3,039,179,264 parameters; about 6.09 GB; paper arXiv 2603.13032. dots.ocr: 2025-07-30, same parameter count. https://huggingface.co/dots-studio/dots.mocr **[O]**
- **(b)** Code MIT: "MIT License, Copyright (c) 2025 rednote-hilab". https://github.com/rednote-hilab/dots.mocr/blob/master/LICENSE **[O]** Weights: MIT tag on the card; there is no LICENSE file inside the Hugging Face repository. **[O]**
- **(c)** vLLM (integrated since 0.11.0) or Transformers. Community GGUF (`prithivMLmods/dots.mocr-GGUF`, `ggml-org/dots.ocr-GGUF`). **[O]** API listing. Apple Silicon speed: not found. H100: 3.2 pages per second (IBM's measurement **[O]**).
- **(d)** JSON list of layout elements in reading order, each with `bbox` [x1,y1,x2,y2], `category` (Caption, Footnote, Formula, List-item, Page-footer, Page-header, Picture, Section-header, Table, Text, Title) and `text`; plus Markdown. **[O]** card. Block boxes only; no confidence.
- **(e)** olmOCR-Bench 83.9 ± 0.9, old scans 48.2 (self). **[O]** OmniDocBench v1.6: dots.ocr 90.77 (official **[O]**); dots.mocr not on the board. OmniParseBench 87.9 (Datalab **[O]**). IBM pooled content 93.5 **[O]**.
- **(f)** Card limitation: "Parsing Failures… may still occur occasionally". **[O]** dots.ocr was fifth of six on Britannica 1771 and failed its first run outright. https://github.com/davanstrien/ocr-bench **[O]**

### 4.8 LightOnOCR-3 (LightOn)

- **(a)** Released 2026-10-08 in three sizes: 4B (4,539,265,536 parameters, 9.08 GB), 1B (1,005,647,872, 2.01 GB), 0.8B (852,985,920, 1.71 GB). https://huggingface.co/blog/lightonai/lightonocr-3 and the three cards under https://huggingface.co/lightonai **[O]**
- **(b)** Apache 2.0 for code and weights. **[O]** blog.
- **(c)** Transformers; the 1B card shows an MPS device path. **[O]** Community GGUFs (prithivMLmods, mradermacher) via the API listing **[O]**. Apple Silicon speed: not found. H100: 0.8B 4.78 pages per second, 4B 3.36 (self). **[O]**
- **(d)** Two modes: an empty prompt gives a Markdown transcription; a `grounding` prompt gives blocks with a label and a box on a 0–1000 grid; labels include footnote, header, footer, page_number, aside_text. **[O]** No word boxes, no confidence. **The card recommends sampling at `temperature=0.2`**, which makes output non-deterministic; Rebind should force greedy decoding and check quality again. **[O]**
- **(e)** olmOCR-Bench (self): 4B 86.3 (old scans 52.5); 0.8B 85.5 (48.7); 1B 84.5 (48.3). **[O]** OmniParseBench 82.9 for the 4B (Datalab **[O]**). IBM pooled content 86.3 (4B) and 84.4, with OmniDocBench-1.6 content only 76.3 / 66.1 — a large gap from LightOn's own picture. https://huggingface.co/ibm-granite/granite-docling-v2-2b **[O]** Not on the OmniDocBench board.
- **(f)** Best open "old scans" score at a size that fits this Mac. Predecessor LightOnOCR-2 tied second on Britannica 1771. **[O]** A dataset-script commit reports LightOnOCR-2 repetition loops in 2 of 10 samples. https://huggingface.co/datasets/uv-scripts/ocr **[S]**

### 4.9 Nanonets-OCR2 (Nanonets)

- **(a)** Open weights are still `Nanonets-OCR2-3B` (created 2025-10-13; 3,754,622,976 parameters; 7.5 GB; base Qwen2.5-VL-3B) and `Nanonets-OCR2-1.5B-exp`. Nothing newer in the organisation's repositories. Hugging Face API **[O]** "Nanonets OCR-3" (2026-03-15) appears to be hosted and priced, with no open weights: **[S]**, not confirmed.
- **(b)** `Nanonets-OCR2-3B`: **no licence stated** — no licence tag and no LICENSE file in the repository file list. Hugging Face API **[O]** `Nanonets-OCR2-1.5B-exp` is tagged Apache-2.0. **[O]** Treat the 3B as unlicensed until stated otherwise.
- **(c)** Transformers / vLLM; repository includes an Ollama `Modelfile`. **[O]** Apple Silicon speed: not found.
- **(d)** Markdown with `<page_number>`, `<watermark>` and `<img>` description tags and HTML tables. **[O]** card. No boxes, no confidence.
- **(e)** olmOCR-Bench 69.5 (headers & footers 32.1; old scans 40.9), reproduced in-house by the Allen Institute. **[O]** OmniParseBench 43.6 (Datalab **[O]**).
- **(f)** Not found. Not a candidate: unclear licence and overtaken.

### 4.10 Granite Docling V2 (IBM)

- **(a)** `ibm-granite/granite-docling-v2-2b`: created 2026-11-23; 2.2B model (2.68B checkpoint including multi-token-prediction heads); 5.37 GB; paper arXiv 2611.37727; base granite-4.0-1b. `granite-docling-v2-500m`: created 2026-07-24; 576,574,722 parameters; 1.15 GB. Older `granite-docling-258M`: 257,517,120 parameters; 0.52 GB. https://huggingface.co/ibm-granite/granite-docling-v2-2b , https://huggingface.co/ibm-granite/granite-docling-v2-500m **[O]**
- **(b)** Apache 2.0 for the weights. **[O]** Docling code is MIT (§5.5).
- **(c)** **Official Apple Silicon support**: "Runs on Apple silicon with MLX-VLM, with no conversion" (`mlx-vlm>=0.8.1`); official MLX weights `ibm-granite/granite-docling-v2-2b-mlx` (3.21 GB, 8-bit, "about 3 GB"); bf16 needs about 6 GB, 8-bit about 4 GB. https://huggingface.co/ibm-granite/granite-docling-v2-2b-mlx **[O]** Apple Silicon speed for V2: not found. For the old 258M: one page 15.92 s in PyTorch against 1.73 s in MLX-VLM on an M3 Max — a promotional post by the MLX-VLM maintainers, 2026-10-26, no method given. https://www.neywalabs.ai/blog/docling-mlx-vlm-case-study **[O]** H100 (self): 2B 10.1 pages per second with multi-token prediction, 6.8 without; 500M 18.5. **[O]**
- **(d)** Emits **DocLang** XML: element type, box on a 512×512 grid, content, in reading order; tables as OTSL; inline sub- and superscripts; footnotes, page headers and footers as their own element types. Converts to Markdown, HTML or JSON through `docling-core`. Element boxes only; no word boxes; no confidence. Uses greedy decoding (temperature 0). A Docling pipeline preset for V2 was not yet released per a comment in the card. **[O]**
- **(e)** Self-reported pooled content accuracy (1 − normalised edit distance, 20,502 pages): V2 2B 95.8; V2 500M 94.0; dots.mocr 93.5; MinerU 2.5 Pro 93.0; Nemotron 3.5 Parse 91.6; Chandra 88.4; Unlimited-OCR 2 88.2; LightOnOCR 3 4B 86.3; Granite-Docling 258M 76.7. IBM says these are "not comparable with scores published on the original benchmarks", and part of the pool is internal and unreleased. **[O]** Not on the OmniDocBench or olmOCR-Bench boards. CHAOS: not found.
- **(f)** Languages: 12 listed, including English, German, French, Spanish, Italian; Latin is not listed. **[O]** Historical print, long s: not found. Failure reports: not found (model is five weeks old).

### 4.11 GOT-OCR 2.0 (StepFun)

- **(a)** `stepfun-ai/GOT-OCR2_0`, 2024-09-12; 716,033,280 parameters; 1.43 GB. No newer version. https://huggingface.co/stepfun-ai/GOT-OCR2_0 **[O]**
- **(b)** Apache-2.0. **[O]**
- **(c)** `mlx-community/GOT-OCR2_0-4bit` exists. API listing **[O]** Speed: not found.
- **(d)** Plain or formatted text; no layout boxes in normal use.
- **(e)** olmOCR-Bench 48.3, old scans 22.1 — from the 2025 version of the olmOCR README table, recalled from earlier knowledge; the row is no longer in the current README and I did **not** re-verify it today.
- **(f)** Obsolete; not a candidate.

### 4.12 Other H2-2026 leaders, briefly

- **DT-OCR-1.0** (inclusionAI, Ant Digital Technologies). Created 2026-12-28; 852,985,920 parameters; 1.73 GB; Apache-2.0; fine-tuned from Qwen3.5; reads elements found by PP-DocLayoutV4. OmniDocBench v1.6 97.74 official, 97.83 self. 4.09 pages per second on an A800. Community GGUF (bartowski) and MLX (`mlx-community/DT-OCR-1.0-OptiQ-4bit`, 0.87 GB). Three days old; no independent evaluation, no CHAOS score. https://huggingface.co/inclusionAI/DT-OCR-1.0 **[O]**
- **OXR-1.0** (SoMarkAI). Created 2026-10-02; 1,534,378,216 parameters; 3.16 GB. Licence "OXR Open Source License": Apache 2.0 plus terms — a commercial licence is needed if total funding or annual revenue exceeds USD 2,000,000, and services to third parties must display "Powered by SoMark OXR". 13 element types including Footnote; headers and footers filtered by default. olmOCR-Bench 87.84 (self, unverified, top of the community list); OmniDocBench 97.03; CHAOS faithful 26.73. https://huggingface.co/SoMarkAI/OXR-1.0 **[O]**
- **Lingee-OCR** and **Ki-OCR** inherit the OXR licence. https://huggingface.co/sharonjunjun/Lingee-OCR , https://huggingface.co/AndyLiuys/Ki-OCR **[O]**
- **Uzhi-OCR Luma 3.1**. 0.85B; Apache-2.0; built on OvisOCR3; olmOCR-Bench 83.30 (self). https://huggingface.co/Uzhi-AI/Uzhi-OCR-Luma-3.1 **[O]**
- **OvisOCR3** (Alibaba, ATH-MaaS). 852,985,920 parameters; Apache-2.0; base Qwen3.5-0.8B. Notable: it has a **word-level text-spotting prompt** returning a box and text per word. But CHAOS faithful is 5.56, the worst listed, and the card prescribes "repeated-tail cleanup" post-processing. https://huggingface.co/ATH-MaaS/OvisOCR3 **[O]**
- **MiniCPM-OCR 1.0** (OpenBMB). 1.3B; Apache-2.0; runs on vLLM, SGLang, llama.cpp, Ollama; official GGUF; two-stage with PP-DocLayoutV3. OmniDocBench 96.44; CHAOS faithful 30.83 (second among OCR models). https://huggingface.co/openbmb/MiniCPM-OCR-1.0 **[O]** A dense page in 3.68 s on an M5 Max under MLX: **[S]**.
- **GLM-OCR** (Z.ai). 2026-01-30; 1,325,258,240 parameters (card says 0.9B); MIT; Ollama support; `mlx-community/GLM-OCR-8bit` 1.59 GB; uses PP-DocLayoutV3; 1.86 pages per second on PDFs (self). OmniDocBench 95.22; CHAOS 13.46; tied second on Britannica 1771. https://huggingface.co/zai-org/GLM-OCR **[O]**
- **HunyuanOCR / 1.5** (Tencent). "Tencent Hunyuan Community License" (not a standard open licence); llama.cpp support; card sets `repetition_penalty` 1.08. https://huggingface.co/tencent/HunyuanOCR **[O]**
- **Youtu-Parsing-Omni** (Tencent). 5B; custom licence. https://huggingface.co/tencent/Youtu-Parsing-Omni **[O]**
- **Unlimited-OCR-2** (Baidu). 3.34B; MIT; created 2026-10-26. https://huggingface.co/baidu/Unlimited-OCR-2 **[O]** (card not read in detail).
- **Infinity-Parser2-Pro** (INF). Released 2026-05-11; 35,107,181,936 parameters; 70.23 GB; Apache-2.0; built on Qwen3.5. olmOCR-Bench 87.6 (self) with the best old-scans score of any model, 58.2 (per LightOn's table). Far too large for 24 GB; relevant only to a rented GPU. https://huggingface.co/infly/Infinity-Parser2-Pro , https://huggingface.co/blog/lightonai/lightonocr-3 **[O]** An "Infinity-Parser3-Preview" (December 2026, 2.21B): **[S]**.
- **CHURRO** (Stanford; arXiv 2509.19768). A 3B open-weight VLM trained for historical documents; 82.3% on printed and 70.1% on handwritten text on its own dataset. **[S]** — licence, size and current status not verified. Worth a second look because it is the only model aimed at historical text.
- **Sangfor-OCR**: card not opened; nothing beyond the leaderboard row.

### 4.13 General VLMs, briefly

- **Qwen.** Newest open multimodal releases in the Qwen organisation: `Qwen4-35B-A3B` (2026-12-03, Apache-2.0) and `Qwen3.8-27B` (2026-08-05, Apache-2.0); `Qwen3.8-Flash-Next` carries a non-standard licence. Hugging Face API listing **[O]**; cards not read. The older Qwen3-VL (2B/4B/8B, Apache-2.0, official GGUF, October 2025) is what most 2026 OCR models were benchmarked against; Qwen3.5 is the base of Chandra 2, Surya 2.5, LightOnOCR-3-4B, DT-OCR and OvisOCR3. **[O]** per their cards. olmOCR-Bench: Qwen 3 VL 8B 64.6 (Datalab's table **[O]**). On CHAOS, Qwen3.8-Max scores 4.78% faithful. **[O]**
- **Gemma.** Gemma 4: `gemma-4-E4B-it` (2026-03-02), `gemma-4-12b-it` (2026-05-23), plus 26B-A4B and 31B; licence tag apache-2.0 with a link to a Gemma 4 licence page (text not read). https://huggingface.co/google/gemma-4-12b-it **[O]** No OCR benchmark numbers found for Gemma 4.
- Finding that applies to both: general VLMs rewrite more than OCR-specialised ones (FaithC4, §3), and a dedicated OCR model normalises spelling less than Qwen on 18th-century English (§3). They are not candidates for the transcription step.

---

## 5. Pipeline toolkits

### 5.1 The Datalab weight licence (applies to Marker, Surya, Indra, Chandra)

- All four **code** repositories are Apache-2.0. GitHub API for datalab-to/marker, /surya, /indra, /chandra **[O]**
- The **weights** use "AI PUBS OPEN RAIL-M LICENSE (MODIFIED), Version 0.1, March 2, 2023 (Modified)". https://huggingface.co/datalab-to/surya-ocr-2.5/blob/main/LICENSE , https://huggingface.co/datalab-to/chandra-ocr-2/blob/main/LICENSE , https://huggingface.co/datalab-to/indra-ocr **[O]**
- Attachment A, "2. Commercial" — you may not use the model: "(a) for any purpose if You (your employer, or the entity you are affiliated with) generated more than five million US Dollars ($5,000,000) in gross revenue in the prior year, except where Your Use is limited to personal use or research purposes; (b) … has raised more than five million US dollars ($5,000,000) in total equity or debt funding…; or (c) for any purpose if You … provides or otherwise makes available any product or service that competes with any product or service offered by or made available by Licensor or any of its affiliates." **[O]** The figure is **$5,000,000 for surya-ocr-2.5 and indra-ocr** and **$2,000,000 for chandra-ocr-2**. **[O]**
- Clause 8, "Share-a-Like": "You agree to apply this License (to the exclusion of all others) to any and all copies of the Model, Derivatives of the Model, … and to the Output and any derivatives, changes or improvements to or of the Output." **[O]**
- Also: clause 4 allows hosting if the use restrictions are passed on; clause 7 requires attribution; clause 9 lets the licensor restrict usage remotely. **[O]**
- Exception: `datalab-to/indra-tiny` (975 KB, Latin script only) is Apache 2.0. Hugging Face API **[O]**
- **My reading, not legal advice.** A solo developer is under the cap. But (c) could be read to cover a hosted book-conversion service, since Datalab sells document conversion; and clause 8 on its face asks that the OCR text itself be passed on under this licence, which sits badly with publishing a public-domain book as an unencumbered EPUB. This needs a decision before any Datalab weight is on the main path.

### 5.2 Marker 2.2.1 and Surya OCR 2.5

- **(a)** `marker-pdf` 2.2.1: PyPI 2026-11-27, GitHub release 2026-12-07. https://pypi.org/pypi/marker-pdf/json , https://github.com/datalab-to/marker/releases.atom **[O]** Surya v0.24.1 (2026-12-04); v0.23.0 on 2026-10-29 was "Surya 2.5". https://github.com/datalab-to/surya/releases.atom **[O]**
- **What the modes are** (Marker README https://github.com/datalab-to/marker **[O]**):
  - `no_ocr` — embedded PDF text only.
  - `fast`, alias **`indra`** — the default on CPU and Apple MPS. Runs **Indra** in-process: ONNX layout, reading order and line OCR, about 29 MB of weights.
  - `balanced` — the GPU default. Embedded text plus Indra on clean Latin-script prose; sends equations, tables, CJK and scans to the Surya 2.5 VLM.
  - `vllm`, aliases **`surya`** and `accurate` — full-page Surya 2.5 on every page.
- **What Surya OCR 2.5 is.** Not the old detection-plus-recognition pipeline: a single 689,356,864-parameter VLM (Qwen3.5-style) that does layout, OCR and tables in one pass. 1.38 GB safetensors; repository created 2026-10-25. GGUF repository: 1.18 GB full, 0.63 GB Q8_0, 0.21 GB vision projector. https://huggingface.co/datalab-to/surya-ocr-2.5 , https://huggingface.co/datalab-to/surya-ocr-2.5-gguf **[O]**
- **(b)** Code Apache-2.0; weights modified OpenRAIL-M with the $5M cap, no-compete and output share-alike (§5.1). **[O]**
- **(c) Apple Silicon.** Marker starts a model server by itself: vLLM in Docker on NVIDIA, or llama.cpp's `llama-server` on CPU and Apple Silicon (`brew install llama.cpp`). **[O]** Surya backends: vllm; llama.cpp (chosen automatically on Apple Silicon); mlx (opt-in, experimental, pinned to `mlx-vlm==0.7.10` and `transformers<5.18`). **[O]** **Measured by Datalab on an M4 Max (36 GB), llama.cpp with Metal, 96 DPI, 8 parallel: 0.190 pages per second (bf16) / 0.198 (Q8_0); median latency 38.9 s, 95th percentile 55.7 s; peak memory 4.3–4.8 GB.** https://huggingface.co/datalab-to/surya-ocr-2.5 **[O]** That is about 5 seconds a page on a faster chip than this Mac, so a 400-page book is over half an hour at best (my arithmetic). H100: 4.52 pages per second at 192 DPI. **[O]** Marker's own throughput table (GPU): `vllm` 4.5, `balanced` 16.9, `fast` 23.6, `no_ocr` 57.0 pages per second. **[O]**
- **(d) Output.** Marker: Markdown, JSON, HTML, chunks. The JSON is a block tree with `polygon` per block and block types including Footnote, PageHeader, PageFooter, Line, Span; Markdown gets "Superscripts for footnotes"; headers and footers are removed unless `--keep_headers_footers`. `--keep_chars` gives character boxes **only for digital PDFs**: "pages that go through the VLM return block-level HTML without character boxes". **[O]** Surya 2.5 blocks: `label`, `raw_label`, `reading_order`, `html`, `polygon`, `bbox`, `confidence` ("mean per-token probability across the block's decode (0-1)"), `skipped`, `error`. https://huggingface.co/datalab-to/surya-ocr-2.5 **[O]** So: **block boxes and one confidence per block; no word boxes.** `--use_llm` adds a hosted LLM pass (default gemini-3.5-flash) — a rewording risk Rebind should leave off. **[O]**
- **(e) Benchmarks** (all self-reported by Datalab **[O]**): olmOCR-Bench `vllm` 83.7, `balanced` 76.0, `fast` 66.6, `no_ocr` 43.6; old scans 44.3 / 43.2 / 43.2 / 14.3. OmniParseBench (Datalab's own): `vllm` 85.9, `balanced` 80.5, `fast` 78.6. Datalab's 91-language benchmark for Surya 2.5: 74.9% overall; English 90.3%; **Latin 62.6%** (Surya 2: 59.9%); Greek 72.2%. https://huggingface.co/datalab-to/surya-ocr-2.5/blob/main/static/docs/multilingual.md **[O]** OmniDocBench: only "Marker (v1.8.2) 78.44" is on the board, an old version. **[O]**
- **(f)** Known issue: `transformers` ≥ 5.18 loads the tokenizer wrongly and accented characters become `�` — directly relevant to Latin and French passages. The troubleshooting notes say preprocessing helps "very old/blurry scans". https://huggingface.co/datalab-to/surya-ocr-2.5 **[O]** Long s: not found. Latin at 62.6% is the weakest Latin figure of the two models that publish one.

### 5.3 Indra OCR (Datalab) — what Marker's `fast`/`indra` mode runs

- **(a)** `indra-ocr` 1.3.1 on PyPI (2026-12-15). https://pypi.org/pypi/indra-ocr/json **[O]** A compact CPU OCR pipeline on ONNX Runtime with no PyTorch; default model set about 114 MB (v1.2.0 models; Marker's table calls it "12M" parameters and its bundled subset about 29 MB); `tiny` variant 975 KB, Latin script only. https://github.com/datalab-to/indra , https://huggingface.co/datalab-to/indra-ocr **[O]** The parameter counts I saw disagree (12M in Marker's table; 1,250,566 in the Hugging Face API, probably one file only): not resolved.
- **(b)** Code Apache-2.0; default weights modified OpenRAIL-M ($5M); `indra-tiny` weights Apache 2.0. **[O]** §5.1.
- **(c)** Tested on macOS Apple silicon per README; CPU only. **[O]** Speed on x86 (Datalab): 6.2 pages per second on 4 cores, 43.9 on 32; version 1.2.0 with maths reading on is slower (3.77 on 4 cores). https://github.com/datalab-to/indra/blob/main/docs/benchmarks.md **[O]** Apple Silicon figure: not found.
- **(d)** Markdown, text, JSON. `page.lines` gives `Line(box, text, conf)` — **line boxes and line confidence**; `--words` adds **word text and boxes**. Blocks are labelled, including Footnote, Page-Header, Page-Footer. **[O]** README. The pipeline ships "language model" files (`lm.npz`); how strongly they pull output toward expected words I did not verify.
- **(e)** OmniParseBench 78.9 (71.6 with `--no-math`) (Datalab **[O]**). olmOCR-Bench splits, Datalab's harness: headers & footers 91.2; multi-column 70.0; long tiny text 67.9; tables 60.5; **old scans 20.0** (Tesseract 4: 18.4). **[O]** benchmarks.md.
- **(f)** README limitations: "Degraded scans. Old, faded or low-resolution scans read poorly (29.5% on the OmniParseBench degraded-scan tests)"; diacritic confusions. **[O]** So Marker's default mode on this Mac is the wrong tool for old scans, by its authors' own account.

### 5.4 MinerU 4.5 (OpenDataLab)

- **(a)** `mineru` 4.5.8 on PyPI, 2026-12-30. https://pypi.org/pypi/mineru/json **[O]**
- **(b)** "MinerU Open Source License": Apache 2.0 plus additional terms. A commercial licence is required if "monthly active users (MAU) exceed 100 million; or total monthly revenue exceeds USD 20 million"; and "If you provide online services to third parties based on MinerU, you must clearly and prominently indicate … that MinerU is used." https://github.com/opendatalab/MinerU/blob/master/LICENSE.md **[O]** VLM weights tagged Apache-2.0 (§4.6).
- **(c)** Four tiers: flash, basic, standard, advanced. On Apple Silicon: small models on Torch/MPS; the VLM on **llama.cpp with Metal**; at least 16 GB unified memory. Basic uses small models only and can run on CPU; standard adds the VLM; advanced shares weights with standard and spends more compute. https://opendatalab.github.io/MinerU/usage/tiers/ **[O]** README: "Mac Torch GPU runs ~2× faster" than 4.4; basic's small-model bundle is "around 400 MB". https://github.com/opendatalab/MinerU **[O]** Pages per second on a Mac: not found.
- **(d)** Markdown plus JSON. Small models include PP-OCRv6 detection, PP-DocLayoutV4 layout, a formula model and table models. **[O]** tiers page. The exact JSON fields (block or span boxes, any scores) for 4.5: not verified today; footnote handling: not found.
- **(e)** README: "Standard scores 95.71 on OmniDocBench 1.6"; "Basic reaches 93.07". **[O]** Official board: MinerU2.5-Pro 95.75; MinerU-Pipeline 86.47. **[O]** Marker's table puts the MinerU pipeline at 72.7 on olmOCR-Bench and 0.54 pages per second (Datalab **[O]**).
- **(f)** Languages on the VLM card: Chinese and English. CHAOS faithful 13.85 for the VLM. Historical print: not found.

### 5.5 Docling (IBM / LF AI)

- **(a)** `docling` 2.159.2 on PyPI, 2026-12-23. https://pypi.org/pypi/docling/json **[O]**
- **(b)** Code MIT. https://github.com/docling-project/docling/blob/main/LICENSE **[O]** Bundled layout and table models: CDLA-Permissive-2.0 / Apache-2.0 **[S]**. Each OCR engine keeps its own licence.
- **(c)** Runs on macOS; VLM pipeline uses MLX-VLM for Granite Docling (§4.10). Speed: only the 258M figure in §4.10.
- **(d)** One document model (`DoclingDocument`) exported to Markdown, HTML, JSON; reading order, tables, footnotes, page headers and footers as labelled items. OCR engines it can drive: RapidOCR (PP-OCR v4, v5, v6 models), Nemotron-OCR, EasyOCR, Tesseract CLI, tesserocr, **ocrmac (Apple Vision)**, and a remote KServe option. https://docling-project.github.io/docling/concepts/OCR/ **[O]** Which engine is the default: the official page does not say; snippets say EasyOCR **[S]**.
- **(e)** OmniParseBench 67.5 (Datalab **[O]**). Not on the other boards in a current version.
- **(f)** Not found.
- Why it matters to Rebind (my reading): Docling is the one MIT-licensed framework that already unifies a VLM front end, classical OCR engines including Apple Vision, and a structured document model with footnotes.

---

## 6. Traditional (non-generative) engines

These cannot "reword": they read glyphs line by line, and their errors are local noise. They are also the only source of word boxes with confidences.

### 6.1 Tesseract 5

- **(a)** 5.5.6, released 2026-12-19. https://github.com/tesseract-ocr/tesseract/releases.atom **[O]**
- **(b)** Apache License 2.0 for the code and for the `tessdata_best` models. https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE , https://github.com/tesseract-ocr/tessdata_best/blob/main/LICENSE **[O]**
- **(c)** Native CPU program; no GPU needed. Speed (Datalab's run on x86, not Apple): 0.78 pages per second on 4 cores; with `eng` and one thread 3.4 s a page. https://github.com/datalab-to/indra/blob/main/docs/benchmarks.md **[O]** Apple Silicon figure: not found.
- **(d)** Text, hOCR, ALTO XML, PAGE XML (line or word level), TSV, searchable PDF. https://github.com/tesseract-ocr/tesseract/blob/main/doc/tesseract.1.asc **[O]** hOCR carries a box and a confidence per word (`ocrx_word` … `x_wconf`); `hocr_char_boxes` adds per-character boxes and confidences (`ocrx_cinfo`, `x_conf`), approximate under the LSTM engine; `lstm_choice_mode` adds alternative characters with confidences. https://github.com/tesseract-ocr/tesseract/blob/main/src/api/hocrrenderer.cpp **[O]** TSV: "Each recognized word is output as one row with its bounding box, confidence and text." **[O]** man page. Layout analysis is basic (columns yes; no footnote or header labels).
- **(e)** No leaderboard entry on the two main boards as a full system. OmniParseBench 5.9 overall (a structure-heavy metric, vendor-run); text family 19.3 in Indra's run and 17.6 on the OmniParseBench board. **[O]** olmOCR-Bench old scans 18.4 (Tesseract 4, Datalab's harness **[O]**).
- **(f) Character sets — the key finding.** In the official training data (`langdata_lstm`):
  - `eng.unicharset` (112 entries) contains **no ſ, æ or œ**.
  - `lat.unicharset` (101 entries) contains **no ſ, æ or œ**; its accents are limited to É Ó Í Á Ü À é ó ü à á í.
  - `enm.unicharset` (Middle English) contains ſ, þ, Þ, ﬀ, ﬆ.
  - `script/Latin.unicharset` (3,505 entries) contains Æ, æ, œ, ſ, ﬁ, ﬂ, ﬅ, ﬆ.
  - https://github.com/tesseract-ocr/langdata_lstm (files `eng/eng.unicharset`, `lat/lat.unicharset`, `enm/enm.unicharset`, `script/Latin.unicharset`) **[O]**. Caveat: I read the training character lists, not the shipped `.traineddata` files (no model downloads).
  - Consequence: `-l eng` or `-l lat` will turn "Cæsar" into "Caesar"/"Cesar" and every ſ into f or s. `script/Latin` is the stock model to test.
- Historical models: `enm`, `frm`, `ita_old`, `spa_old`, `frk`/`deu_latf`, `script/Fraktur` ship with tessdata. UB Mannheim's `frak2021` / GT4HistOCR models target German Fraktur and early modern Latin (ground truth CC BY 4.0): **[S]**. `tesstrain` allows fine-tuning on one's own pages: not re-verified today.

### 6.2 Kraken

- **(a)** 7.3, released 2026-12-04. https://github.com/mittagessen/kraken/releases.atom **[O]**
- **(b)** Apache 2.0. https://kraken.re/main/index.html **[O]** Models are licensed individually on Zenodo.
- **(c)** "Kraken can be run on Linux or Mac OS X (both x64 and ARM)"; Python 3.10–3.13. https://github.com/mittagessen/kraken **[O]** Speed: in the independent olmOCR-Bench run, segmentation took 85.5% of the time. https://github.com/davanstrien/ocr-bench **[O]** Apple Silicon figure: not found.
- **(d)** "Fully trainable layout analysis, reading order, and character recognition"; "ALTO, PageXML, abbyyXML, and hOCR output"; "Word bounding boxes and character cuts". README **[O]** Each recognised line record carries `cuts` (a polygon per code point), `confidences` (a float per code point) and optionally the raw `logits`. https://github.com/mittagessen/kraken/blob/main/kraken/containers.py **[O]** No Markdown, no tables, no footnote labels out of the box.
- **Models.**
  - Release 7.1 (2026-08-05) added "a new recognition architecture based on PP-OCRv6 with pretrained multilingual base models (tiny / small / medium)", with "hyperparameters and training setup … optimized for historical material"; a later release "Updated the default kraken ocr model to medium.safetensors (multilingual PP-OCRv6 medium)". https://github.com/mittagessen/kraken/releases.atom **[O]**
  - That default, multilingual **PP-OCRv6 medium for Kraken** — Zenodo 10.5281/zenodo.21788409, published 2026-08-04, Apache-2.0, about 15.92M parameters, 63.8 MB, 44 languages in 10 scripts, training weighted toward English, French, German, **Latin**, Dutch and Middle French; 3.91% character error in-domain; "Transcription conventions are inconsistent across the source datasets". https://doi.org/10.5281/zenodo.21788409 **[O]**
  - **CATMuS-Print (Large)** — Zenodo 10.5281/zenodo.10592716, version 2024-01-30, **CC BY 4.0**, 22.9 MB. Trained on French, Spanish, German, English, Corsican, Catalan, **Latin**, Italian prints "from the first prints of the 16th c. to digital documents of the 21st century". Transcription rule: "no ligature (except those that still exist), no allographetic variants (**except the long s**), and preservation of the historical use of some letters (u/v, i/j). Abbreviations are not resolved." Output is NFKD-normalised. https://zenodo.org/api/records/10592716 **[O]** No newer version found. The Kraken README still calls it "the default model for printed French text". **[O]**
- **(e)** Kraken 7.3 + PP-OCRv6 medium on olmOCR-Bench (independent): 36.8% overall — it outputs plain text with no tables or maths; old scans 24.1%; long tiny text 74.4%; multi-column 57.9%. https://github.com/davanstrien/ocr-bench **[O]**
- **(f)** Built for historical material ("optimized for historical and non-Latin script material" **[O]**). CATMuS-Print is the only model in this report that **documents** preserving long s. A benchmark of it on English 18th-century books: not found.

### 6.3 Calamari

- **(a)** `calamari-ocr` 2.3.1, 2024-11-12. https://pypi.org/pypi/calamari-ocr/json **[O]**
- **(b)** GNU General Public License v3 ("GNU GENERAL PUBLIC LICENSE Version 3, 29 June 2007"). https://github.com/Calamari-OCR/calamari/blob/master/LICENSE **[O]** GPL-3 would constrain how Rebind is licensed if linked.
- **(c)** TensorFlow-based; Apple Silicon support: not found.
- **(d)** Line recogniser only ("OCR Engine based on OCRopy and Kraken"); needs another tool for layout. https://github.com/Calamari-OCR/calamari **[O]** Confidence output: not checked.
- **(e)** Not found on any 2026 board.
- **(f)** Has historical pretrained models (calamari_models release 2.1 **[O]** README), but no release in two years. Not a candidate.

### 6.4 docTR (Mindee)

- **(a)** `python-doctr` 1.2.0, 2026-11-24. https://pypi.org/pypi/python-doctr/json **[O]**
- **(b)** Apache 2.0. https://github.com/mindee/doctr **[O]**
- **(c)** PyTorch; Apple Silicon/MPS: not checked.
- **(d)** Two stages, word detection then word recognition; returns `Document → Page → Block → Line → Word` with word geometry and confidence; exports JSON and Markdown; newer releases add layout regions, tables and formulas. **[O]** README.
- **(e)** Not found on the 2026 boards.
- **(f)** Vocabularies are modern; long s and historical print: not found. Not a candidate for the first test round.

### 6.5 EasyOCR

- **(a)** 1.7.2, 2024-09-24 — no release in over two years. https://github.com/JaidedAI/EasyOCR **[O]**
- **(b)** Apache 2.0. **[O]**
- **(c)** PyTorch; MPS: not checked.
- **(d)** "a list format, each item represents a bounding box, the text detected and confident level". **[O]** Line/word-fragment boxes; no layout.
- **(e)** / **(f)** Not found. Stale; not a candidate.

### 6.6 RapidOCR and PP-OCRv5 / PP-OCRv6

- **(a)** `rapidocr` 3.10.1, 2026-12-08. https://pypi.org/pypi/rapidocr/json **[O]** PP-OCRv6 was released 2026-06-11 with PaddleOCR 3.7.0 in tiny (1.5M), small (7.7M) and medium (34.5M) sizes, 50 languages of which 46 Latin-script, "+5.1%" recognition over PP-OCRv5 (self-reported; arXiv 2606.13108): **[S]**. Note the PaddleOCR "medium" size (34.5M **[S]**) differs from the Kraken model of the same name (15.92M **[O]**); I did not reconcile them — they may count different components.
- **(b)** RapidOCR code Apache 2.0; converted model files follow their upstream terms, listed in a `MODEL_LICENSES.md` I did not open. https://github.com/RapidAI/RapidOCR **[O]** PaddleOCR Apache 2.0. **[O]**
- **(c)** ONNX Runtime on CPU by default; other engines: onnxruntime-gpu, tensorrt, paddle, openvino, pytorch, mnn. **[O]** Speed (Datalab's x86 run): PP-OCRv6 small text models 0.65 pages per second on 4 cores. **[O]**
- **(d)** Line boxes with text and a score; word-level output: not checked.
- **(e)** OmniParseBench text family 35.8 for PP-OCRv6 small via RapidOCR (Indra's run **[O]**).
- **(f)** Long s and historical print: not found.

---

## 7. Apple Vision

- **(a)** Ships with the OS. On this Mac (macOS 27.3.1): `VNRecognizeTextRequest` revision 3; the newer Swift `RecognizeTextRequest` (macOS 15+) and `RecognizeDocumentsRequest` (macOS 26.0+). **[L]** and https://developer.apple.com/documentation/vision/recognizedocumentsrequest **[O]**
- **(b)** Proprietary system framework; free to call on Apple hardware; cannot be moved to a rented Linux GPU. The wrapper `ocrmac` 1.0.1 (2026-01-08) is MIT. https://github.com/straussmaximilian/ocrmac **[O]**
- **(c)** Native, uses the Neural Engine/GPU. About 207 ms per image in accurate mode on an M3 Max (ocrmac's README **[O]**).
- **Languages, queried locally [L]:** accurate mode supports 33: en-US, fr-FR, it-IT, de-DE, es-ES, pt-BR, zh-Hans, zh-Hant, yue-Hans, yue-Hant, ko-KR, ja-JP, ru-RU, uk-UA, th-TH, vi-VT, ar-SA, ars-SA, tr-TR, id-ID, cs-CZ, da-DK, nl-NL, no-NO, nn-NO, nb-NO, ms-MY, pl-PL, ro-RO, sv-SE, fi-FI, hi-IN, mr-IN. Fast mode: 6. `RecognizeDocumentsRequest` reports the same 33. **Latin is not among them.**
- **(d)** `RecognizeDocumentsRequest` returns a document with containers holding text (`lines`, `words`, `transcript`, `boundingRegion(for:)`), paragraphs, tables, lists and a title. Recognised text has `string`, `confidence` and `boundingBox(for:)`; Apple notes "Bounding boxes aren't always an exact fit". `usesLanguageCorrection` can be turned off, which "returns the raw recognition results"; there is a `customWords` list. https://developer.apple.com/documentation/vision/recognizedocumentsrequest , https://developer.apple.com/documentation/vision/recognizetextrequest **[O]** Through `ocrmac`: (text, confidence, box) per line; `framework="livetext"` gives token-level output but confidence is always 1. **[O]** No footnote or header labels.
- **(e)** Benchmarks: not found on any board.
- **(f)** Quality on historical print, long s, Latin: **not found** — one targeted search returned nothing. With language correction on, it is a dictionary-driven corrector and so a rewording risk; Rebind should test with it off.

---

## 8. Comparison table

"Best benchmark number" is the most relevant public figure, with who reported it. OB = olmOCR-Bench overall (old scans in brackets); ODB = OmniDocBench v1.6 official board.

| Model / engine | Size | Code licence | Weights licence | Apple Silicon | Word boxes | Confidence | Best benchmark number |
|---|---|---|---|---|---|---|---|
| PaddleOCR-VL-1.8 | 0.96B, 1.92 GB | Apache-2.0 | Apache-2.0 | MLX-VLM (official tutorial), official GGUF | No (block boxes) | Layout boxes only | ODB 97.43 official; CHAOS 31.41 self |
| DT-OCR-1.0 | 0.85B, 1.73 GB | not checked | Apache-2.0 | community GGUF, MLX | No | No | ODB 97.74 official |
| TeleOCR | 1.4B, 2.83 GB | not checked | Apache-2.0 | community GGUF, MLX | No | No | ODB 96.91 official |
| OXR-1.0 | 1.5B, 3.16 GB | OXR licence | OXR Open Source License ($2M cap, attribution) | community MLX | No | No | OB 87.84 self; ODB 97.03 |
| MiniCPM-OCR 1.0 | 1.3B | Apache-2.0 | Apache-2.0 | llama.cpp, Ollama, official GGUF | No | No | ODB 96.44; CHAOS 30.83 |
| GLM-OCR | 1.3B | MIT | MIT | Ollama, community MLX | No | No | ODB 95.22 |
| Granite Docling V2 2B | 2.2B, 5.37 GB (MLX 3.21 GB) | MIT (Docling) | Apache-2.0 | **official MLX weights** | No (element boxes) | No | 95.8 pooled content, self |
| Granite Docling V2 500M | 0.58B, 1.15 GB | MIT (Docling) | Apache-2.0 | MLX | No | No | 94.0 pooled content, self |
| LightOnOCR-3 (4B / 1B / 0.8B) | 9.08 / 2.01 / 1.71 GB | Apache-2.0 | Apache-2.0 | PyTorch MPS (1B card), community GGUF | No (block boxes in grounding mode) | No | OB 86.3 (52.5) / 84.5 (48.3) / 85.5 (48.7) self |
| Chandra OCR 2 | 5.3B, 10.59 GB | Apache-2.0 | modified OpenRAIL-M, $2M cap, no-compete, output share-alike | none official; community GGUF | No | No | OB 85.8 (51.1) self; Latin 73.8% self |
| Surya OCR 2.5 (Marker `vllm`) | 0.69B, 1.38 GB | Apache-2.0 | modified OpenRAIL-M, $5M cap, no-compete, output share-alike | llama.cpp Metal (auto), MLX (experimental) | No (block boxes) | **Per block** | OB 83.7 (44.3) self; 0.19 pages/s on M4 Max |
| Indra OCR (Marker `fast`) | ~114 MB | Apache-2.0 | modified OpenRAIL-M, $5M (tiny: Apache-2.0) | ONNX Runtime CPU | **Yes** (`--words`) | **Per line** | OB old scans 20.0 self |
| dots.mocr | 3.0B, 6.09 GB | MIT | MIT (tag) | community GGUF | No (block boxes) | No | OB 83.9 (48.2) self |
| olmOCR-2-7B | 8.3B, 16.6 GB | Apache-2.0 | Apache-2.0 | community MLX 8-bit 9.46 GB | No | No | OB 82.4 (47.7) in-house |
| DeepSeek-OCR 2 | 3.4B, 6.78 GB | Apache-2.0 | Apache-2.0 | community GGUF/MLX | No | No | ODB 90.25; OB 76.3 |
| MinerU 4.5 + MinerU2.5-Pro | 1.16B, 2.31 GB | MinerU Open Source License | Apache-2.0 (tag) | Torch MPS + llama.cpp Metal (official) | not verified | not verified | ODB 95.75 official |
| Nanonets-OCR2-3B | 3.75B, 7.5 GB | — | **none stated** | Ollama Modelfile | No | No | OB 69.5 (40.9) in-house |
| OvisOCR3 | 0.85B | — | Apache-2.0 | not checked | **Yes** (spotting prompt) | No | ODB 96.69; CHAOS 5.56 |
| GOT-OCR 2.0 | 0.72B, 1.43 GB | Apache-2.0 | Apache-2.0 | community MLX | No | No | OB 48.3 (22.1), not re-verified |
| Tesseract 5.5.6 | ~15 MB per language | Apache-2.0 | Apache-2.0 | native CPU | **Yes** | **Per word and per character** | OB old scans 18.4 (v4, vendor) |
| Kraken 7.3 (PP-OCRv6 medium / CATMuS-Print) | 63.8 MB / 22.9 MB | Apache-2.0 | Apache-2.0 / CC BY 4.0 | native (ARM supported) | **Yes** | **Per character** | OB 36.8 (24.1) independent |
| Calamari 2.3.1 | small | GPL-3 | per model | not found | lines only | not checked | not found |
| docTR 1.2.0 | small | Apache-2.0 | Apache-2.0 | PyTorch | **Yes** | **Per word** | not found |
| EasyOCR 1.7.2 | small | Apache-2.0 | Apache-2.0 | PyTorch | fragments | Yes | not found |
| RapidOCR 3.10.1 / PP-OCRv6 | 1.5M–34.5M | Apache-2.0 | per model file | ONNX Runtime CPU | lines (words not checked) | Per line | OmniParseBench text 35.8 (vendor) |
| Apple Vision | system | proprietary | proprietary | native | **Yes** | **Yes** | not found |

Sources for each cell are the per-engine sections above.

---

## 9. Shortlist: what I would test on old book scans on this Mac

The test should pair one or two generative models (for structure, reading order, footnotes) with non-generative engines (as independent witnesses whose disagreements flag possible rewording). Six to run:

1. **PaddleOCR-VL-1.8.** Apache-2.0 for code and weights; 1.9 GB; official MLX-VLM route verified by Baidu on an M4; best measured faithfulness of any specialised OCR model (CHAOS 31.41, self-reported); reads one block at a time with a 512-token cap, which bounds repetition loops; labels footnotes. To check: turn off the default that drops footnotes from Markdown; confirm 1.8 runs under the MLX route (docs name 1.6); it has no public number on old scans at all.
2. **Granite Docling V2 2B** (and the 500M for speed). Apache-2.0; official MLX weights at about 3 GB; greedy decoding; a structured output with footnotes, headers, footers and inline superscripts that maps well onto EPUB. To check: everything about old print — there is no evidence either way, Latin is not a listed language, and its accuracy figures are IBM's own on a partly private pool.
3. **LightOnOCR-3-1B** (or 0.8B). Apache-2.0; about 2 GB; best "old scans" score among open models that fit in 24 GB; MPS path. To check: force temperature 0 (the card recommends 0.2); watch for repetition loops, which its predecessor showed.
4. **Surya OCR 2.5 through Marker 2.2.1 `vllm` mode.** Already installed; the only VLM that reports a confidence per block; runs under llama.cpp with Metal. Use it as the incumbent baseline — with eyes open about the licence (§5.1), the roughly 5 s per page on a faster Mac, and Latin at 62.6%. Run Marker `fast` once too, to confirm the authors' own warning that it reads degraded scans poorly.
5. **Tesseract 5.5.6 with `script/Latin`** (compare against `eng` and `eng+lat` to show the ſ/æ/œ loss, and try `enm` on long-s pages). Apache-2.0; cannot reword; gives word boxes with per-word and per-character confidence in hOCR. Its job is witness and alignment source, not the primary text.
6. **Kraken 7.3 with CATMuS-Print (Large) and with the default PP-OCRv6 medium.** Apache-2.0 code; CATMuS-Print is CC BY 4.0 and is the one model that documents keeping long s and has Latin and English prints from the 16th century on in its training; per-character confidences and positions. To check: its page segmentation on two-column pages with footnotes, and that CATMuS output is NFKD-normalised (needs recomposing).

Nearly free to add: **Apple Vision via `ocrmac`** with language correction off — fast, word boxes and confidences, a third independent witness for English; no Latin.

Next in line if any of the above disappoints: **MiniCPM-OCR 1.0** (Apache-2.0, official GGUF, CHAOS 30.83) and **Chandra OCR 2** (best published Latin and old-scans numbers after LightOn, but 10.6 GB, no official Mac route, and the tighter $2M licence).

Deliberately left out: olmOCR-2 (16.6 GB, superseded), DeepSeek-OCR 2 (admitted repetition, low faithfulness), OvisOCR3 and its derivatives (worst faithfulness), Nanonets-OCR2-3B (no licence), the OXR family (licence terms), GOT-OCR, EasyOCR, Calamari (stale; GPL).

---

## 10. What I could not verify

- **No ground-truth benchmark** of any 2026 VLM OCR model on long-s English print, 18th–19th-century typeset books, or Latin passages inside English books. The nearest evidence is §3.
- **Apple Silicon speed** for every model except Surya 2.5 (M4 Max), Granite Docling 258M (M3 Max, promotional), ocrmac (M3 Max) and MiniCPM-OCR (snippet). Nothing measured on an M4 Pro with 24 GB.
- **PaddleOCR-VL-1.8 under MLX**: the Apple Silicon tutorial names 1.6. Also its release date (card says 2026-12-03; repository created 2026-08-31) and the leftover TODO comments in its card.
- **OmniDocBench**: which rows are maintainer-reproduced; whether the table is v1.6 or the v1.7 mentioned in the changelog.
- **olmOCR-Bench community list**: every row is unverified; the top entry has no source link.
- **CHAOS-Bench** numbers come from one paper by an interested party; no scores exist for Chandra, Surya, LightOnOCR, Granite Docling, dots.mocr or olmOCR.
- **Datalab licence**: how Datalab interprets the output share-alike and no-compete clauses in practice. My reading in §5.1 is not legal advice.
- **Indra's bundled language models**: whether they bias output toward dictionary words.
- **Tesseract**: I read the training character lists, not the shipped models; UB Mannheim historical models and `tesstrain` were snippets only.
- **Apple Vision** accuracy on historical print: not found.
- **Nanonets**: licence of OCR2-3B (none stated); whether OCR-3 has open weights; its conflicting 87.4 / 93.1 olmOCR-Bench figures.
- **MinerU 4.5**: JSON field detail, footnote handling, model sizes per tier, Mac speed.
- **Docling**: default OCR engine; licences of its bundled models.
- **CHURRO** (historical-document VLM): licence, size, whether maintained.
- **Qwen4 / Qwen3.8 / Gemma 4** cards and licence texts: only the repository listings were read.
- **docTR, EasyOCR, Calamari, RapidOCR**: MPS support, word-level output detail and model licence files not checked.
- **A practitioner article** "I Spent 2026 Evaluating 39 OCR Engines on 6 Tasks" (towardsdatascience.com) returned HTTP 403; its snippet claims general models fail 0.8% of text page-runs and OCR models 4.4%. **[S]**
- **Issue trackers**: unauthenticated GitHub API access was rate-limited, so I did not search issue lists for hallucination or dropped-line reports per model; the web searches I ran for PaddleOCR-VL and olmOCR found none.

## 11. Contradictions recorded

| Claim A | Claim B | Status |
|---|---|---|
| PaddleOCR-VL-1.8 tops OmniDocBench v1.6 at 97.43 | TeleOCR is first | Both true at different dates; neither true today (§2.1) |
| PaddleOCR-VL-1.8 = 97.44 (own card) | 97.43 (official board) | Rounding or re-run; both given |
| TeleOCR = 96.87 (own card) | 96.91 (official board) | Both given |
| DT-OCR-1.0 = 97.83 (own card) | 97.74 (official board) | Both given |
| PaddleOCR-VL-1.8 released 2026-12-03 (card) | repository created 2026-08-31 (API) | Unresolved |
| OmniDocBench "updated from v1.6 to v1.7" (changelog) | table captioned "v1.6_full" | Unresolved |
| Surya OCR 2 old scans 43.2 (Datalab) | 41.8 (LightOn) | Both given |
| olmOCR v0.4.0 old scans 47.7 (GitHub README) | 48.3 (olmOCR-2 model card) | Different runs; both given |
| LightOnOCR-3-4B 86.3 on olmOCR-Bench (LightOn) | 76.3 OmniDocBench-1.6 content, 82.9 OmniParseBench (IBM, Datalab) | Different benchmarks; vendor tables favour their own model |
| Chandra 2 at 1.44 pages/s on H100 (Datalab) | 1.8 (IBM) | Both given |
| Nanonets OCR-3 olmOCR-Bench 87.4 | 93.1 | Both snippets; unverified |
| PP-OCRv6 medium 34.5M parameters (PaddleOCR, snippet) | 15.92M (Kraken's Zenodo model) | Possibly different components; unresolved |
| Indra "12M" parameters (Marker table) | 1,250,566 (Hugging Face API) | Unresolved |
