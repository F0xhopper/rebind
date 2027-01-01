"""The offline reader: a vision model served on this machine by llama.cpp's llama-server. Clean modern print only."""

from __future__ import annotations

import base64
import os
from pathlib import Path

import httpx

from ..errors import EngineNotReady

URL = os.environ.get("REBIND_LOCAL_URL", "http://127.0.0.1:8118")


def ready() -> str | None:
    try:
        httpx.get(f"{URL}/health", timeout=3).raise_for_status()
        return None
    except httpx.HTTPError:
        return f"No llama-server is answering at {URL}."


def read_page(path: Path) -> dict:
    image = "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode()
    body = {
        "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": image}}]}],
        "temperature": 0.2,
        "top_p": 0.9,
        "max_tokens": 6000,
    }
    try:
        r = httpx.post(f"{URL}/v1/chat/completions", json=body, timeout=900)
        r.raise_for_status()
    except httpx.HTTPError as e:
        raise EngineNotReady(f"The local reader at {URL} did not answer. Start llama-server with the LightOnOCR model.") from e
    d = r.json()
    return {"model": d.get("model", "local"), "text": d["choices"][0]["message"]["content"]}
