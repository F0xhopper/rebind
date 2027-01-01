"""Kraken, a conventional OCR engine on this machine. Makes visible mistakes, cannot invent text, knows where words sit."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from lxml import etree

from ..errors import EngineNotReady
from ..settings import MODELS

OLD, MODERN = "catmus-print-fondue-large.mlmodel", "ppocrv6-medium.safetensors"


def program() -> str | None:
    beside = Path(sys.executable).with_name("kraken")
    return str(beside) if beside.exists() else shutil.which("kraken")


def ready(model: str) -> str | None:
    """What is missing, if anything."""
    if not program():
        return "Kraken is not installed (pip install 'rebind[kraken]')."
    if not (MODELS / model).exists():
        return f"The Kraken model {model} is missing. Run `rebind setup`."
    return None


def parse_alto(path: Path) -> list[dict]:
    lines = []
    for ln in etree.parse(str(path), etree.XMLParser(resolve_entities=False, no_network=True)).iter("{*}TextLine"):
        words, boxes = [], []
        for s in ln.iter("{*}String"):
            text = (s.get("CONTENT") or "").strip()
            if text:
                x, y = float(s.get("HPOS") or 0), float(s.get("VPOS") or 0)
                box = [round(x), round(y), round(x + float(s.get("WIDTH") or 0)), round(y + float(s.get("HEIGHT") or 0))]
                boxes.append(box)
                words.append({"text": text, "box": box, "conf": round(float(s.get("WC") or 0), 3)})
        if words:
            lines.append(
                {
                    "id": f"l{len(lines):03d}",
                    "words": words,
                    "box": [
                        min(x[0] for x in boxes),
                        min(x[1] for x in boxes),
                        max(x[2] for x in boxes),
                        max(x[3] for x in boxes),
                    ],
                }
            )
    return lines


def read_pages(pages: list[tuple[int, Path]], model: str, save: Callable[[int, dict], None], check: Callable[[], None]) -> None:
    """Read pages in a few processes that each load the model once. Every page is handed to save() as soon as it is done."""
    missing = ready(model)
    if missing:
        raise EngineNotReady(missing)
    exe = program()
    assert exe
    workers = min(4, max(1, (os.cpu_count() or 4) // 3), len(pages))
    threads = max(1, (os.cpu_count() or 4) // workers)
    env = {**os.environ, "OMP_NUM_THREADS": str(threads)}
    with tempfile.TemporaryDirectory(prefix="rebind-kraken-") as tmp:
        procs, left = [], dict(pages)
        try:
            for w in range(workers):
                mine = pages[w::workers]
                args = [x for n, p in mine for x in ("-i", str(p), str(Path(tmp, f"{n}.xml")))]
                log = open(Path(tmp, f"log{w}"), "wb")  # noqa: SIM115
                procs.append(
                    (
                        subprocess.Popen(
                            [
                                exe,
                                "--threads",
                                str(threads),
                                "-a",
                                *args,
                                "segment",
                                "-bl",
                                "ocr",
                                "-m",
                                str(MODELS / model),
                                "-B",
                                "16",
                            ],
                            stdout=log,
                            stderr=log,
                            env=env,
                        ),
                        log,
                    )
                )
            while left:
                check()
                running = any(p.poll() is None for p, _ in procs)
                for n in list(left):
                    out = Path(tmp, f"{n}.xml")
                    if out.exists():
                        try:
                            lines = parse_alto(out)
                        except etree.XMLSyntaxError:
                            continue  # still being written
                        save(n, {"engine": "kraken", "model": model, "lines": lines})
                        del left[n]
                if not running and left:
                    bad = sorted(left)
                    still = [n for n in bad if not Path(tmp, f"{n}.xml").exists()]
                    if not still:
                        continue
                    if len(pages) > 1:  # one bad page must not take its neighbours with it
                        for n in still:
                            read_pages([(n, left[n])], model, save, check)
                        return
                    tail = Path(tmp, "log0").read_text(errors="replace")[-300:]
                    save(still[0], {"engine": "kraken", "model": model, "lines": [], "error": tail})
                    return
                time.sleep(0.3)
        finally:
            for p, log in procs:
                if p.poll() is None:
                    p.terminate()
                    try:
                        p.wait(10)
                    except subprocess.TimeoutExpired:
                        p.kill()
                log.close()
