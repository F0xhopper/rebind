# 09 — Running long, multi-stage background jobs (checked 31 Dec 2026)

How to read the markers:

- [O key] = I opened the page or API response. The key resolves to a URL in "Sources" near the end.
- [O pypi] = https://pypi.org/pypi/PACKAGE/json for the package named in that block.
- [S] = search result snippet only. [M] = memory, unverified. [A] = my analysis.
- Quotes are as returned by the fetch tool, which extracts text from each page. Check the wording at the URL before citing it elsewhere.
- "2026 releases" counts every upload in 2026, including alphas and dev builds.

## Recommendation

**No library for now. A small worker loop over a jobs table in SQLite, behind a narrow interface.** [A]
**Runner-up: Huey 3.x. Third: DBOS Transact.**

Facts that decide it:

- DBOS is the only mature pip-only durable-execution library, and it does run on SQLite. But two needs of this project sit on its paid side:
  - Long waits: "Suspending workflows is part of the DBOS Enterprise Extensions package." Without it a waiting workflow "stays in memory, holding a thread and potentially queue capacity until the wait ends." [O d3]
  - Several workers: "Conductor is required for correct workflow recovery in applications that use more than one process." [O d9] Conductor starts at $99 a month and the pricing page shows no free tier. [O d8]
- DBOS ties waiting work to the code version: "When DBOS tries to recover workflows, it only recovers workflows whose version matches the current application version." The default version is "automatically computed from a hash of workflow source code." [O d6] Moving waiting workflows to new code ("auto-upgrade") is a paid feature. [O d7][O d8]
- A review pause of several days, during which the code changes, is normal for this project. A jobs table that asks "which stage is not done?" is not affected by code changes. [A]
- The stages are already idempotent and cached by input hash. That is the main thing replay would add. [A]
- The spending cap, per-page progress, cancel of running work and the review pause are custom code with every candidate. [A]
- Python 3.13 and one install command: `sqlite3` is in the standard library, so the loop adds no dependency. [A]

**Runner-up: Huey 3.x** — 3.6.0, 2026-12-29, MIT. [O pypi]

- "support for redis (or valkey/redict), postgres, sqlite, file-system, or in-memory storage." [O h3] SQLite now, Postgres or Redis later, same task code. [A]
- Verified features: retries with backoff, future-dated tasks, fixed-window rate limits, timeouts, groups and chords, process workers. [O h1][O h2][O h4]
- It wins if you would rather not write the claim, retry and wake-up code yourself, or when several worker machines arrive. It replaces the lowest layer of the loop, not the job state machine. [A]
- It loses on: one maintainer; no wait-for-signal; no progress; a running task cannot be stopped except by a timeout. [O h2][O h3][A]

**Third: DBOS Transact** — 3.9.0, 2026-12-18, MIT. [O pypi] It wins only if you want workflows written as code and either stay on one process or pay for Conductor. [A]

**Later, as a public service:** the same loop on Postgres with `FOR UPDATE SKIP LOCKED`, or Huey's `PostgresHuey`, or Procrastinate or PGQueuer (both MIT, both Postgres-only, verified below). [A]

## Candidates

### Durable-execution and workflow engines

