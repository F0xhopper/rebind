"""The six tests in docs/API.md that say when the API is done, and the edges around them."""

from __future__ import annotations

import io
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import fake
from rebind import library
from rebind.api.app import create_app
from rebind.jobs.worker import work_once


@pytest.fixture
def api(work, engines):
    app = create_app(work, token="")
    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        c.queue, c.work, c.fakes = app.state.queue, work, engines
        yield c


def drain(api) -> None:
    while work_once(api.queue, "test"):
        pass


def add(api, scans, **headers) -> str:
    r = api.post("/v1/books", json={"source": {"type": "path", "path": str(scans)}}, headers=headers)
    assert r.status_code == 202, r.text
    return r.json()["id"]


def ready(api, scans) -> str:
    b = add(api, scans)
    drain(api)
    assert api.get(f"/v1/books/{b}").json()["state"] == "ready"
    r = api.patch(
        f"/v1/books/{b}",
        json={"details": {"title": "The Forest Road", "author": "Jane Example", "year": 1901, "confirmed": True}},
    )
    assert r.status_code == 200 and r.json()["details"]["confirmed"]
    return b


def run(api, b, **more):
    return api.post(f"/v1/books/{b}/run", json={"cap_usd": 5, **more})


def test_a_book_from_start_to_finish(api, scans):
    b = ready(api, scans)
    assert run(api, b).status_code == 202
    assert api.get(f"/v1/books/{b}").json()["state"] == "running"
    drain(api)
    s = api.get(f"/v1/books/{b}").json()
    assert (
        s["state"] == "built"
        and s["open_items"] == 0
        and s["cost"]["spent_usd"] > 0
        and all(x["state"] == "done" for x in s["stages"])
    )
    epub = api.get(f"/v1/books/{b}/files/epub")
    assert epub.headers["content-type"] == "application/epub+zip" and zipfile.ZipFile(io.BytesIO(epub.content)).testzip() is None
    assert api.get(f"/v1/books/{b}/cover").content[:2] == b"\xff\xd8"
    assert len(api.get(f"/v1/books/{b}/structure").json()["outline"]) == 2
    page = api.get(f"/v1/books/{b}/pages/3").json()
    assert page["printed"] == "1" and page["lines"][0]["label"] == "chapter_heading"
    assert api.get(f"/v1/books/{b}/pages/3/image?box=0,0,200,100").headers["content-type"] == "image/jpeg"
    assert "<h1>" in api.get(f"/v1/books/{b}/files/report").text


# 1
@pytest.mark.parametrize("stage", ["collect", "read", "settle", "label", "build"])
def test_a_killed_worker_loses_nothing(work, scans, engines, stage):
    engines.misread = {}
    app = create_app(work, token="")
    q = app.state.queue
    book = library.create(str(scans), work)
    q.add(book.id, "run", {"cap_usd": 5})
    env = {**os.environ, "FAKE_SLOW": "0.15", "PYTHONPATH": str(Path(fake.__file__).parent)}
    start = lambda: subprocess.Popen([sys.executable, fake.__file__, str(work)], env=env)  # noqa: E731
    p = start()
    try:
        end = time.time() + 30
        while time.time() < end and not any(e["kind"] == "stage" and e["stage"] == stage for e in book.events()):
            time.sleep(0.02)
        time.sleep(0.1)
        p.send_signal(signal.SIGKILL)
        p.wait()
        with q.sessions.begin() as s:  # do not sit out the lease
            from rebind.jobs.db import Job

            j = s.get(Job, 1)
            if j.state == "running":
                j.lease_until = 0
        saved = {f.stem for f in book.path("readings", "first").glob("*.json")}
        before = (
            [json.loads(x)["what"] for x in book.path("spend.jsonl").read_text().splitlines()]
            if book.path("spend.jsonl").exists()
            else []
        )
        p = start()
        end = time.time() + 40
        while time.time() < end and q.last(book.id).state != "done":
            assert q.last(book.id).state != "failed", q.last(book.id).error
            time.sleep(0.05)
        assert q.last(book.id).state == "done"
        again = [json.loads(x)["what"] for x in book.path("spend.jsonl").read_text().splitlines()][len(before) :]
        assert not {f"read {int(n)}" for n in saved} & set(again)
        assert list(book.path("out").glob("*.epub"))
        assert [e["n"] for e in book.events()] == list(range(1, len(book.events()) + 1))
    finally:
        p.kill()
        p.wait()


# 2
def test_the_same_key_twice_creates_one_book(api, scans):
    one = add(api, scans, **{"Idempotency-Key": "abc"})
    assert add(api, scans, **{"Idempotency-Key": "abc"}) == one
    assert len(api.get("/v1/books").json()["books"]) == 1
    other = api.post(
        "/v1/books", json={"source": {"type": "path", "path": str(scans.parent)}}, headers={"Idempotency-Key": "abc"}
    )
    assert other.status_code == 422 and other.json()["code"] == "idempotency_mismatch"


