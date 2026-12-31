# 03 — Faithfulness of VLM OCR on historical print, how to detect unfaithful output, and whether LLM post-correction helps

Research slice for Rebind. Written 31 December 2026.

**How to read the source markers.** Every factual line ends with its source URL, a publication date and one of:

- **OPENED-FULL** — I downloaded the paper or page and read all of it.
- **OPENED-PART** — I downloaded it and read the abstract, the result tables and the sections I searched for; I did not read every page.
- **OPENED-FETCH** — an HTML page read through a fetch tool that returns a summarised rendering; quotes are as the tool returned them.
- **SNIPPET** — seen only in a search-result snippet or in another paper's citation; not opened.
- **OWN CHECK** — something I measured myself on public Internet Archive files on 31 Dec 2026; not a published result.

Lines marked **Reasoning** are my inference and have no source.

**Scope warning that applies to the whole report.** I found no study that measures VLM OCR faithfulness on 19th-century English printed books with footnotes and Latin passages. The nearest evidence is: 18th-century English books at line level (fine-tuned models only), Greek and Arabic printed editions, 19th-century English newspapers, German city directories, Russian 18th-century books, and a mixed 155-corpus benchmark. Each line below says which.

---

## A. The three papers

### A1. Gardella et al. — "When Low CER is Not Enough: An Analysis of Hallucinations in Vision-Language OCR Systems on Historical Uruguayan Documents"

Authors as printed: Marina Gardella, Camilo Mariño, Diego Belzarena, Ignacio Ramírez, Gregory Randall, Jean-Michel Morel. arXiv:2607.24077v3, 17 Sep 2026. 18 pages. https://arxiv.org/abs/2607.24077 — OPENED-FULL.

**What was tested**