**DBOS Transact (Python)** — `dbos`
- 3.9.0, 2026-12-18; 3.10.0 alphas on 2026-12-21. MIT. Python >= 3.10. 294 uploads in 2026. [O pypi] Repo: MIT, 1.8k stars. [O d10]
- Infra: a library. "There's no separate orchestration server and no infrastructure required besides Postgres." [O d11]
- SQLite: "This may be either Postgres or SQLite, though Postgres is recommended for production." "If no connection string is provided, DBOS uses a SQLite database" (default `sqlite:///[application_name].sqlite`). [O d1]
- The README, architecture page, queue page and production checklist speak only of Postgres. [O d10][O d11][O d2][O d12] Nothing read says whether several processes may share the SQLite file.
- Sleep: DBOS "saves the wakeup time in the database"; sleeps can be "even days, weeks, or months from now." [O d3]
- Retries: `retries_allowed=False, interval_seconds=1.0, max_attempts=3, backoff_rate=2.0, max_interval_seconds=3600`. [O d4]
- Queues: "Worker concurrency sets the maximum number of workflows from a queue that can run concurrently on a single DBOS process." Also a global limit and a rate limiter "limiting the number of functions that it can start in a given period." [O d2]
- Signals: `send` / `recv` ("All messages are persisted to the database") and `set_event` / `get_event`. [O d5]
- Status and cancel from code: `DBOS.list_workflows`, `cancel_workflow`, `resume_workflow`, `fork_workflow`, `list_workflow_steps`. [O d13]
- Recovery: "When an executor launches, it recovers its own `PENDING` workflows." [O d14]
- Paid parts: "DBOS Transact is free and open source". Pro $99/month, Teams $499/month, Enterprise custom. Suspension and auto-upgrade are listed under Pro. [O d8] The extensions ship as a separate package under another licence; "For production use, the Software License requires applications to connect to DBOS Conductor." [O d7]
- Conductor on one process is optional: "we strongly recommend connecting your application to Conductor." [O d15] Self-hosted Conductor "with a free license" allows "at most one executor per application". [O d9]
- CPU work: no text on processes. "Step timeouts are only supported for async steps". [O d4] You bring the process pool. [A]
- Health: company-backed, very frequent releases. [O pypi] No ownership change seen on the pages read; not searched for.
- Drawback: the free library fits one process; long pauses, code upgrades and several workers lead to the paid plan. [A]

**Temporal** — `temporalio` (SDK) 1.38.0, 2026-12-09. MIT. Python >= 3.11. 24 releases in 2026. [O pypi]
- Besides Python: a Temporal server. Server licence MIT, 25.4k stars. [O t3]
- Dev server: "Run a development Temporal Server on your local system." "The development server is not intended for production use." [O t1]
- Storage: "Cassandra, MySQL, and PostgreSQL are supported. SQLite is for development and testing only." [O t2]
- Features (timers, signals, queries, cancel, heartbeats, process-pool activities): [M].
- Drawback: a second binary and process on day one; a database-backed service later. [A]

**Prefect** — `prefect` 3.10.0, 2026-12-30. Apache-2.0. Python >= 3.11, < 3.16. 281 uploads in 2026. [O pypi]
- Besides Python: "a self-hosted Prefect server, backed by a database and a UI." SQLite is the default, "Recommended for lightweight, single-server deployments." PostgreSQL is "Best for production use, high availability, and multi-server deployments." [O p1]
- Server licence: [M] the server ships in the same Apache-2.0 package. Whether flows run with no server started: not verified.
- Retries, limits, pause for input, cancel: [M].
- Drawback: large dependency tree; data-pipeline shape. [A]

**Dagster** — `dagster` 1.13.35, 2026-12-18. Apache-2.0. Python >= 3.11, < 3.15. 62 releases in 2026. [O pypi]
- SQLite by default; webserver plus daemon. [M] Drawback: built for scheduled data assets, not per-request jobs. [A] Not re-checked.

**Hatchet** — `hatchet-sdk` 2.3.2, 2026-12-30. MIT. Python >= 3.11. 109 releases in 2026. [O pypi]
- Besides Python: engine and API server plus "PostgreSQL for storing workflow state and metadata"; RabbitMQ optional. [O ha1]
- Local run: `hatchet server start`, which "requires Docker installed locally to work". [O ha2] Server licence MIT, 8.7k stars. [O ha2]
- Drawback: Docker and Postgres for every new user. [A]

**Inngest** — `inngest` 0.5.21, 2026-12-18. Python >= 3.10. 12 releases in 2026. [O pypi]
- Besides Python: the Inngest server. "The Inngest CLI is a single binary that includes all Inngest services". Defaults: "Use SQLite for persistence. The default database is located at `./.inngest/main.db`." and "Use an in-memory Redis server for the queue and state store." [O i1]
- Limit: the SQLite setup "does not support scaling beyond a single node." [O i1]
- Licence: "The Inngest server and CLI are available under the Server Side Public License and delayed open source publication (DOSP) under Apache 2.0." "All Inngest SDKs are all available under the Apache 2.0 license." [O i2]
- Drawback: a non-Python server installed by npm, curl or Docker; server licence is not open source. [A]

**Restate** — `restate-sdk` 1.6.0, 2026-12-09. Python >= 3.11. 28 releases in 2026. [O pypi]
- Besides Python: `restate-server`. "Restate is a single self-contained binary. No external dependencies needed." Installed by Homebrew, npm, download or Docker. [O r1]
- Server licence: "Business Source License 1.1"; Change Date "4 years after release"; Change License "Apache License, Version 2.0". [O r2] SDK licence: [M] MIT.
- Drawback: a second binary to install; source-available server. [A]

