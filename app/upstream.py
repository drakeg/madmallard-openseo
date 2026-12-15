"""Narrow, read-only OpenSEO upstream health integration.

No customer tokens, SEO provider credentials, paid endpoints or arbitrary URLs.
Only the fixed /api/health path may be requested.
"""
import json
import os
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

DEFAULT_BASE = "http://host.docker.internal:8032"
ALLOWED_HOSTS = {"host.docker.internal", "127.0.0.1", "localhost"}
MAX_BODY = 65536


def safe_base(value):
    url = urlsplit(value)
    if (url.scheme != "http" or url.hostname not in ALLOWED_HOSTS
            or url.username or url.password or url.path not in ("", "/")
            or url.query or url.fragment or url.port not in (8032,)):
        raise ValueError("Upstream endpoint must be trusted local OpenSEO on port 8032")
    return f"http://{url.hostname}:8032"


def health(base=None, transport=None):
    """Return a display-safe status; external data stays untrusted."""
    try:
        url = safe_base(base or os.environ.get("OPENSEO_UPSTREAM_URL", DEFAULT_BASE))
    except ValueError:
        return {"connected": False, "reason": "invalid_configuration"}
    request = Request(url + "/api/health", method="GET",
                      headers={"Accept": "application/json", "User-Agent": "MadMallardOpenSEO/health"})
    try:
        opener = transport or urlopen
        with opener(request, timeout=3) as response:
            if response.status != 200:
                return {"connected": False, "reason": "http_failure"}
            raw = response.read(MAX_BODY + 1)
            if len(raw) > MAX_BODY:
                return {"connected": False, "reason": "invalid_response"}
            data = json.loads(raw)
            if not isinstance(data, dict) or data.get("status") != "ok":
                return {"connected": False, "reason": "not_ready"}
            version = data.get("version")
            if not isinstance(version, str) or len(version) > 40 or not all(
                c.isalnum() or c in ".-+_" for c in version
            ):
                version = "unavailable"
            return {"connected": True, "version": version}
    except (OSError, ValueError, TypeError, json.JSONDecodeError, HTTPError, URLError):
        return {"connected": False, "reason": "unreachable"}
