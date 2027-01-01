"""Fetching links safely. Every address Rebind is given, or finds inside a manifest, comes through here.

A server that fetches links can be tricked into reading private machines, so each name is resolved once, every
address is checked, the connection goes to the address that was checked, and redirects are followed by hand.
"""

from __future__ import annotations

import ipaddress
import socket
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import httpx

from .. import USER_AGENT
from ..errors import FileUnreadable, SourceNotSupported, TooLarge

MAX_REDIRECTS = 5


def resolve(host: str, port: int) -> list[str]:
    return list(dict.fromkeys(str(x[4][0]) for x in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)))


def is_public(address: str) -> bool:
    ip = ipaddress.ip_address(address.split("%")[0])
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        elif ip in ipaddress.ip_network("64:ff9b::/96"):  # an IPv4 address in IPv6 clothing
            ip = ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
    return ip.is_global and not ip.is_multicast


def checked_address(url: str) -> tuple[str, str]:
    """The host and one address for it that is safe to connect to, or an error."""
    u = urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise SourceNotSupported("Only http and https links can be fetched.")
    if u.username or u.password:
        raise SourceNotSupported("Links with a user name or password in them are not fetched.")
    try:
        addresses = resolve(u.hostname, u.port or (443 if u.scheme == "https" else 80))
    except OSError as e:
        raise SourceNotSupported(f"The site {u.hostname} could not be found.") from e
    if not addresses or not all(is_public(a) for a in addresses):
        raise SourceNotSupported("That link points to a private or local address, which Rebind does not fetch.")
    return u.hostname, addresses[0]


class Fetcher:
    def __init__(self, pause: float = 0.5, transport: httpx.BaseTransport | None = None):
        self.client = httpx.Client(
            timeout=httpx.Timeout(60, connect=20), follow_redirects=False, transport=transport, trust_env=False
        )
        self.pause, self._last = pause, 0.0

    def _open(self, url: str, headers: dict[str, str]):
        for _ in range(MAX_REDIRECTS + 1):
            host, address = checked_address(url)
            u = httpx.URL(url)
            literal = f"[{address}]" if ":" in address else address
            wait = self._last + self.pause - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            request = self.client.build_request(
                "GET",
                u.copy_with(host=literal),
                headers={"Host": u.netloc.decode(), "User-Agent": USER_AGENT, **headers},
                extensions={"sni_hostname": host},
            )
            response = self.client.send(request, stream=True)
            self._last = time.monotonic()
            if response.status_code in (301, 302, 303, 307, 308) and "location" in response.headers:
                response.close()
                url = urljoin(url, response.headers["location"])
                continue
            return response
        raise SourceNotSupported("The link redirects too many times.")

    def _tries(self, url: str, headers: dict[str, str], tries: int):
        for attempt in range(tries):
            try:
                r = self._open(url, headers)
            except httpx.TransportError:
                if attempt == tries - 1:
                    raise
                time.sleep(2**attempt)
                continue
            if r.status_code in (429, 500, 502, 503, 504) and attempt < tries - 1:
                wait = r.headers.get("retry-after", "")
                r.close()
                time.sleep(min(120, int(wait)) if wait.isdigit() else 2 ** (attempt + 1))
                continue
            return r
        raise AssertionError("unreachable")

    def get(self, url: str, max_bytes: int = 64 << 20, tries: int = 4) -> bytes:
        try:
            r = self._tries(url, {}, tries)
            try:
                if r.status_code != 200:
                    raise FileUnreadable(f"{urlsplit(url).hostname} answered {r.status_code}.", status=r.status_code)
                out = bytearray()
                for chunk in r.iter_bytes():
                    out += chunk
                    if len(out) > max_bytes:
                        raise TooLarge("The file is larger than expected.")
                return bytes(out)
            finally:
                r.close()
        except httpx.HTTPError as e:
            raise FileUnreadable(f"{urlsplit(url).hostname} could not be read ({type(e).__name__}).") from e

    def download(
        self,
        url: str,
        dest: Path,
        max_bytes: int = 2 << 30,
        max_seconds: float = 3600,
        progress=lambda done, total: None,
        check=lambda: None,
    ) -> Path:
        """Stream to disk. An interrupted download carries on where it stopped."""
        part = dest.with_name(dest.name + ".part")
        part.parent.mkdir(parents=True, exist_ok=True)
        start, failures = time.monotonic(), 0
        while True:
            have = part.stat().st_size if part.exists() else 0
            try:
                r = self._tries(url, {"Range": f"bytes={have}-"} if have else {}, 4)
                try:
                    if r.status_code == 416 and have:
                        break
                    if r.status_code not in (200, 206):
                        raise FileUnreadable(f"{urlsplit(url).hostname} answered {r.status_code}.", status=r.status_code)
                    if r.status_code == 200:
                        have = 0
                    total = have + int(r.headers.get("content-length", 0) or 0)
                    with open(part, "ab" if have else "wb") as f:
                        for chunk in r.iter_bytes(1 << 16):
                            f.write(chunk)
                            have += len(chunk)
                            if have > max_bytes:
                                raise TooLarge(f"The file is larger than {max_bytes >> 20} MB.")
                            if time.monotonic() - start > max_seconds:
                                raise FileUnreadable("The download took too long.")
                            check()
                            progress(have, total)
                finally:
                    r.close()
                if total and have < total:
                    raise httpx.ReadError("short")
                break
            except httpx.HTTPError as e:
                failures += 1
                if failures > 8:
                    raise FileUnreadable(f"The download from {urlsplit(url).hostname} kept breaking off.") from e
                time.sleep(min(30, 2**failures))
        part.replace(dest)
        return dest