### Task queues

**Huey** — `huey` 3.6.0, 2026-12-29. MIT. 23 releases in 2026. [O pypi]
- Maintainer: one account (`coleifer`); 6.1k stars; 1,326 commits. [O h3]
- The 3 line: "The 3.0 release of Huey is API-compatible with the previous versions." 3.0.0 added `chord()`, `group()`, task `timeout`, fixed-window `rate_limit()`; dropped Python 2. 3.1.0 added `PostgresHuey`. 3.3.0 added `retry_backoff`. 3.5.0 changed `RetryTask` and `CancelExecution` behaviour. [O h6][O h5]
- SQLite is still there: "Huey that utilizes sqlite3 for queue and result storage. Only requirement is the standard library sqlite3 module." [O h1] 3.5.0 to 3.5.2 fixed forked-worker deadlocks and "database is locked" errors with several processes. [O h5]
- Postgres: "Huey that utilizes PostgreSQL for queue, schedule and result storage. Requires psycopg 3.2 or newer." [O h1]
- Retries: `retries`, `retry_delay`, and `retry_backoff`, a "multiplier applied to the delay after each failed attempt". [O h1]
- Far-future tasks: `eta` is "the time at which the function should be executed"; "The consumer adds the message to a schedule." [O h1][O h2] That the SQLite schedule survives a restart: [M], no quote found.
- Rate limit: "Simple fixed-window rate-limiting for tasks." Which storages support it is not stated. [O h1]
- Locking: the lock "prevents multiple invocations of a task from running concurrently." Lock `ttl` is "Supported by the redis storages and ignored by memory storage. Others raise NotImplementedError." [O h2][O h1]
- Results: "By default the result store will delete a task's return value after the value has been successfully read." `preserve=True` keeps it. [O h1]
- Cancel: "Any task can be canceled ("revoked"), provided the task has not started executing yet." [O h2]
- Workers: process is "a good choice for tasks that perform CPU-intensive work." "Multiprocess support is not available for Windows." [O h4] It forks workers [O h5]; fork with PyTorch on macOS is a known risk. [M]
- Needs its consumer process; no other service with SQLite. [A]
- Drawback: one maintainer; you still write the job state machine, progress, budget and pause. [A]

**Procrastinate** — `procrastinate` 3.12.0, 2026-11-19. MIT. Python >= 3.11. 10 releases in 2026. [O pypi]
- Postgres-only confirmed: "an open-source Python 3.11+ distributed task processing library" "leveraging PostgreSQL 13+ to store task definitions, manage locks and dispatch tasks". No other database is mentioned. MIT badge. [O pr1]
- "It supports periodic tasks, retries, arbitrary task locks etc." [O pr1] Cancel and abort: [M].
- Drawback: needs Postgres, so not for the laptop phase. [A]

**PGQueuer** — `pgqueuer` 2.5.0, 2026-12-25. MIT. Python >= 3.11. 23 releases in 2026. [O pypi]
- Postgres-only confirmed: "PgQueuer targets Python 3.11+ and PostgreSQL 14+." "PgQueuer is MIT licensed." 1.6k stars. [O pg1]
- An in-memory mode exists for tests; it "has no durability or multi-process coordination." [O pg1]
- Concurrency limits and `execute_after` deferral are in the README; rate limiting is not mentioned there. [O pg1]
- Drawback: needs Postgres. [A]

**Celery** — 5.7.0, 2026-11-05. BSD-3-Clause. Python >= 3.10. [O pypi] Needs a broker; weak at long delays; no wait-for-signal. [M]
**Dramatiq** — 2.2.1, 2026-09-02. LGPLv3+. Python >= 3.10. [O pypi] Redis or RabbitMQ. [M] LGPL may matter for the project's own licence. [A]
**RQ** — 3.1.0, 2026-12-10. BSD-2-Clause. Python >= 3.10. [O pypi] Redis or Valkey only. [M]
**arq** — 0.28.0, 2026-04-16. MIT. "Job queues in python with asyncio and redis". Two releases in 2026. [O pypi] Maintenance-only: [M].
**SAQ** — 0.26.5, 2026-10-29. MIT. "Distributed Python job queue with asyncio and redis". [O pypi] Postgres backend also exists. [M]
**Taskiq** — 0.13.0, 2026-09-26. MIT. Python >= 3.10, < 4. [O pypi] Broker plug-ins; `taskiq-sqlite` is a 404 on PyPI. [O pypi]
- For all six: this machine has Redis, but a new user would have to install it. That breaks the one-command goal. [A] Features not re-checked.