# 3
def test_no_credit_pauses_the_book_without_retries(api, scans):
    b = ready(api, scans)
    api.fakes.credit_after = 0
    run(api, b)
    drain(api)
    s = api.get(f"/v1/books/{b}").json()
    assert (s["state"], s["reason"]) == ("paused", "provider_credit")
    assert len(api.fakes.calls) <= 8  # those already in flight together, and not one more
    api.fakes.credit_after = None
    run(api, b)
    drain(api)
    assert api.get(f"/v1/books/{b}").json()["state"] == "built"


# 4
def test_an_unread_page_fails_the_book_and_names_the_page(api, scans):
    b = ready(api, scans)
    api.fakes.unread = {4}
    run(api, b)
    drain(api)
    s = api.get(f"/v1/books/{b}").json()
    assert s["state"] == "failed" and s["error"]["code"] == "page_unread" and s["error"]["pages"] == [4] and s["files"] == []


# 5
def test_review_then_build_costs_nothing(api, scans):
    b = ready(api, scans)
    api.fakes.slips, api.fakes.judge = {"torrent": "current"}, lambda a, c: ("?", "")
    run(api, b)
    drain(api)
    items = api.get(f"/v1/books/{b}/review").json()["items"]
    item = next(i for i in items if i["now"].startswith("current"))
    assert api.get(item["image"]).status_code == 200
    r = api.post(f"/v1/books/{b}/review/{item['id']}", json={"decision": "text", "text": "torrent,"})
    assert r.status_code == 200 and r.json()["open_items"] == len(items) - 1
    paid = len(api.fakes.calls)
    assert api.post(f"/v1/books/{b}/build").status_code == 202
    drain(api)
    assert len(api.fakes.calls) == paid and api.get(f"/v1/books/{b}").json()["open_items"] == 0
    body = zipfile.ZipFile(io.BytesIO(api.get(f"/v1/books/{b}/files/epub").content))
    assert "became a torrent," in "".join(body.read(n).decode() for n in body.namelist() if n.endswith(".xhtml"))


# 6
@pytest.mark.parametrize(
    "headers",
    [{"Origin": "https://evil.example"}, {"Host": "evil.example"}, {"Origin": "null"}, {"Sec-Fetch-Site": "cross-site"}],
)
def test_requests_from_elsewhere_are_refused(api, headers):
    r = api.get("/v1/books", headers=headers)
    assert r.status_code == 403 and r.json()["code"] == "not_local"


def test_local_pages_are_allowed(api):
    assert api.get("/v1/books", headers={"Origin": "http://localhost:3000"}).status_code == 200


def test_a_token_is_needed_when_one_is_set(work):
    with TestClient(create_app(work, token="secret")) as c:
        assert c.get("/v1/books").status_code == 401
        assert c.get("/v1/books", headers={"Authorization": "Bearer secret"}).status_code == 200


def test_order_of_things(api, scans):
    b = add(api, scans)
    assert run(api, b).json()["code"] == "wrong_state"
    drain(api)
    assert run(api, b).json()["code"] == "details_not_confirmed"
    assert api.post(f"/v1/books/{b}/build").json()["code"] == "wrong_state"
    assert api.get(f"/v1/books/{b}/files/epub").status_code == 409
    assert run(api, b, accept_details=True).status_code == 202
    assert run(api, b, accept_details=True).json()["code"] == "wrong_state"
    assert api.post(f"/v1/books/{b}/cancel").json()["state"] == "paused"
    s = api.get(f"/v1/books/{b}").json()
    assert (s["state"], s["reason"]) == ("paused", "cancelled")
    run(api, b, accept_details=True)
    drain(api)
    s = api.get(f"/v1/books/{b}").json()
    assert s["state"] == "built" and s["details"]["title"] == "The Forest Road"
    assert api.post(f"/v1/books/{b}/run", json={"cap_usd": 0.0001, "accept_details": True}).json()["code"] == "cap_too_low"


def test_upload_and_delete(api, scans):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for f in scans.iterdir():
            z.write(f, f.name)
    r = api.put("/v1/books/upload?filename=../../my book.cbz", content=buf.getvalue(), headers={"Idempotency-Key": "u"})
    b = r.json()["id"]
    assert (
        api.put("/v1/books/upload?filename=../../my book.cbz", content=buf.getvalue(), headers={"Idempotency-Key": "u"}).json()[
            "id"
        ]
        == b
    )
    assert len(list(api.work.glob("*/book.toml"))) == 1
    drain(api)
    s = api.get(f"/v1/books/{b}").json()
    assert s["state"] == "ready" and s["pages"]["total"] == len(fake.PAGES) and s["source"]["name"] == "my book.cbz"
    assert api.delete(f"/v1/books/{b}").json()["code"] == "confirm_needed"
    assert api.delete(f"/v1/books/{b}?confirm={b}").status_code == 204
    assert api.get(f"/v1/books/{b}").status_code == 404 and not (api.work / b).exists()


