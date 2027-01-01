"""Books published through IIIF, the standard many libraries use. Versions 2 and 3 of the manifest."""

from __future__ import annotations

import json
import re
from urllib.parse import urlsplit

from ..errors import FileProtected, FileUnreadable, SourceNotSupported
from .net import Fetcher


def manifest_url(link: str) -> str | None:
    """The manifest behind a link: a viewer address Rebind knows, or something that looks like a manifest itself."""
    u = urlsplit(link)
    host = (u.hostname or "").removeprefix("www.")
    if host in ("digitale-sammlungen.de", "mdz-nbn-resolving.de", "daten.digitale-sammlungen.de"):
        m = re.search(r"\b(bsb\d{8})\b", link)
        return f"https://api.digitale-sammlungen.de/iiif/presentation/v2/{m.group(1)}/manifest" if m else None
    if host == "digital.bodleian.ox.ac.uk":
        m = re.search(r"/objects/([0-9a-f-]{36})", u.path)
        return f"https://iiif.bodleian.ox.ac.uk/iiif/manifest/{m.group(1)}.json" if m else None
    if u.path.endswith(("manifest.json", "/manifest")) or "/iiif/" in u.path and u.path.endswith(".json"):
        return link
    return None


def text(v) -> str:
    """A label in any of the shapes the two versions use."""
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        if "@value" in v:
            return str(v["@value"])
        for lang in ("en", "none", *v):
            if v.get(lang):
                return text(v[lang])
        return ""
    return text(v[0]) if isinstance(v, list) and v else ""


def _as_list(v) -> list:
    return v if isinstance(v, list) else [v] if v else []


def parse(manifest: dict) -> dict:
    """{'title', 'metadata', 'rights', 'pages': [{'label', 'service', 'image'}]}"""
    kind = str(manifest.get("type") or manifest.get("@type") or "")
    if "Collection" in kind:
        raise SourceNotSupported("That link is a set of volumes. Give Rebind the link of one volume.")
    pages = []
    if manifest.get("items") is not None:
        for canvas in manifest["items"]:
            bodies = [
                a.get("body")
                for page in canvas.get("items", [])
                for a in page.get("items", [])
                if a.get("motivation") == "painting"
            ]
            if bodies and bodies[0]:
                pages.append((canvas, _as_list(bodies[0])[0]))
    elif manifest.get("sequences"):
        for canvas in manifest["sequences"][0].get("canvases", []):
            if canvas.get("images"):
                pages.append((canvas, canvas["images"][0].get("resource") or {}))
    if not pages:
        raise FileUnreadable("The manifest lists no page images.")
    out = []
    for canvas, body in pages:
        body = _as_list(body.get("items"))[0] if body.get("type") == "Choice" else body.get("default", body)
        services = _as_list(body.get("service"))
        if any("auth" in json.dumps(s.get("service", "")).lower() for s in services if isinstance(s, dict)):
            raise FileProtected("These page images need a login.")
        service = next((s.get("id") or s.get("@id") for s in services if isinstance(s, dict)), None)
        out.append(
            {
                "label": text(canvas.get("label")),
                "service": service and service.rstrip("/"),
                "image": body.get("id") or body.get("@id"),
            }
        )
    rights = manifest.get("rights") or manifest.get("license") or text(manifest.get("attribution")) or ""
    statement = manifest.get("requiredStatement") or {}
    meta = {text(m.get("label")).lower(): text(m.get("value")) for m in manifest.get("metadata") or [] if isinstance(m, dict)}
    return {
        "title": text(manifest.get("label")),
        "metadata": meta,
        "pages": out,
        "rights": "; ".join(x for x in (text(rights), text(statement.get("value"))) if x),
    }


def page_image(fetch: Fetcher, page: dict) -> bytes:
    """The largest image the library will give. The address in the manifest itself is often a reduced copy."""
    if page["service"]:
        for size in ("max", "full"):
            try:
                return fetch.get(f"{page['service']}/full/{size}/0/default.jpg")
            except FileUnreadable as e:
                if e.extra.get("status") not in (400, 404, 500, 501):
                    raise
    if not page["image"]:
        raise FileUnreadable("A page in the manifest has no image.")
    return fetch.get(page["image"])