### SQLite-backed libraries found by search

- **Edda** — `edda-framework` 0.22.0, 2026-12-05. MIT. Python >= 3.12. 21 releases in 2026. [O pypi] "Lightweight durable execution framework - no separate server required". SQLite for development and single process; for several processes you "must use PostgreSQL or MySQL". 13 stars. [O e1] Too small to depend on. [A]
- **cairnq** — 0.16.0, 2026-12-14. MIT. All 16 releases in 2026. [O pypi] "A SQLite-first, cross-language, storage-centered durable task runtime"; "No broker, no HTTP — and on SQLite, no server at all."; Postgres for many hosts with `FOR UPDATE SKIP LOCKED`; leases with heartbeat, progress, cooperative cancel. 0 stars. [O c1] Same design as the recommended loop; read it as a reference, do not depend on it. [A]
- **simplebroker** — 8.8.2, 2026-11-11. MIT. 90 releases in 2026. "A lightweight message queue backed by SQLite". [O pypi] A message queue, not a job runner. [A]
- **qler** — 0.6.1, 2026-11-20. MIT. Python >= 3.12. 4 releases. "Async-first background job queue for Python, built on SQLite via sqler". [O pypi] Not read further.
- **litequeue** — 0.14, 2026-07-31. MIT. "Simple queue built on top of SQLite". [O pypi] A queue table only. [M]
- **Satay** 0.2.0 (2026-09-20, Apache-2.0), **python-durable** 0.2.3 (2026-03-11, MIT), **pyergon** 0.8.1 (2026-01-18), **py-orchestrate** 1.0.2 (2026-03-18, MIT). [O pypi] Small SQLite-based durable-execution projects [S] https://pypi.org/project/satay/ https://pypi.org/project/python-durable/ https://pypi.org/project/pyergon/ https://pypi.org/project/py-orchestrate/ — none read further.
- **Gravtory** — 1.0.0, 2026-04-16, one release, "AGPL-3.0-or-later OR Commercial". [O pypi] Licence rules it out for most uses. [A]
- **Other Postgres-only newcomers**: Oban for Python (`oban` 0.8.1, 2026-12-12, Apache-2.0, "backed by PostgreSQL"), Absurd (`absurd-sdk` 0.5.1, 2026-10-20, Apache-2.0, "PostgreSQL-based durable task execution"). [O pypi]
- **Dropped as inactive**: `persist-queue` (last 2025-10-25), `pinion-queue` (2025-09-09), `simplepyq` (2025-06-12), `dramatiq-pg` (2024-07-24), `taskiq-pg` (2025-03-06). [O pypi]

### No library: in-house loop over SQLite

- Infra: none. Standard-library `sqlite3`, WAL mode, one worker process next to the API process. [A]
- Long waits: a job row with `state = waiting` plus `wake_at` or `waiting_for`. [A]
- Retries: attempt count and `next_attempt_at` on the stage row. [A]
- Rate limit and concurrency cap: an asyncio semaphore plus a token bucket in the worker. Per process only. [A]
- Spending cap: a ledger table, checked before each paid call. [A]
- Progress: `done/total` on the stage row. Cancel: a flag checked between pages; stop the process pool for OCR. [A]
- CPU work: `ProcessPoolExecutor` with the spawn start method; load the OCR model once per process. [A]
- Drawback: you own the crash-recovery edge cases and there is no dashboard. [A]

## Answer 1 — Which run with only `pip install` and a local file, and also scale?

