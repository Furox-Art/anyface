from __future__ import annotations

import ipaddress
import sys
from urllib.parse import urlsplit

LOCAL_NAMES = {"localhost", "127.0.0.1", "::1"}


def is_local(host: str) -> bool:
    if host.lower() in LOCAL_NAMES:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def trusted_hosts(bind_host: str) -> set[str] | None:
    # On a local-only server, requests must name a local host. This blocks DNS rebinding,
    # where a malicious site points its own domain at 127.0.0.1 to reach your server.
    # On a public bind there is no safe list to check against, so every host is accepted.
    if is_local(bind_host):
        return LOCAL_NAMES | {bind_host}
    return None


def host_name(header_value: str) -> str:
    return urlsplit(f"//{header_value}").hostname or ""


def is_trusted_host(header_value: str | None, allowed: set[str] | None) -> bool:
    if allowed is None:
        return True
    return host_name(header_value or "") in allowed


def is_same_origin(origin: str | None, host_header: str | None, fetch_site: str | None = None) -> bool:
    # Modern browsers say where a request came from in Sec-Fetch-Site; older ones only send Origin.
    # Tools like curl send neither, and are allowed because they are not a browser being tricked.
    if fetch_site:
        return fetch_site in ("same-origin", "none")
    if not origin:
        return True
    return urlsplit(origin).netloc == (host_header or "")


def warn_if_public(host: str, what: str) -> None:
    if is_local(host):
        return
    print(
        f"anyface: warning: the {what} is listening on {host}, so anyone who can reach this machine "
        "can run your functions. There is no login. Only do this on a network you trust.",
        file=sys.stderr,
    )
