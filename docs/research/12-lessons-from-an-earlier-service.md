# 12. Lessons from an earlier document-import service

The owner runs another service that reads scanned PDFs and photographs with OCR, extracts data with a language model, lets a person review it, and creates records. Its documents, commit history, OCR client and worker settings were read on 31 December 2026, and nothing there was changed. These are the lessons that carry over. The incidents are from that project's own notes and were not re-investigated.

| What happened there | What Rebind does |
|---|---|
| An empty provider account answers with the same code as a rate limit (429). Every call was retried up to fifteen times and the job then reported an empty file. It ran for a day. | Tell "out of credit" from "slow down". Never retry it. Pause the book, keep the work, say the problem is the account. |
| Rate limits dropped page ranges from a job that still reported success. | **A page that was not read is an error, never a gap.** A book with an unread page cannot be marked complete. |
| Each job limited its own calls, but two jobs together still broke the limit. The retry never found the server's `Retry-After` value. | One limiter per provider for the whole process. On a 429 everyone waits together, for as long as the server says. |
| Retrying a whole job paid for the OCR again. | Retry single calls. Never re-run a stage whose results are saved. |
| A request option silently moved tables out of the page text and left a placeholder. A price list came back as twenty characters. | Keep every raw reply. A small contract test per engine runs a known page and checks what comes back. Compare page length between readings. |
| An alias ending in `latest` doubled in price when it moved to a new model. Another model was given a retirement date. Each model generation accepts different settings. | Pin exact model names. Keep the model, its settings and its price in one table. Score a new model on the test pages before switching. |
| The model was made to retype clean data and changed digits without a sign. Having it only name the columns, while code copied the values, was exact and far cheaper. | Confirms the rule here: models read, choose and label, and code moves the words. |
| Required fields made the model invent a value when the page had none. | Every schema has an "unknown" answer, and unknown goes to review. |
| Items split across page or chunk boundaries became two. Merging them later broke a rule that had been checked before the merge. | Carry context across pages, and run the structure checks again after the book is assembled. |
| On the model path, a count of rows in against rows out was the only sign that something had been dropped. | The coverage check: every inked line is accounted for. |
| "92 of 92 flagged" told the reviewer nothing. | Flags carry a kind. The report counts by kind and ranks by risk, and too many of one kind is itself reported as a fault. |
| Reading a PDF holds a lot in memory; a crash in the web process would have taken the whole app down. | The worker is a separate process from the API. How many pages run at once is set by memory. |
| PDFs made by software were sent to OCR for no reason. | Check the text layer first. Pages that were never scanned need no OCR. |
| Extraction waited for all OCR to finish. | A page moves on as soon as both its readings are in. |
| Double clicks and retries created records twice; review data expired before the person came back. | Requests that start work can be repeated safely. Review data never expires. |
| One summary line per job (time per stage, tokens, pages, flags by kind), plus counts of what reviewers changed, showed where the extractor was weakest. | The same: one summary per book, and counts of corrections by kind. |

Its own evaluation also found that cheap general models used as OCR dropped whole items that a dedicated OCR model kept, on clean printed sheets. That agrees with the pilot here: check for omissions, not only for wrong words.