- **DBOS: yes on the laptop, with a paid step on the server.** "This may be either Postgres or SQLite, though Postgres is recommended for production." [O d1] Server needs Postgres only, no own service. [O d11] More than one process needs Conductor "for correct workflow recovery". [O d9]
- **Huey: yes.** "Only requirement is the standard library sqlite3 module." [O h1] Later: `PostgresHuey` or Redis. [O h1] It is a queue, not a workflow engine.
- **In-house loop: yes by construction.** Several machines means moving the table to Postgres. [A]
- **Edda and cairnq: yes on paper**, with the same SQLite-then-Postgres story, but 13 and 0 stars. [O e1][O c1]
- **Prefect: partly.** SQLite is the default and fine for "lightweight, single-server deployments", but there is a server process. [O p1]
- **Temporal: no.** "SQLite is for development and testing only." [O t2]
- **Inngest: no.** Single binary with SQLite, not a pip install, one node only. [O i1]
- **Restate: no.** Single binary with no dependencies, but not a pip install, and BSL. [O r1][O r2]
- **Hatchet: no.** Postgres, and Docker for the local command. [O ha1][O ha2]
- **Procrastinate, PGQueuer, Oban, Absurd: no.** Postgres only. [O pr1][O pg1][O pypi]
- **Celery, Dramatiq, RQ, arq, SAQ, Taskiq: no.** A broker is needed. [M], and [O pypi] summaries for arq and SAQ.

## Answer 2 — What does a durable-execution engine add here?

Already covered by the project's own design: [A]

- Skipping finished work after a crash (the input-hash cache).
- Safe re-runs (stages are idempotent).

What DBOS would still add, verified:

- Recovery of interrupted workflows on restart of the same process. [O d14]
- One-line durable sleep, and messages and events stored in the database. [O d3][O d5]
- Queues with per-process and global concurrency caps and a rate limiter. [O d2]
- List, cancel, resume and fork calls. [O d13]

What it costs, verified:

- Workflow code must "invoke the same steps with the same inputs in the same order." [O d3]
- Waiting work is bound to a code version unless you pin the version yourself or pay for auto-upgrade. [O d6][O d8]
- A free-tier wait holds a thread and maybe a queue slot. [O d3]
- A second record of what is done, next to the on-disk cache. [A]
- A dashboard and multi-process recovery only through paid Conductor. [O d8][O d9]

What is lost with the simplest option (the in-house loop): [A]

- Work spread over several machines. SQLite keeps you on one.
- Limits that hold across processes. In-process limits hold only inside one worker.
- Proven handling of rare crash windows. You test them yourself.
- Any dashboard.
- Nothing needed for single-Mac use today.

One crash window that no candidate closes: the process dies after a batch is submitted to the LLM API and before its id is saved. A retry then pays twice. DBOS steps are tried "at least once" [O d3], so it has the same gap. Save a marker first and look up recent batches at the provider on recovery. [A]

## Answer 3 — Recommendation, upgrade path, what to design today

Now: [A]

- One worker process beside the API process, one SQLite file in WAL mode.
- Tables: `jobs` (state, stage, wake time, waiting-for, cancel flag, lease owner, lease expiry), `stage_runs` (job, stage, input hash, attempt, next attempt time, done/total, error), `spend` (job, amount, time).
- Loop: claim a runnable job in a write transaction, run the next stage that is not done, update, release. On start, take over jobs with an expired lease.
- Batch wait: save the batch id, set `waiting` with a wake time, poll with growing intervals.
- Review: set `waiting_for = review`; the "approve" endpoint clears it.
- OCR in a spawn-based process pool. All LLM calls through one client object that holds the semaphore, the token bucket and the budget check.

Later: [A]

- Step 1: same loop on Postgres, claim with `FOR UPDATE SKIP LOCKED`, several workers.
- Step 2, only if the claim and retry code becomes a burden: put Huey (`PostgresHuey`), Procrastinate or PGQueuer under the interface. Keep the jobs table as the source of truth.
- DBOS only if workflow-as-code becomes attractive and its paid plan is acceptable.
- Move rate limiting and the spend check into the database once more than one worker calls the hosted API.

Design today so the switch is cheap: [A]

```python
class StageContext(Protocol):
    def progress(self, done: int, total: int) -> None: ...
    def check_cancelled(self) -> None: ...            # raises if cancelled
    def charge(self, amount_usd: float) -> None: ...  # raises if over the cap

class JobRunner(Protocol):
    def submit(self, book_id: str, options: dict) -> str: ...   # returns job id
    def enqueue_stage(self, job_id: str, stage: str) -> None: ...
    def wait_until(self, job_id: str, wake_at: datetime) -> None: ...
    def wait_for_signal(self, job_id: str, name: str) -> None: ...
    def signal(self, job_id: str, name: str, payload: dict) -> None: ...
    def cancel(self, job_id: str) -> None: ...
    def status(self, job_id: str) -> JobStatus: ...
```

