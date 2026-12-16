"""URL validation with SSRF protection for VANTHRO."""
from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "metadata.google.internal",
    "metadata",
}

BLOCKED_SCHEMES = {"file", "gopher", "ftp", "dict", "ldap", "ldaps", "data", "javascript"}


class InvalidURLError(ValueError):
    """Raised when a URL is syntactically or semantically invalid."""


def _is_private_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_url(url: str, *, resolve_host: bool = True) -> str:
    """Validate a public HTTP(S) URL and block SSRF targets.

    Raises ``InvalidURLError`` on invalid input.
    """
    if not url or not isinstance(url, str):
        raise InvalidURLError("URL is required")

    url = url.strip()
    if len(url) > 2048:
        raise InvalidURLError("URL is too long (max 2048 chars)")

    parsed = urlparse(url)
    if parsed.scheme.lower() not in {"http", "https"}:
        raise InvalidURLError(f"Unsupported URL scheme: {parsed.scheme!r}. Use http or https.")

    if not parsed.hostname:
        raise InvalidURLError("URL is missing a hostname")

    hostname = parsed.hostname.lower().rstrip(".")

    if hostname in BLOCKED_HOSTNAMES:
        raise InvalidURLError(f"Blocked host: {hostname}")

    # Direct IP check
    try:
        ipaddress.ip_address(hostname)
        if _is_private_ip(hostname):
            raise InvalidURLError(f"Private IP addresses are not allowed: {hostname}")
    except ValueError:
        pass  # not an IP literal

    if resolve_host:
        try:
            infos = socket.getaddrinfo(hostname, None, proto=socket.IPPROTO_TCP)
        except socket.gaierror as exc:
            raise InvalidURLError(f"Hostname could not be resolved: {hostname}") from exc

        for info in infos:
            addr = info[4][0]
            if _is_private_ip(addr):
                raise InvalidURLError(
                    f"Hostname {hostname} resolves to a private IP ({addr}) — SSRF blocked"
                )

    return url