- Dataset: "Berrutti", 175 public page images, binary microfilm scans of Uruguayan dictatorship-era records (1973–1985). The material is **typewritten Spanish with handwritten annotations. It is not books and not 19th-century print.** (https://arxiv.org/abs/2607.24077, 17 Sep 2026, OPENED-FULL)
- 18 systems, all run locally: classical PP-OCRv5, EasyOCR, DocTR, Tesseract; OCR-specialised VLMs Surya-OCR, Hunyuan-OCR, MinerU2.5-Pro, Chandra-OCR 2, GLM-OCR, Qianfan-OCR, Dots-MOCR, Dots-OCR, PaddleOCR-VL 1.5, DeepSeek-OCR2; general VLMs Qwen 3.6, Gemma 4, MiniCPM-V 4.5. No commercial API models. (same source, OPENED-FULL)
- The prompt told models to preserve spelling, not to correct or expand, not to invent, and to write `[ilegible]` for unreadable text. Models still produced plausible text on unreadable regions instead of the marker. (same source, OPENED-FULL)

**Key numbers (Table 1, Berrutti; mean CER / median CER / mean WER / median WER, %)**

| System | mean CER | median CER | mean WER | median WER |
|---|---|---|---|---|
| Qwen 3.6 (reasoning) | 11.17 | 1.72 | 15.12 | 5.01 |
| Qwen 3.6 | 9.19 | 2.01 | 18.58 | 5.54 |
| Gemma 4 | 10.06 | 3.27 | 24.29 | 9.40 |
| Surya-OCR | 8.87 | 4.00 | 19.13 | 11.38 |
| MinerU2.5-Pro | 9.38 | 4.19 | 18.78 | 11.82 |
| Qianfan-OCR | 23.75 | 4.45 | 37.69 | 12.77 |
| DocTR (classical) | 10.23 | 5.74 | 31.43 | 25.15 |
| DeepSeek-OCR2 | 22.45 | 6.20 | 43.65 | 16.14 |
| PP-OCRv5 (classical) | 10.87 | 8.18 | 27.33 | 22.42 |
| Tesseract | 20.92 | 11.86 | 41.21 | 29.63 |
| EasyOCR | 25.41 | 20.70 | 59.47 | 62.28 |

(https://arxiv.org/abs/2607.24077, 17 Sep 2026, OPENED-FULL. Other rows: Hunyuan 12.46/4.07/27.57/13.80; Chandra-OCR 2 13.19/4.38/22.86/10.45; GLM-OCR 10.68/4.43/21.60/12.43; Dots-MOCR 10.36/4.50/22.33/12.50; MiniCPM-V 4.5 9.26/5.24/17.79/14.43; Dots-OCR 19.82/5.54/27.87/14.21; PaddleOCR-VL 1.5 12.06/5.97/21.17/14.80.)

- The gap between mean and median is the finding: the best VLM has a median CER of 1.72% and a mean of 11.17%, because a few pages fail badly. (same source, OPENED-FULL)

**Failure modes named**

1. **Incomplete transcription.** The model omits the beginning, the **end**, or the middle of a page; or generation collapses into a repetition loop, often set off by long runs of dots or punctuation. (same source, OPENED-FULL) — This is the published match for Rebind's "last line dropped" failure.
2. **Orthographic normalisation.** Source misspellings are silently corrected, and inconsistently: the same model corrects "avejas" and keeps "permamentes". DocTR does not correct. Surya resolves ambiguous shapes toward English words on Spanish text. (same source, OPENED-FULL)
3. **Spurious additions.** Plausible text appears on blank or degraded regions. Different models invent different words for the same region, which the authors read as a language prior at work. Extra names are inserted into clearly legible name lists. (same source, OPENED-FULL)
4. **Semantic substitutions.** A name, date or number is replaced by another of the same type. These occur in **clearly legible** regions and barely move CER. (same source, OPENED-FULL)

**Mitigation and detection recommended**

- Evaluate on targets that matter (entities, dates, identifiers), not only CER. (same source, OPENED-FULL)
- Explore model uncertainty and token probabilities; the paper does not test this. (same source, OPENED-FULL)
- "Classical OCR pipelines and VLM-based systems may fail in different places", leaving "room for improvement by combining the output of several OCRs in one hybrid system". The authors say this needs confirmation; they did not build it. (same source, OPENED-FULL)
- The paper states there is no standard methodology for detecting OCR hallucinations. (same source, OPENED-FULL)

### A2. Karamolegkou et al. — "Reading or Guessing? Visual Grounding Failures of Vision-Language Models for OCR in Ancient Greek and Arabic Editions"

Authors as printed: Antonia Karamolegkou, Nicolas Angleraud, Benoît Sagot, Thibault Clérice (Inria Paris). arXiv:2605.27750v2, 7 Sep 2026; the v1 title ended "…in Ancient Greek Editions". 17 pages. https://arxiv.org/abs/2605.27750 — OPENED-FULL.

**What was tested**

- 90 Greek pages (1,966 lines) from 30 printed scholarly editions, 16th–20th century; 140 Arabic pages (3,197 line crops) from 15 printed books, 19th–20th century. **Printed scholarly editions, which is close to Rebind's material in kind, but Greek and Arabic, not English or Latin.** (https://arxiv.org/abs/2605.27750, 7 Sep 2026, OPENED-FULL)
- Classical: Tesseract v5, Kraken v5 with in-domain models. VLMs: LightOnOCR-1B, DeepSeek-OCR, Qwen3-VL-2B, olmOCR-2-7B, Qwen3-VL-8B, greedy decoding. No commercial API models. (same source, OPENED-FULL)

**Key numbers**

- Median CER / WER % (Table 1), Greek | Arabic: Tesseract 7.5/23.7 | 24.6/77.8; **Kraken 4.1/11.7 | 3.1/18.2**; LightOnOCR 4.1/17.8 | 15.4/57.1; DeepSeek-OCR 6.7/26.2 | 20.8/66.7; Qwen3-VL-2B 8.0/34.0 | 17.6/60.0; olmOCR-2-7B 6.4/26.3 | 10.5/43.8; Qwen3-VL-8B 5.1/22.3 | 11.3/44.4. An in-domain classical recogniser matched or beat every VLM. (same source, OPENED-FULL)
- Lines transcribed exactly right, Greek (Table 11): Kraken 53.4%, LightOnOCR 27.3%, Tesseract 21.2%, Qwen3-VL-8B 17.2%, DeepSeek 14.5%, olmOCR-2 11.8%, Qwen3-VL-2B 6.2%. VLM errors are spread thinly over nearly every line. (same source, OPENED-FULL)
- Share of misread words that are themselves real words (Table 9): VLMs pooled 27.2% Greek / 44.5% Arabic; Kraken 17.1% / 21.9%; Tesseract 21.2% / 34.3% (odds ratios 1.38–2.85, p < .001). (same source, OPENED-FULL)
- Perturbation test (Table 2): when characters in the image are altered so the correct reading is no longer a real word, median CER rises +6.05/+5.65 points (Tesseract, Greek/Arabic), +2.79/+2.53 (Kraken), and +12.61 to +42.45 (VLMs, Greek), +10.55 to +26.24 (VLMs, Arabic). The least-affected VLM is hit harder than the most-affected classical engine. (same source, OPENED-FULL)

**Failure modes named**

- VLM-only failures (Table 10): repetition collapse (1.1% of olmOCR-2 Greek pages; 0.1–1.5% of Arabic lines), markup emitted instead of text (LightOnOCR on 6.7% of Greek pages), Latin-script output on Arabic lines. None of these occur in Kraken or Tesseract. LightOnOCR's 49 looping Arabic lines average 6,894% CER. (same source, OPENED-FULL)
- Lexical substitution: a visually close real word replaces the printed one. (same source, OPENED-FULL)
- Reading order: the Greek perturbation analysis was restricted to single-column pages "since two-column layouts introduce reading-order errors". (same source, OPENED-FULL)

**Mitigation tested, and what failed**

- Length-based abstention (reject outputs of implausible length) **improved no median**. (Tables 3, 14, 15; same source, OPENED-FULL)
- Decoding-time grounding methods (VCD, M3ID) helped in one script and hurt in the other. (same source, OPENED-FULL)
- **Text-only LLM post-correction** (Qwen3-VL-8B, 3-shot) significantly improved 4 of 7 Greek systems (best: Tesseract, −0.90 points) and **significantly degraded 6 of 7 Arabic systems** (Kraken +4.50 points; 2,298 of 3,197 lines made worse). (same source, OPENED-FULL)
- Recommendations: evaluate per collection, track provenance, keep human review; an in-domain recogniser can be both more accurate and free of open-ended failures. (same source, OPENED-FULL)

### A3. Lee et al. — "Do VLMs Read or Rewrite?"

Authors as printed: Gwang Gook Lee, Jay Mohta, Kenan E. Ak, Dimitrios Dimitriadis, Yan Xu (Amazon). 5 pages. **No venue or date is printed on the PDF**; its file metadata gives a creation date of 17 Apr 2026. https://cdn.amazon.science/22/c4/5f90abc14ef6b4518ad3e1025112/scipub-approval152129-46367935-do-vlms-read-or-rewrite.pdf — OPENED-FULL.

A longer version exists: "Do VLMs Read or Rewrite? On Transcription Faithfulness in Vision-Language Models", same five authors in the order Lee, Ak, Mohta, Xu, Dimitriadis, arXiv:2607.21617v2, 2 Sep 2026. https://arxiv.org/abs/2607.21617 — OPENED-PART (pages 1–8).

**What was tested**

- Short version: 1,706 documents from READoc (891 arXiv, 815 GitHub). **Modern English, born-digital PDFs with synthetic perturbations. Not historical.** Words in the rendered page were replaced with random strings, scrambled letters, or visually similar characters, and the test asks whether the model reports what is printed or "restores" the original word. (Amazon PDF, c. Apr 2026, OPENED-FULL)
- Long version: "FaithC4", 1,455 single-page documents (500 English, 500 Chinese, 455 Korean), about 5% of characters perturbed, 15 systems including GPT-5.4-mini, Gemini-3-Flash, Gemini-2.5-Flash, olmOCR-2-7B, DeepSeek-OCR-2, MinerU2.5-Pro, PaddleOCR-VL-1.5, LightOnOCR-2-1B, Tesseract and docTR. (https://arxiv.org/abs/2607.21617, 2 Sep 2026, OPENED-PART)

**Key numbers**

- Short version, F1 change on arXiv pages under random / scramble / visual perturbation: Qwen3-VL-4B −9.88/−11.38/−14.18; Qwen3-VL-235B −1.91/−6.48/−12.44; DeepSeek-OCR-v2 −4.71/−8.71/−8.49; MinerU2.5 −2.20/−3.15/−7.64; PaddleOCR-VL-1.5 +0.39/−0.37/−2.90; GLM-OCR +0.52/+0.23/−1.63; **Tesseract −0.82/+0.35/−0.18**. (Amazon PDF, OPENED-FULL)
- Short version, Table 5: of the perturbed words a model got wrong, the share it "restored" to the original dictionary word was 37–71% for VLMs under visual perturbation (80.16% for Qwen3-VL-235B on arXiv), 18–54% under scrambling, under 4% for random strings. Tesseract: 0.00% under scrambling, 14.72% under visual perturbation. (Amazon PDF, OPENED-FULL)
- Long version, share of scrambled words rewritten back to the real word (Table 5, FaithC4 English): **Tesseract 0.00%, docTR 0.00%, Gemini-3-Flash 0.00%**, Gemini-2.5-Flash 1.65%, PaddleOCR-VL 7.87%, DeepSeek-OCR-2 13.52%, MinerU 16.16%, GPT-5.4-mini 23.99%, Qwen3.5 27.35%, Gemma4-E4B 30.25%, Qwen3-VL 31.33%, InternVL 46.37%, LightOnOCR 53.69%, **olmOCR-2-7B 58.63%**. (https://arxiv.org/abs/2607.21617, 2 Sep 2026, OPENED-PART)
- Long version: English WER rises by up to +6.90 points for general VLMs, 0.1–3.4 points for OCR-specialised VLMs, under 0.8 points for classical engines. Errors on the *untouched* neighbouring words rise up to 7.3× (Qwen3-VL-4B) against 1.2–2.7× for classical engines. Short words (4–6 characters) are the ones rewritten; almost none above 7–8 characters. (same source, OPENED-PART)

**Failure mode named and mitigation**

- "Rewriting": the model outputs the word its language prior expects instead of the printed one. Probing shows the model attends *more* to the perturbed word and still rewrites it. (https://arxiv.org/abs/2607.21617, OPENED-PART)
- Conclusion of the short paper: "traditional pipeline systems or carefully selected OCR-specialized VLMs remain the safest choice" for literal transcription. No detection method is proposed; mitigation is left to future work. (Amazon PDF, OPENED-FULL)

**What the three papers have in common.** All three find that VLMs win or tie on aggregate error rate and lose on faithfulness: their errors are fluent real words, concentrated where a language prior can override the image, and include unbounded failures (loops, omissions) that classical engines do not produce. None of the three tested 19th-century English books. Only A1 proposes combining a classical engine with a VLM, and it did not test the idea.

---

## B. Other evidence on historical printed material, 2023–2026

### B1. Closest to Rebind's material: 18th-century English books

- Vesalainen, Mäkelä, Ruotsalainen, Tolonen, "Error Patterns in Historical OCR: A Comparative Analysis of TrOCR and a Vision–Language Model", arXiv:2602.14524v1, 16 Feb 2026. https://arxiv.org/abs/2602.14524 — OPENED-FULL.
- Material: 18th-century English printed books, about 200 pages / 10,000 lines, from ECCO (binarised) and **Internet Archive** greyscale and colour scans. Ground truth is diplomatic: long s and ligatures are kept. **Line level only; both models were fine-tuned on about 195,000 lines. This says nothing about zero-shot page-level reading.** (same source, OPENED-FULL)
- CER / WER %: fine-tuned Qwen2.5-VL-7B 0.5986 / 2.4771; fine-tuned TrOCR-large 1.0517 / 3.8909. On colour scans 0.50 vs 0.82 CER; on black-and-white 0.77 vs 1.46. (same source, OPENED-FULL)
- 82.0% of Qwen's errors and 77.5% of TrOCR's are within edit distance 1–2. (same source, OPENED-FULL)
- Qwen's characteristic errors are real-word substitutions ("tarded" → "seemed", "rigorously" → "merely", "Groans" → "Gentleman") and **modernisation**: "Antient" → "Ancient", "imploy" → "employ", "phænomena" → "phaenomena", "Cæsar" → "Caesar". TrOCR's errors are glyph-shaped (long s read as "T": "Tuturity") and cascade along a line. (same source, OPENED-FULL)
- The authors note that many VLM errors are valid dictionary words, so a spell-check or lexicon filter cannot find them. (same source, OPENED-FULL)

### B2. Broad benchmark including English and Latin print

- Semnani, Zhang, He, Tekgürler, Lam, "CHURRO", arXiv:2509.19768v1, 24 Sep 2025 (EMNLP 2025). https://arxiv.org/abs/2509.19768 — OPENED-PART.
- CHURRO-DS: 155 corpora, 99,491 pages, 22 centuries, 46 language clusters; diplomatic standard; metric is normalised Levenshtein similarity (higher is better, 100 = perfect). **Mixed document types; I did not check which corpora make up the English and Latin printed subsets.** (same source, OPENED-PART)
- Printed, all languages: CHURRO (fine-tuned 3B model) 82.3; Gemini 2.5 Pro 80.9; Gemini 2.5 Flash 73.7; GPT-4.1 Mini 73.1; Azure OCR 71.9; Claude Sonnet 3.7 70.2; olmOCR 69.8; Claude Opus 4.1 66.6; Mistral OCR 64.0; GPT-5 60.7; GPT-4o 56.3. (same source, OPENED-PART)
- **English printed:** Gemini 2.5 Pro 93.3; CHURRO 91.0; RolmOCR 88.4; Azure OCR 86.1; Mistral OCR 79.3. **Latin printed:** CHURRO 92.0; Gemini 2.5 Pro 87.5; Qwen2.5-VL-72B 85.3; Claude Sonnet 3.7 85.0; Claude Opus 4.1 84.1; Azure OCR 82.6; Mistral OCR 79.8. (same source, OPENED-PART)
- **A classical-plus-LLM hybrid did worse than either part:** "Azure OCR + Gemini 2.5 Pro" scored 52.6 on printed, against 71.9 and 80.9 alone. On English printed the hybrid scored 63.9 against 86.1 for Azure OCR alone; on Latin printed 73.2 against 82.6. An oracle that picks the best system per page would reach 88.9. (Table 1, same source, OPENED-PART)
- Error analysis on 50 samples: 42% of zero-shot Qwen2.5-VL-3B outputs had major reading-order errors (16% for fine-tuned CHURRO), **column ordering being the most common**; 36% had major hallucinations (0 for CHURRO). The gold annotations themselves omitted text in 2 of 50 samples. (same source, OPENED-PART)

- Boillet, Tarride, Kermorvant, "METATR: A Multilingual, Evolving Benchmark for Automatic Text Recognition", arXiv:2605.26712v1, 26 May 2026. https://arxiv.org/abs/2605.26712 — OPENED-PART.
- 29 languages, about 37% printed and the rest handwritten, ten pages per language; printed sets include historical newspapers. **Not a book benchmark and mostly not English.** (same source, OPENED-PART)
- CER % on the printed subset (Table 4): Gemini 3 Pro 17.6; Azure Layout 30.8; Qwen3-VL-8B 31.6; olmOCR-2 38.6; Churro 41.0; PeroOCR 53.2; Claude Opus 4.5 53.5; Mistral OCR 56.1; GPT-5.1 58.9. These are averages across many scripts and so are far higher than English-only figures. (same source, OPENED-PART)
- Hallucination count on five test documents (Table 6): DeepSeek-OCR 2/5, DeepSeek-OCR-2 2/5, LightOnOCR-2 1/5, GPT-5.1 1/5, Mistral small 1/5; 0/5 for Gemini 3 Pro, Claude Opus 4.5, Qwen3-VL, olmOCR-2, Churro, PeroOCR, Azure Layout. **The five documents are handwritten; n = 5.** (same source, OPENED-PART)

### B3. Historical print in other languages

- Greif, Griesshaber, Greif, "Multimodal LLMs for OCR, OCR Post-Correction, and Named Entity Recognition in Historical Documents", arXiv:2504.00414v1, 1 Apr 2025. https://arxiv.org/abs/2504.00414 — OPENED-PART. **German city directories 1754–1870, mostly Fraktur; not books, not English.** Normalised CER, whole corpus: Gemini 2.0 Flash 1.27%; Transkribus Print M1 3.67%; Transkribus Text Titan I 4.16%; GPT-4o 6.31%; Tesseract 5.5.0 (deu_frak) 30.22%. On the one Antiqua volume (Frankfurt 1860) Gemini reached 0.11% normalised and 0.38% non-normalised CER. I found no hallucination analysis in this paper.
- Levchenko, "Evaluating LLMs for Historical Document OCR: A Methodological Framework for Digital Humanities", arXiv:2510.06743v1, 8 Oct 2025. https://arxiv.org/abs/2510.06743 — OPENED-PART. **18th-century Russian Civil-font books**, 1,029 pages from 428 books. CER: Tesseract 4.0 21.55%; Transkribus PyLaia 26.93%; fine-tuned TrOCR 1.83%; Gemini-2.5-Pro 3.36%; Gemini-2.5-Flash 4.94%; Claude-3.5 6.79%; GPT-4.1 7.90%; GPT-4o 9.23%. Names a failure mode, **"over-historicization"**: models insert archaic characters from the wrong period. Proposes two metrics for it, a Historical Character Preservation Rate and an Archaic Insertion Rate.
- Agbeti-Messan et al., "A Benchmark of State-Space Models vs. Transformers and BiLSTM-based Models for Historical Newspaper OCR", arXiv:2604.00725v2, 23 Jun 2026. https://arxiv.org/abs/2604.00725 — OPENED-PART. **Luxembourg newspapers, Fraktur and Antiqua, not books.** Gemini 2.0 Flash 7.23–10.50% CER against about 2–3% for specialised line-level models; Tesseract v5 between 4.79% and 21.42% depending on the set.
- Farazi et al., "When Do VLMs Help Arabic Manuscript OCR? A Cross-Dataset Study", arXiv:2608.22366v1, 23 Aug 2026. https://arxiv.org/abs/2608.22366 — OPENED-PART. **Arabic, mostly manuscripts, with some aged printed books.** Greedy decoding produced repetition loops on about 28% of pages in one handwriting set. Recommends inspecting "length ratio, repetition, script type" per page before trusting output.

### B4. 19th-century English newspapers and periodicals (not books)

- Bourne, "Reading the unreadable: Creating a dataset of 19th century English newspapers using image-to-text language models", arXiv:2502.14901v1, 18 Feb 2025. https://arxiv.org/abs/2502.14901 — OPENED-PART. **Newspapers and periodicals (BLN600 and NCSE), not books.**
- Median CER as a fraction, BLN600 / NCSE test: Pixtral 12B 0.01 / 0.01; Tesseract 0.05 / 0.05; GOT 0.41 / 0.06; EasyOCR 0.28 / 0.26. (same source, OPENED-PART)
- Mean CER on NCSE: Pixtral 12B 0.27, GOT 1.25, against medians of 0.01 and 0.06. The gap is repetition loops that run to the token limit. (same source, OPENED-PART)
- Given uncropped page images, the model repeated tokens or produced commentary ("looks like a newspaper") instead of a transcription. Quote: "the most serious issue relating to using language models with OCR is the risk of hallucination, particularly in getting locked into repeating phrases". (same source, OPENED-PART)

### B5. Are VLMs leaning on language rather than the image?

- Liang et al., "Visual Merit or Linguistic Crutch? A Close Look at DeepSeek-OCR", arXiv:2601.03714v2, 8 Jan 2026. https://arxiv.org/abs/2601.03714 — OPENED-PART. **Modern documents.** With linguistic support removed, DeepSeek-OCR's accuracy falls from about 90% to about 20%; classical pipelines were more robust across 13 baselines.

### B6. What I looked for and did not find

- A 2025–2026 head-to-head of ABBYY FineReader or Kraken against frontier VLMs on 19th-century **English books**: not found.
- A study isolating long-s handling by Gemini, GPT or Claude on early modern English: not found. Vesalainen et al. (B1) covers fine-tuned Qwen and TrOCR only.
- Evidence on Latin passages embedded in English books: not found. The only Latin-print numbers I have are CHURRO's (B2).
- One relevant Latin observation from a post-correction study: an LLM corrector "incorrectly normalizes correct Latin forms into Spanish (e.g., 'possessores' becoming 'poseedores')". Gómez Rey et al., arXiv:2608.24976v1, 25 Aug 2026, https://arxiv.org/abs/2608.24976 — OPENED-PART. **Late-20th-century Spanish academic publications, 14 documents.** By analogy, Latin inside English text is exposed to the same pull toward the surrounding language (**Reasoning**).

---

## C. Detecting unfaithful output

### C1. Combining several engines: the classical lineage

- Fiscus, "A post-processing system to yield reduced word error rates: Recognizer Output Voting Error Reduction (ROVER)", NIST, 1997. https://people.csail.mit.edu/joe/sctk-1.2/doc/rover/rover.htm — OPENED-FETCH. **Speech recognition, not OCR.** Five systems with 44.9–50.2% WER; voting over their aligned outputs gave 39.4–39.7%, an 11.8–12.5% relative reduction. Treats the systems as independent knowledge sources and notes a correct hypothesis can be outvoted.
- Boschetti, Romanello, Babeu, Bamman, Crane, "Improving OCR Accuracy for Classical Critical Editions", ECDL 2009. https://static.perseus.tufts.edu/publications/ecdl2009-preprint.pdf — OPENED-FULL. **19th–20th-century printed Greek critical editions with apparatus — structurally close to Rebind's footnoted books.** Three engines (ABBYY FineReader, OCRopus/Tesseract, Anagnostis). Single-engine character accuracy 78.64–97.41%. Aligning all three and then spell-checking under a constraint gained on average +2.49 points over the best single engine (best case 99.01%). The **critical apparatus (small-type notes) stayed much worse**: 92.01% average after triple alignment.
- The same paper states the blind spot directly: "Even if all the engines are in agreement, the most probable character could be another one". (same source, OPENED-FULL)
- Reul, Springmann, Wick, Puppe, "Improving OCR Accuracy on Early Printed Books by utilizing Cross Fold Training and Voting", arXiv:1711.09670v1, 27 Nov 2017. https://arxiv.org/abs/1711.09670 — OPENED-PART. Seven early printed books; confidence voting over five models of the same architecture cut errors "by up to 50% and more". Its related-work section reports: ISRI voting lifted five engines on English business letters from 90.10–98.83% to 99.15% character accuracy; Lopresti and Zhou cut errors 20–50% by voting over three scans; Lund et al. (ICDAR 2011) gained 24.6% relative WER over the best of five engines on typewritten WWII documents.
- Lund, "Ensemble Methods for Historical Machine-Printed Document Recognition", PhD thesis, Brigham Young University, 2014. https://scholarsarchive.byu.edu/etd/4024 — OPENED-PART (landing-page abstract only; the PDF returned HTTP 403). WER reduced below a commercial engine by 7.4% to 28.6% depending on corpus and method. Corpora: typewritten 1944–45 communiqués and a 19th-century newspaper index. **Not books.**
- Lund and Ringger, "Improving optical character recognition through efficient multiple system alignment", JCDL 2009 (DOI 10.1145/1555400.1555437) — SNIPPET only: 35.8% WER reduction by dictionary-based selection among aligned outputs, and a 55.0% reduction in lattice (oracle) error. A second Lund and Ringger abstract, which I could not tie to a specific paper — SNIPPET only: mean WER of three engines 33.5%, lattice (oracle) WER 13.0%. The oracle figure is the important one: when three engines are aligned, the right word is present in at least one of them far more often than any single engine gets it right. I could not open either paper to confirm the numbers.
- Seuret et al., "Combining OCR Models for Reading Early Modern Printed Books", arXiv:2305.07131v1, 11 May 2023. https://arxiv.org/abs/2305.07131 — OPENED-PART. Books printed 15th–18th century; combines font-specific models of one architecture. CER 1.92% baseline to 1.81% combined on the whole test set. Small gain, same-architecture ensemble; included only to show the size of gain typical of non-independent ensembles.

**What this lineage establishes.** Voting across engines improves accuracy when engines fail differently, and the fraction of words where engines disagree contains most of the errors. None of these papers reports the *recall* of disagreement as an error detector, and all predate VLMs.

### C2. Agreement between models as an error signal, VLM era

- Zhang, Liang et al., "Consensus Entropy", arXiv:2504.11101v4, 6 May 2026. https://arxiv.org/abs/2504.11101 — OPENED-PART. Agreement among several VLMs used, without training, to judge whether an OCR output is good. On 1,000 human-labelled PDF pages, F1 for quality verification was 48.0–51.3 for consensus against 36.1–40.0 for asking a VLM to judge the output. **Modern documents. An F1 near 0.5 means page-level agreement is a better detector than a VLM judge but a weak one in absolute terms.** Stated limits: the threshold must be recalibrated per domain, and several independent models are needed.
- Ren Yi, "Double Triangle Annotation", arXiv:2605.25781v1, 25 May 2026. https://arxiv.org/abs/2605.25781 — OPENED-PART. **French medical directories 1887–1906, printed; the task is extracting structured fields, not free transcription.** Two independent multimodal LLMs read each entry; fields where they agree are accepted, fields where they disagree go to a person.
  - Single-model WER on 380 fields: 0.044–0.141. After the agreement step: 0.008–0.030. Final: 0.003. (same source, OPENED-PART)
  - Raw agreement between a pair was 79.7% (Claude/Qwen) and 75.1% (Llama/Grok). People reviewed 18.4% and 26.3% of fields. (same source, OPENED-PART)
  - A sample of 60 fields accepted by agreement contained 0 errors. (same source, OPENED-PART)
  - **The two errors that survived were shared errors.** An accent ("Douvillé") was dropped by several models, and a line-break hyphen ("Tai-bout") was read as "Taitbout" by both Claude and Qwen, so agreement accepted the wrong form. The author calls this "an irreducible failure mode of any consensus-based mechanism". (same source, OPENED-PART)
  - Recommends pairing across model families or across kinds — **an OCR engine with a multimodal LLM** — to increase independence, and randomly sampling agreed cases to measure what agreement misses. (same source, OPENED-PART)
- Agbeti-Messan et al. (cited in B3), https://arxiv.org/abs/2604.00725, 23 Jun 2026 — OPENED-PART. Built training labels by weighted ROVER voting over Gemini (weight 5), PERO-OCR (3) and Tesseract (3), so that **the two classical engines override the VLM only when they agree with each other**. The authors acknowledge the circularity of evaluating against such labels. This is the only published VLM-plus-classical voting rule I found.
- Gardella et al. (A1) suggest a VLM-plus-classical hybrid and do not test it. (https://arxiv.org/abs/2607.24077, OPENED-FULL)

### C3. Conditioning one reader on the other (the opposite of independence)

- Poznanski et al., "olmOCR", arXiv:2502.18443, Feb 2025. https://arxiv.org/abs/2502.18443 — OPENED-PART. Feeding the page's existing text layer to the VLM together with the image ("document anchoring") "results in significantly fewer hallucinations. Prompting with just the page image was prone to models completing unfinished sentences, or to invent larger texts when the image data was ambiguous". This is the authors' qualitative statement; the measured gains on their benchmark were Gemini Flash 2 57.8 → 63.8, GPT-4o 68.9 → 69.9, olmOCR 74.7 → 75.5. **Modern PDFs.**
- CHURRO (B2): the Azure OCR + Gemini 2.5 Pro hybrid scored 52.6 against 71.9 and 80.9 separately on historical print. (https://arxiv.org/abs/2509.19768, 24 Sep 2025, OPENED-PART)
- Farazi et al. (B3): giving the VLM a Tesseract transcript helps "when the OCR output remains visually and textually recoverable" and "degrades performance when the prior is script-mismatched or systematically misleading". (https://arxiv.org/abs/2608.22366, 23 Aug 2026, OPENED-PART)
- Greif et al. (B3): giving Gemini the image plus a Transkribus transcript lowered CER from 1.27% (image alone) to 0.84% on German directories. (https://arxiv.org/abs/2504.00414, 1 Apr 2025, OPENED-PART)
- **Reasoning:** the evidence on conditioning is mixed for accuracy, and conditioning removes the independence that makes disagreement informative. A VLM that has been shown the classical engine's text will agree with that text more often whether or not it is right.

### C4. Line-count or word-box coverage as a check for dropped text

- **Not found:** a published, validated method that uses a line detector's line count or a classical engine's word boxes to detect lines a VLM omitted.
- Nearest: Gardella et al. overlay which parts of the page each system transcribed (a coverage figure, used for illustration, not as a detector). (https://arxiv.org/abs/2607.24077, OPENED-FULL)
- Nearest: Heidenreich et al., "GutenOCR", arXiv:2601.14490v2, 22 Jan 2026, https://arxiv.org/abs/2601.14490 — OPENED-PART. Argues that when a model returns a box for every line, "hallucinated content appears as boxes over empty regions, missing text manifests as gaps in box coverage". This is an argument, not a measured detection rate. **Business and scientific documents.**
- Counter-evidence for the crudest version: Karamolegkou et al.'s length-based abstention improved no median CER. (https://arxiv.org/abs/2605.27750, OPENED-FULL) That test asked whether rejecting odd-length outputs improves average accuracy; it did not test whether aligning against a second engine's lines finds specific omissions.
- Poznanski et al., "olmOCR 2: Unit Test Rewards for Document OCR", arXiv:2510.19817v1, 22 Oct 2025, https://arxiv.org/abs/2510.19817 — OPENED-PART. Its benchmark uses unit tests for text presence, text absence (headers and footers) and text order, which is the same idea used for evaluation and not as a runtime check. The model hallucinated on blank pages until blank pages were added to training. Repetition loops are handled by retrying at a higher temperature.

### C5. Token probabilities and confidence

- Yao et al., "Reading Between the Lines: Abstaining from VLM-Generated OCR Errors via Latent Representation Probes", arXiv:2511.19806v1, 25 Nov 2025. https://arxiv.org/abs/2511.19806 — OPENED-PART. **Scene-text questions, not documents.** States that VLM output logits are "often severely miscalibrated". Best training-free method (asking several times and checking self-consistency) reached 68.0% average abstention accuracy; a token-probability baseline about 0.66; probes on internal activations added 7.6 points.
- Gong et al., "Geometric Risk Control for Vision-Language Model OCR", arXiv:2603.19790v4, 30 Jul 2026. https://arxiv.org/abs/2603.19790 — OPENED-PART. **Scene-text crops.** Re-reads each image under several geometric transforms and releases the output only when the reads agree; keeps 89.0–96.2% of outputs with lower mean and tail error among those kept. This is self-agreement of one model across views, which is a cheaper relative of two-engine agreement.
- He et al., "Seeing is Believing? Mitigating OCR Hallucinations in Multimodal Large Language Models", arXiv:2506.20168v2, 22 Sep 2025. https://arxiv.org/abs/2506.20168 — OPENED-PART (abstract). Degraded ID cards, invoices and prescriptions; a fine-tuned 7B model improves hallucination-free accuracy by about 28 points over GPT-4o. **Not historical.**
- HalLoc (arXiv:2506.10286) and SpanCalib-VLM (arXiv:2608.29974): SNIPPET only; both described as finding raw VLM token probabilities poorly calibrated.
- **Not found:** any measurement of whether token log-probabilities are calibrated for full-page VLM transcription of historical print.
- Classical engines do give per-word and per-character confidence (see E for what Internet Archive files contain). I found no study of how well those confidences are calibrated on old books.

### C6. Grounded OCR (text with boxes)

- GutenOCR (C4): a Qwen2.5-VL model fine-tuned to return line and paragraph boxes. Composite grounded score rose from 0.40 to 0.82. The cost was reading order: page-level CER on one benchmark was 0.138 against 0.051 for the ungrounded base model. (https://arxiv.org/abs/2601.14490, 22 Jan 2026, OPENED-PART)
- **Not found:** a controlled comparison showing that asking a VLM for boxes lowers its hallucination rate. Grounding makes output auditable against geometry; I found no evidence that it makes the text itself more faithful.

### C7. Blind spots of agreement

- All engines agree and all are wrong. (Boschetti et al. 2009, https://static.perseus.tufts.edu/publications/ecdl2009-preprint.pdf, OPENED-FULL)
- Shared misreading under visual ambiguity: accents, and hyphens at line breaks. (Ren Yi 2026, https://arxiv.org/abs/2605.25781, OPENED-PART)
- A correct reading outvoted by wrong ones. (Fiscus 1997, https://people.csail.mit.edu/joe/sctk-1.2/doc/rover/rover.htm, OPENED-FETCH)
- Shared reading-order failure on multi-column layouts: column ordering is the most common reading-order error for VLMs (CHURRO, https://arxiv.org/abs/2509.19768, OPENED-PART), and Internet Archive's own Tesseract pipeline "does not reconstruct the reading order after the second pass" (https://archive.org/developers/ocr.html, page last updated 23 Feb 2023, OPENED-FETCH).
- **Not found:** any reported recall figure for "VLM and classical engine disagree" as a detector of VLM errors on historical pages.

---

## D. LLM post-correction of OCR

### D1. Evidence that it harms or does not help

- Boros, Ehrmann, Romanello, Najem-Meyer, Kaplan, "Post-correction of Historical Text Transcripts with Large Language Models: An Exploratory Study", LaTeCH-CLfL 2024, 22 Mar 2024. https://aclanthology.org/2024.latechclfl-1.14.pdf — OPENED-PART. 14 models (GPT-2 through GPT-4, LLaMA, LLaMA-2 and others) on 8 datasets, including ICDAR-2017 English and French newspapers and monographs (17th–20th century) and 19th-century classical commentaries in Greek, German, English and French with Latin. Finding: "LLMs mostly degrade the input text, occasionally leave it unchanged, and rarely improve it". Models could not leave nearly clean text alone; the noisiest inputs were degraded least. Error types named: outright invention, paraphrase, and "embellishing".
- Karamolegkou et al. (A2): text-only correction degraded 6 of 7 Arabic systems. (https://arxiv.org/abs/2605.27750, OPENED-FULL)
- Levchenko (B3): "Post-OCR correction degrades rather than improves performance" on 18th-century Russian books. (https://arxiv.org/abs/2510.06743, 8 Oct 2025, OPENED-PART)
- Gómez Rey et al. (B6): adding an LLM corrector (Qwen3-8B) took Docling + Tesseract from 89.06% to 78.77% character accuracy; "LLM post-correction does not provide systematic improvements and frequently degrades accurate extractions". (https://arxiv.org/abs/2608.24976, 25 Aug 2026, OPENED-PART) **Modern Spanish academic texts.**

### D2. Evidence that it helps, and the conditions

- Thomas, Gaizauskas, Lu, "Leveraging LLMs for Post-OCR Correction of Historical Newspapers", LT4HALA at LREC-COLING 2024. https://aclanthology.org/2024.lt4hala-1.14.pdf — OPENED-PART. Dataset BLN600: **19th-century British newspapers**, 600 samples, mean input CER 0.0771. **Fine-tuned** Llama 2 13B reduced CER by 54.51%, 7B by 43.26%; BART large 23.30%. The training set included 15% already-correct pairs to teach the model to leave clean text alone.
  - The paper's own Table 2 shows invented corrections: OCR "Mat. Teix TROuTr31accK" was "corrected" to "MATTHEW RUTHVEN" where the truth is "MR. JOHN TROUTBECK"; "A BAD , .0- ? aff-a. . t" became "A BAD AFFRAY." where the truth is "A SAD CASE."; and "such a matter" became "such a case". (same source, OPENED-PART)
- Bourne, "CLOCR-C: Context Leveraging OCR Correction with Pre-trained Language Models", arXiv:2408.17428v2, 22 Jan 2025. https://arxiv.org/abs/2408.17428 — OPENED-PART. **Newspapers and periodicals** (NCSE, Sydney Morning Herald, Chronicling America). Median error-reduction %: Claude 3 Opus 64.09 / 51.03 / 48.23; GPT-4 60.42 / 42.08 / 38.18; Llama 3 19.12 / 12.90 / **−9.42**. Input CER on NCSE was about 0.18. Weaker models and some prompts left the text worse than the raw OCR.
- Kanerva, Ledins, Käpyaho, Ginter, "OCR Error Post-Correction with LLMs in Historical Documents: No Free Lunches", arXiv:2502.01205v1, 3 Feb 2025. https://arxiv.org/abs/2502.01205 — OPENED-PART. **ECCO-TCP: 18th-century English books and pamphlets** (input CER 0.07), and Finnish newspapers 1836–1918.
  - Relative CER improvement, English: GPT-4o 58.1%; Llama-3.1-70B 38.7%; Gemma-2-27B 35.6%; Llama-3.1-8B 19.5%; Mixtral −14.9%. Finnish: every open model negative (−19.1% to −76.5%); GPT-4o +11.9%. (same source, OPENED-PART)
  - **These scores were computed after a Unicode normalisation that maps long s to s. Without it, GPT-4o's English improvement is 34.9%, not 58.1%, and its Finnish result is −10.1%, not +11.9%.** In other words a large part of the measured "improvement" is the model modernising long s, which for Rebind is an error. (same source, OPENED-PART)
  - Without a step that strips extra generated text, the Llama models score −53.6% to −74.1%. The examples include "it's" changed to "its", an alteration of the source's spelling. (same source, OPENED-PART)
- Ehrmann, Boros, Opitz, Michail, Wagner, Clematide, "ICDAR 2026 HIPE-OCRepair Competition on LLM-Assisted OCR Post-Correction for Historical Documents", arXiv:2607.08143v1, 9 Jul 2026. https://arxiv.org/abs/2607.08143 — OPENED-PART. Newspapers and printed works in English, French and German, 17th–20th century, including a set of 18th–19th-century German books. Text-only: systems never see the image.
  - **The task standard is semi-diplomatic: long s and ligatures are not preserved, and scoring is tuned for search.** (same source, OPENED-PART)
  - Best system overall error 0.0050 against 0.0226 with no correction. On already-clean German books: 0.0029 against 0.0040. (same source, OPENED-PART)
  - Organisers' findings: over-correction of low-noise input is a recurring problem; "abstaining from any edits is a competitive strategy in low-noise settings"; gains are in searchability, not diplomatic fidelity. Future work listed: controlling over-correction, stricter fidelity, and using the image. (same source, OPENED-PART)
  - The winning system (a Mistral model further trained on French national library text) added a judge-and-retry loop and routed any page whose corrected text differed from the input by more than 15% CER to a larger model. A change-rate cap is therefore already used in the best-performing system as a guard. (same source, OPENED-PART)
- Rigaud, Doucet, Coustaty, Moreux, "ICDAR 2019 Competition on Post-OCR Text Correction". https://zenodo.org/records/3459116/files/ICDAR2019_POCR_report.pdf — OPENED-PART. 22M characters, 10 European languages. Error *detection* F-scores ran from 0.41 to 0.95 depending on team and language. Best correction improvement 44% (Finnish); the winning team's range was 6–24%; several systems scored negative on some languages. ICDAR 2017 (Chiron et al.): not opened; known to me only through citations.

### D3. Summary of when it helps and when it harms

| Condition | Result | Source |
|---|---|---|
| Noisy input (CER around 7–18%), English, strong or fine-tuned model | CER falls 35–64% | Thomas 2024; Bourne 2025; Kanerva 2025 |
| Nearly clean input | Over-correction; "no edits" is competitive | Boros 2024; HIPE 2026 |
| Small or untuned open models | Often worse than raw OCR | Kanerva 2025; Bourne 2025; Gómez Rey 2026 |
| Languages the model knows less well (Finnish, Arabic, 18th-c. Russian, Greek HTR) | Mostly worse | Kanerva 2025; Karamolegkou 2026; Levchenko 2025; Boros 2024 |
| Scoring that keeps long s and old spelling | Gains shrink sharply or reverse | Kanerva 2025; HIPE 2026 task definition |
| Latin inside another language | One reported case of Latin "normalised" into the host language | Gómez Rey 2026 |

Every positive result above is measured on newspapers or on a scoring standard that forgives modernisation. For a project whose worst error is silent rewording, free-text LLM correction is the wrong tool on this evidence. (**Reasoning** from the table.)

### D4. Constrained correction

- Constrained by candidates: Boschetti et al. 2009 build a pattern from the aligned engine outputs — characters the engines agree on are fixed, characters they disagree on become a set of alternatives — and accept a dictionary suggestion only if it matches the pattern. (https://static.perseus.tufts.edu/publications/ecdl2009-preprint.pdf, OPENED-FULL)
- Constrained by a voting rule: classical engines override the VLM only when they agree with each other. (Agbeti-Messan et al., https://arxiv.org/abs/2604.00725, OPENED-PART)
- Constrained by change rate: HIPE 2026 winner, above.
- Detect first, then correct only detected spans: the ICDAR 2019 task structure. (https://zenodo.org/records/3459116/files/ICDAR2019_POCR_report.pdf, OPENED-PART)
- **Not found:** an LLM study in which the model may only choose among candidate readings, or only classify lines without rewriting them, evaluated for fidelity. The "label, don't retype" part of Rebind's design is consistent with all the evidence above and is not itself tested by any paper I found.

---

## E. Internet Archive OCR

### E1. What the documentation says

Source for this subsection unless noted: "OCR at the Internet Archive with Tesseract and hOCR", https://archive.org/developers/ocr.html, page dated 29 Jan 2020, last updated 23 Feb 2023 (v1.2) — OPENED-FETCH.

- Engine: Tesseract. "This transition to Tesseract was completed near the end of 2020".
- Release notes on that page: module 0.0.3 on 21 Oct 2020 through 0.0.19 on 12 Jan 2023. Tesseract 5 alpha arrived with module 0.0.12 (16 Mar 2021); Tesseract 5.2.0 with 0.0.17 (5 Aug 2022), which also added a Fraktur model; Tesseract 5.3.0 with 0.0.19 (12 Jan 2023).
- Files produced:
  - `*_hocr.html` — all pages, text, bounding boxes, and "confidence at the word level".
  - `*_chocr.html.gz` — the same with character-level detail.
  - `*_hocr_pageindex.json.gz` — byte offsets of each page in the hOCR file.
  - `*_hocr_searchtext.txt.gz` — plain text for full-text search.
  - `*_djvu.xml` — DjVu-style XML derived from the hOCR, kept for compatibility; "the recommendation is to instead parse the hOCR files".
  - `*_djvu.txt` — plain text.
  - A PDF with a hidden text layer.
- Older OCR was kept, not redone: existing ABBYY results are converted to hOCR, marked with an `ocr_converted` metadata key.
- Language comes from the item's `language` metadata, mapped to Tesseract language names; the `ocr_parameters` key records what was passed (example `-l eng`). Script and language detection results are stored in `ocr_detected_script` and `ocr_detected_lang` with a confidence between 0 and 1.
- Optional two-pass mode with a different page segmentation on the second pass; off by default. "The current implementation does not reconstruct the reading order after the second pass".
- The page does not say which Tesseract model set (best or fast) is used, does not give a page-segmentation mode number, and does not name the hOCR confidence attributes.

Other sources:

- Brewster Kahle, "FOSS wins again: Free and Open Source Communities comes through on 19th Century Newspapers (and Books and Periodicals…)", Internet Archive blog, 23 Nov 2020. https://blog.archive.org/2020/11/23/foss-wins-again-free-and-open-source-communities-comes-through-on-19th-century-newspapers-and-books-and-periodicals/ — OPENED-FETCH. Announces the move to Tesseract/OCRopus from a "proprietary OCR" (the post does not name ABBYY). Says of the open-source engine: "When we last evaluated the accuracy it was not as good as the proprietary OCR, but that has changed". Shows an 1847 newspaper sample described as "still faulty but better". **No accuracy numbers.**
- Joel Richard, "OCR Improvements: An Early Analysis", Biodiversity Heritage Library blog, 19 Jul 2022. https://blog.biodiversitylibrary.org/2022/07/ocr-improvements-early-analysis — OPENED-FETCH.
  - Lists the `ocr` metadata values of BHL's Internet Archive items as of December 2020: ABBYY FineReader 8.0 (80,447 items), 9.0 (35,276), 11.0 (45,679), 11.0 Extended OCR (49,086), Tesseract 4.1.1 (83), no value (39,530). This confirms the older engine was ABBYY FineReader and that most pre-2021 scans still carry ABBYY text unless reprocessed.
  - States that reprocessing all of the Archive's text items would take "several years", so existing items were not redone wholesale.
  - Quality comparison is thin: one item's misspelled-word count fell from 2,357 (ABBYY, 2013) to 1,639 (Tesseract), and across eleven items the number of scientific names found rose in ten and was unchanged in one. No character or word error rates, and no breakdown by date, typeface or language.

### E2. What the files actually contain (OWN CHECK, 31 Dec 2026)

I fetched the public metadata and small byte ranges of the OCR files for two items. This is two items, not a survey.

**Item scanned 2008, ABBYY text converted** — https://archive.org/details/originofspecies00darwuoft (a c. 1909 printing).

- Metadata: `ocr_converted: abbyy-to-hocr 1.1.11`, `ocr_module_version: 0.0.14`; an `_abbyy.gz` file is still present. (https://archive.org/metadata/originofspecies00darwuoft, OWN CHECK)
- `_hocr.html` header: `ocr-system` is "LuraDocument XML Exporter for ABBYY FineReader". Structure is `ocr_page` > `ocr_carea` > `ocr_par` > `ocr_line` > `ocrx_word`. Each word has `bbox` and `x_wconf` (0–100); each line has `bbox` and `baseline`. (OWN CHECK)
- `_chocr.html.gz`: each character is an `ocrx_cinfo` span with `x_bboxes` and `x_confs`. (OWN CHECK)
- `_djvu.xml`: `<LINE>` elements holding `<WORD coords="…" x-confidence="…">`. (OWN CHECK)
- Two things to watch in converted-ABBYY files: some "words" span more than one word ("boscis, and " and "urally possessed " are each a single `ocrx_word`), and correctly read common words carry low confidence values ("a" 25, "of" 32, "any" 13). (OWN CHECK)

**Item added 30 Dec 2026, Tesseract** — https://archive.org/details/japan-weekly-mail-1880-12-24 (an 1880 English-language newspaper; chosen only because it was the most recent Tesseract item in a search).

- Metadata: `ocr: tesseract 5.3.0-6-g76ae`, `ocr_parameters: -l eng`, `ocr_module_version: 0.0.21`, `ocr_detected_script: Fraktur` with confidence 0.6170, `ocr_detected_lang: en` with confidence 1.0000. (https://archive.org/metadata/japan-weekly-mail-1880-12-24, OWN CHECK)
- So as of 30 Dec 2026 new items are still being processed with Tesseract 5.3.0, and the module is at 0.0.21, two versions past the documented release notes. (OWN CHECK)
- The script detector called an English roman-type newspaper "Fraktur" at 0.617 confidence. The OCR still ran with `-l eng`. (OWN CHECK)
- `_hocr.html`: same structure, with `x_wconf` per word, and some lines classed `ocr_header`. `_chocr.html.gz`: `ocrx_cinfo` with `x_bboxes` and **`x_conf`** (a float such as 99.574509) — a different attribute name from the `x_confs` in converted-ABBYY files. (OWN CHECK)
- Confidence is not a clean error signal in this sample: the masthead "Japan" was read "Hapan" with `x_wconf` 59, "guests" was read "guesta" with 60, and the correctly read word "had" carried 10. (OWN CHECK)

**Scale.** A search for English texts dated 1840–1880 with a Tesseract `ocr` value returned 138,631 items. (https://archive.org/advancedsearch.php, OWN CHECK, 31 Dec 2026)

### E3. Quality on old print

- **Not found:** any published character or word error rate for Internet Archive's Tesseract output on old books.
- Indirect: Tesseract's median CER on 19th-century English newspapers was 0.05 (Bourne, B4; not Internet Archive scans, not books). On 18th-century Russian books 21.55%, on German Fraktur directories 30.22%, on Greek editions 7.5% (B3, A2).
- **Long s (OWN CHECK).** I took the first eight English-language items dated 1740–1790 with Tesseract OCR from a search sorted by downloads, and read the first 400,000 characters of each `_djvu.txt`. Results:
  - The character "ſ" occurs **zero** times in all eight.
  - Long s comes out as "f". In Burke's *Philosophical Enquiry* (1757; https://archive.org/details/enqphilosophical00burkrich, Tesseract 5.3.0) a list of 21 common words in their f-spelling ("fuch", "alfo", "thofe", "moft", "firft" …) occurs 1,204 times and in their modern spelling once. The other seven items show the same direction (for example 769 against 25, and 808 against 5).
  - A few list words are real words in their own right ("fame", "fo"), so the counts are indicative, not exact.
  - Meaning: on 18th-century type the Internet Archive text is neither diplomatic (no ſ) nor modernised (no s). It systematically substitutes f.

---

## What this means for the design

Everything in this section is **Reasoning** built on the sources above, unless a source is cited.

### Is reading each page twice with independent engines supported?

**Yes, as an error detector; with three specific holes.** The support is:

1. The two kinds of engine fail differently, and this is measured. Classical engines rewrote 0.00% of scrambled words and VLMs up to 58.63% (A3). Loops, markup output and wrong-script output occurred only in VLMs (A2). Real-word substitutions are a larger share of VLM errors than of classical errors (A2, B1). A classical second read is therefore a witness that does not share the VLM's worst habit.
2. Agreement between independent readers has worked as an accept/review gate on printed historical material: 0 errors in 60 sampled agreed fields, and error cut from 4–14% to under 1% (Ren Yi, C2).
3. Thirty years of OCR voting work shows the correct reading is usually present in at least one engine (C1).
4. Two of the three assigned papers point toward it: A1 proposes a hybrid; A3 recommends classical pipelines where literal transcription matters.

No paper measures the recall of VLM-versus-classical disagreement on historical book pages. The idea is supported in principle and untested for this exact use. Rebind will have to measure it.

### Does it catch each of the three failures?

**Dropped lines — yes, probably the best case, but not by comparing text.**

- A dropped line is text the classical engine has and the VLM lacks. Aligning the VLM's text to the classical engine's lines and flagging any classical line with no counterpart is a direct test. The hOCR files give a box for every line and word (E2), so the check can also say *where* on the page the gap is, and "the lowest line box on the page has no match" is exactly the bottom-line failure.
- The hole: lines the classical engine also missed. Small type, faint print and marginal notes are where it is weakest (Boschetti: apparatus accuracy 92% against 99% for main text).
- False alarms: classical engines emit junk "lines" from stamps, ornaments and specks (the first hOCR line of the sample item is `:;M:.^m` at confidence 0), and running headers that Rebind removes on purpose will show as "missing". Filter by confidence and by line label before flagging.
- No published validation exists (C4). Length-ratio checks alone did not help in the one study that tried them (A2), so use alignment, not a length threshold.

**Reordered multi-column footnotes — no, not from agreement between the two reads.**

- Reading order is the one thing both kinds of engine get wrong on columns. Column ordering is the most common VLM reading-order error (CHURRO), and Internet Archive's pipeline does not reconstruct reading order (E1). If both read down the columns, they agree, and agreement passes the error.
- What the second engine does provide is geometry that is independent of anyone's reading order: word boxes. The check has to be structural, not textual:
  - find note markers in the notes area by position;
  - require note numbers in the output to ascend with no gaps or repeats;
  - require each marker in the body text to have exactly one note, and the reverse;
  - when numbers ascend across rows and not down columns, order by row.
- I found no paper describing this check. It follows from how the failure was caught by hand in the first place.

**Silently changed words — partly.**

- Caught: any substitution or modernisation where the classical engine read the glyphs correctly. On clean 19th-century type this should be most of them, because classical engines do not rewrite (A3).
- Missed, hole 1 — normalisation in the comparison. To stop the diff drowning in noise the comparison will have to treat some differences as equal, and whatever it treats as equal it can no longer see. The long s is the sharp case: Internet Archive's Tesseract text writes f for ſ (E3), so every long-s word disagrees with a diplomatic transcription. Treating f, ſ and s as one class silences that noise and also hides a real f/s error ("fame"/"same"). The same applies to æ/ae (a modernisation Vesalainen et al. observed), hyphens at line ends, and accents.
- Missed, hole 2 — shared misreadings where the print is ambiguous: accents and line-break hyphens are the documented cases (Ren Yi).
- Missed, hole 3 — places where the classical engine is so noisy that everything is flagged and the flags stop being read. In effect recall falls with reviewer fatigue.
- A disagreement says the two differ, not which is right. On a degraded word the classical engine is often the wrong one.

### Expected false-alarm load

- Flagging whole lines will not work. If the classical engine makes independent errors on 1% of characters, 39% of 50-character lines contain at least one; at 2%, 64%; at 5%, 92% (my arithmetic: 1 − (1 − p)^50; real errors cluster, so the true share is somewhat lower). For scale: Tesseract's median CER on 19th-century English newspapers was 5% (Bourne).
- Even two strong multimodal models disagreed on 20–25% of short fields and sent 18–26% to a person (Ren Yi).
- So the diff has to be at word level and the differences sorted by kind before anyone sees them:
  1. **VLM has a real word, classical has a different real word** — highest priority; this is the VLM's signature error.
  2. **The pair is an old/modern spelling pair** ("antient"/"ancient", "shew"/"show") — highest priority; modernisation suspect.
  3. **VLM text with no classical counterpart** — invention suspect, or a line the classical engine missed.
  4. **Classical text with no VLM counterpart** — omission suspect.
  5. **Classical has a non-word, VLM has a real word that is a close visual match** — lowest priority; usually classical noise. Sample these, do not review them all.

### What else is needed

1. **Keep the two reads independent.** Do not give the VLM the Internet Archive text as a hint. Anchoring is reported to reduce invention (olmOCR) but it makes agreement meaningless, and hybrids have scored worse than their parts on historical print (CHURRO).
2. **Choose the VLM by a rewrite test, not by CER.** The spread is enormous and does not track reputation: Gemini-3-Flash rewrote 0.00% of scrambled words and olmOCR-2-7B 58.63% (A3, modern pages). Build a small set of hand-checked pages rich in archaic spellings, long s, ligatures and Latin, and score what fraction of those forms survive. Levchenko's preservation and insertion rates are a ready-made pair of metrics.
3. **Guard the unbounded failures separately.** Detect repetition; compare output length to the classical word count; check that generation ended normally and was not cut off at the token limit; handle blank pages explicitly (olmOCR 2 hallucinated on them). Report the mean and the worst pages, not the median (A1, B4).
4. **Resolve disagreements by a constrained choice.** Show a third reader the cropped line image and the two candidates, and allow "A", "B" or "neither — send to a person". No free rewriting. The precedents are Boschetti's pattern-constrained spell-check and the "classical engines override only when they agree" rule; no LLM version has been evaluated, so measure it.
5. **Audit the agreed text.** Sample lines where both reads agreed and check them by hand, to estimate what agreement misses (recommended by Ren Yi; the only way to get the recall figure nobody has published).
6. **Do not trust confidence scores unmeasured.** VLM token probabilities are reported miscalibrated on scene text and untested here (C5). Internet Archive's word confidences use different scales and attribute names in ABBYY-converted and Tesseract files, and in my two samples wrong words scored higher than right ones (E2).
7. **Know which engine made the Internet Archive text.** Pre-2021 scans mostly carry converted ABBYY output, later ones Tesseract 5.x (E1, E2). Read the `ocr` and `ocr_converted` metadata per item; a fresh local Tesseract run is not independent of an Internet Archive Tesseract file.
8. **Keep provenance per line** — which reader, which flags, who resolved it (recommended in A2).
9. **Labelling lines with an LLM instead of retyping them** is consistent with every post-correction result in D and tested by none. It should be safe for the words. It is not automatically safe for structure: a wrong "footnote" or "running header" label moves or deletes correct text. Label errors need their own check — for instance, no line labelled "header" may be dropped unless it recurs across pages.
10. **One untested risk specific to public-domain books:** famous texts exist in the models' training data in modernised editions, and a model may reproduce the edition it knows instead of the page in front of it. This follows from the rewrite findings (A3, B5) but I found no study that tests memorised book text directly.

---

## What I could not verify

- **Lund and Ringger's papers** (JCDL 2009, ICDAR 2011, SPIE 2014): publisher pages returned 403 or empty. Their numbers above are from search snippets and from Reul et al.'s related-work section. Lund's thesis: abstract only.
- **ICDAR 2017 post-OCR competition** (Chiron et al.): not opened.
- **Venue and date of A3's short version**: not printed on the PDF. The April 2026 date is file metadata.
- **Venues** of Consensus Entropy (CVPR 2026) and METATR (cited by A1 as ICDAR 2026): snippet or citation only.
- **Composition of CHURRO's English-printed and Latin-printed subsets**: not examined; I do not know how much is books.
- **A3 long version**: I read pages 1–8 only.
- **Handwriting studies** (Humphries et al. 2024, arXiv:2411.03340; Kim et al. 2025, arXiv:2501.11623; Crosilla et al., arXiv:2503.15195): downloaded, not read; out of scope for print.
- **HalLoc and SpanCalib-VLM**: snippets only.
- **Pages read through the fetch tool** (Internet Archive documentation and blog, BHL blog, ROVER page): the tool returns a summarised rendering, so quoted sentences should be re-checked against the live page before being relied on word for word.
- **Internet Archive**: which Tesseract model set is used; the page-segmentation mode; whether any confidence calibration exists; the current state of reprocessing old ABBYY items. My file inspection covers two items and my long-s count eight, all chosen by search order, not at random.
- **Not found at all** (searched, nothing located):
  - recall or false-alarm rates for VLM-versus-classical disagreement on historical pages;
  - a validated line-count or word-box coverage check for dropped lines;
  - token-probability calibration for full-page VLM transcription of historical print;
  - a controlled test of whether grounded (box-returning) output hallucinates less;
  - a 2025–2026 comparison of ABBYY FineReader or Kraken with frontier VLMs on 19th-century English books;
  - long-s handling by Gemini, GPT or Claude on English print;
  - OCR quality on Latin passages inside English books;
  - an LLM study limited to choosing among candidates or to labelling lines, evaluated for fidelity;
  - any published accuracy figure for Internet Archive's Tesseract text on old books.