- Stage functions take a book folder, a config and a `StageContext`. They never import the runner.
- The API layer calls only `JobRunner` and never reads the runner's tables.
- Keep the stage order as data (a list), not as one long function.
- Keep SQL plain so the move to Postgres is a driver change.
- Give every paid call a saved marker or idempotency key.
- Write a test that kills the worker at each stage boundary and during a wait, then restarts it.

## Sources

- d1 https://docs.dbos.dev/python/reference/configuration
- d2 https://docs.dbos.dev/python/tutorials/queue-tutorial
- d3 https://docs.dbos.dev/python/tutorials/workflow-tutorial
- d4 https://docs.dbos.dev/python/tutorials/step-tutorial
- d5 https://docs.dbos.dev/python/tutorials/workflow-communication
- d6 https://docs.dbos.dev/python/tutorials/upgrading-workflows
- d7 https://docs.dbos.dev/enterprise-extensions
- d8 https://www.dbos.dev/dbos-pricing
- d9 https://docs.dbos.dev/faq.md
- d10 https://github.com/dbos-inc/dbos-transact-py
- d11 https://docs.dbos.dev/architecture.md
- d12 https://docs.dbos.dev/production/checklist
- d13 https://docs.dbos.dev/python/tutorials/workflow-management
- d14 https://docs.dbos.dev/production/workflow-recovery.md
- d15 https://docs.dbos.dev/conductor/overview
- h1 https://huey.readthedocs.io/en/latest/api.html (first 100,000 characters read)
- h2 https://huey.readthedocs.io/en/latest/guide.html
- h3 https://github.com/coleifer/huey
- h4 https://huey.readthedocs.io/en/latest/consumer.html
- h5 https://raw.githubusercontent.com/coleifer/huey/master/CHANGELOG.md
- h6 https://huey.readthedocs.io/en/latest/changes.html
- t1 https://docs.temporal.io/cli/server
- t2 https://docs.temporal.io/temporal-service/persistence
- t3 https://github.com/temporalio/temporal
- p1 https://www.prefect.io/docs/v3/concepts/server
- ha1 https://docs.hatchet.run/self-hosting
- ha2 https://github.com/hatchet-dev/hatchet
- i1 https://www.inngest.com/docs/self-hosting
- i2 https://github.com/inngest/inngest
- r1 https://docs.restate.dev/installation
- r2 https://raw.githubusercontent.com/restatedev/restate/main/LICENSE
- pr1 https://procrastinate.readthedocs.io/en/stable/
- pg1 https://github.com/janbjorge/pgqueuer
- e1 https://github.com/i2y/edda
- c1 https://github.com/Jannchie/cairnq

## Not verified

- **DBOS on SQLite in detail**: no page says whether queues, rate limits and messaging behave the same on SQLite, or whether several processes may share the file. Only the configuration reference mentions SQLite.
- **DBOS without the paid package**: what `suspend=True` does when the extensions are not installed; the length and limits of the free trial; terms of the "free license" for self-hosted Conductor.
- **Huey**: that scheduled tasks on SQLite survive a restart (likely, no quote); which storages support `rate_limit`; behaviour of forked workers with PyTorch on macOS; the last third of the API page.
- **Prefect**: whether flows run with no server started; that the server is in the Apache-2.0 package.
- **Dagster, Celery, Dramatiq, RQ, arq, SAQ, Taskiq**: only PyPI data checked. Their feature and infrastructure lines are still [M].
- **Feature lists marked [M]** for Temporal, Prefect, Procrastinate (cancel and abort).
- **SDK licences** of `inngest` (README says Apache 2.0 for SDKs; PyPI field empty), `restate-sdk` and `resonate-sdk`.
- **2026 ownership changes**: no dedicated search. Nothing seen on the pages read.
- **GitHub release pages**: none showed dates. Versions and dates are PyPI upload dates.
- **Small SQLite projects** (qler, Satay, python-durable, pyergon, py-orchestrate, simplebroker): PyPI data and search snippets only.
- **Python 3.13**: every package's declared range includes 3.13 where a range is declared [O pypi]; Huey declares none. Nothing was installed or run.
- **Quote wording**: pages were read through an extracting fetch tool. Wording may differ slightly from the live page.