def test_bad_requests(api, scans):
    for url, code in (
        ("https://books.google.com/books?id=x", "source_not_supported"),
        ("file:///etc/passwd", "source_not_supported"),
    ):
        assert api.post("/v1/books", json={"source": {"type": "link", "url": url}}).json()["code"] == code
    assert api.get("/v1/books/..%2f..%2fetc").status_code == 404
    assert api.put("/v1/books/upload?filename=x.exe", content=b"MZ").json()["code"] == "file_unreadable"
    b = ready(api, scans)
    assert api.get(f"/v1/books/{b}/pages/999").status_code == 404
    assert (
        api.post(
            f"/v1/books/{b}/corrections", json={"action": "label", "page": 3, "box": [0, 0, 9, 9], "now": "nonsense"}
        ).status_code
        == 422
    )
    c = api.post(f"/v1/books/{b}/corrections", json={"action": "metadata", "was": "author", "now": "X"})
    assert c.status_code == 201
    assert api.delete(f"/v1/books/{b}/corrections/{c.json()['number']}").status_code == 204
    assert api.patch(f"/v1/books/{b}/cover", json={"style": "scan", "page": 1}).json()["style"] == "page"


def test_events_resume(work, scans, engines):
    """Against a real server, because the test client cannot leave an endless stream."""
    import httpx
    import uvicorn

    book = library.create(str(scans), work)
    for i in range(5):
        book.event("note", text=str(i))
    server = uvicorn.Server(uvicorn.Config(create_app(work, token=""), port=0, log_level="error"))
    import threading

    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.02)
    port = server.servers[0].sockets[0].getsockname()[1]
    got = []
    with httpx.stream(
        "GET", f"http://127.0.0.1:{port}/v1/books/{book.id}/events", headers={"Last-Event-ID": "3"}, timeout=10
    ) as r:
        for line in r.iter_lines():
            if line.startswith("id: "):
                got.append(int(line[4:]))
            if len(got) == 2:
                break
    server.should_exit = True
    assert got == [4, 5]


def test_health_and_engines(api):
    assert api.get("/v1/health").json()["api"] == "ok"
    assert {"claude", "rapidocr"} <= {e["name"] for e in api.get("/v1/engines").json()["engines"]}
    assert "/v1/books/{ident}/run" in api.get("/v1/openapi.json").json()["paths"]


def test_a_light_worker_leaves_reading_to_others(api, scans):
    b = ready(api, scans)
    run(api, b)
    assert not work_once(api.queue, "light", light=True)
    other = add(api, scans)
    assert work_once(api.queue, "light", light=True)
    assert api.get(f"/v1/books/{other}").json()["state"] == "ready" and api.get(f"/v1/books/{b}").json()["state"] == "running"


def test_a_worker_told_to_stop_hands_its_job_back(work, scans, engines):
    q = create_app(work, token="").state.queue
    book = library.create(str(scans), work)
    q.add(book.id, "run", {"cap_usd": 5})
    env = {**os.environ, "FAKE_SLOW": "0.3", "PYTHONPATH": str(Path(fake.__file__).parent)}
    p = subprocess.Popen([sys.executable, fake.__file__, str(work)], env=env)
    end = time.time() + 30
    while time.time() < end and not any(e["kind"] == "stage" and e["stage"] == "read" for e in book.events()):
        time.sleep(0.02)
    p.terminate()
    assert p.wait(10) == 0
    assert (q.last(book.id).state, q.last(book.id).tries) == ("queued", 0)


def test_one_request_makes_a_finished_book(api, scans):
    r = api.post("/v1/books", json={"source": {"type": "path", "path": str(scans)}, "run": {"cap_usd": 5}})
    assert r.status_code == 202
    work_once(api.queue, "w")
    b = api.get(f"/v1/books/{r.json()['id']}").json()
    assert (b["state"], b["details"]["title"]) == ("built", "The Forest Road")
    assert api.get(f"/v1/books/{b['id']}/files/epub").status_code == 200


def test_one_upload_makes_a_finished_book(api, scans, tmp_path):
    z = tmp_path / "b.zip"
    with zipfile.ZipFile(z, "w") as f:
        for p in sorted(scans.iterdir()):
            f.write(p, p.name)
    r = api.put("/v1/books/upload?filename=b.zip&cap_usd=5", content=z.read_bytes())
    work_once(api.queue, "w")
    assert api.get(f"/v1/books/{r.json()['id']}").json()["state"] == "built"


def test_a_book_can_be_finished_for_free_when_the_money_runs_out(api, scans, engines):
    engines.misread = {"bridge": "hridge", "lantern": "lantem", "forest": "forcst", "stone": "stonc"}
    b = ready(api, scans)
    run(api, b)
    drain(api)
    book = library.find(b, api.work)
    spent = book.spent()
    for folder in ("decisions", "labels", "text", "out"):
        shutil.rmtree(book.path(folder), ignore_errors=True)
    book.path("stages", "build.json").unlink()
    r = api.post(f"/v1/books/{b}/run", json={"cap_usd": 5, "accept_details": True, "free": True})
    assert r.status_code == 202
    drain(api)
    s = api.get(f"/v1/books/{b}").json()
    assert s["state"] == "built" and book.spent() == spent and s["open_items"] >= 0
    kept = [x for p in book.path("decisions").glob("0*.json") for x in json.loads(p.read_text())]
    assert all(x["answer"] != "none" for x in kept)  # a later run may still ask
