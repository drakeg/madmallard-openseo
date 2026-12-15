"""Read-only, branded OpenSEO portal preview. No real customer SEO data or login."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from html import escape
import json
import os
import sys
import hmac
import time
from http.cookies import SimpleCookie
from app import auth, brands, upstream

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "branding"))
from validate_brand import validate  # noqa: E402

def load_brand(path=None):
    source = Path(path or os.environ.get("BRAND_CONFIG", str(ROOT / "branding/example.json")))
    data = json.loads(source.read_text(encoding="utf-8"))
    errors = validate(data)
    if errors:
        raise ValueError("Invalid branding: " + "; ".join(errors))
    return data

def page(brand):
    company = escape(brand["company_name"])
    product = escape(brand["product_name"])
    color = brand["primary_color"]
    foreground = brand["text_color"]
    logo = brand.get("logo_url")
    favicon = brand.get("favicon_url")
    favicon_html = f'<link rel="icon" href="{escape(favicon, quote=True)}">' if favicon else ""
    logo_html = f'<img class="logo" src="{escape(logo, quote=True)}" alt="{company} logo">' if logo else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>{product} — Preview</title>{favicon_html}
<style>
:root{{--primary:{color};--foreground:{foreground}}}
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,sans-serif;background:#f3f5f8;color:#172032;line-height:1.6}}
header{{background:var(--primary);color:var(--foreground);padding:1.2rem clamp(1rem,5vw,4rem);display:flex;align-items:center;gap:1rem}}
.logo{{width:44px;height:44px;object-fit:contain;background:white;border-radius:8px;padding:4px}}
header span{{font-weight:700;font-size:1.1rem}}
main{{max-width:960px;margin:3rem auto;padding:0 1.2rem}}
h1{{font-size:clamp(1.7rem,4vw,2.5rem);line-height:1.2}}.lead{{color:#475569;max-width:50rem}}
.notice{{background:#fff5dc;border-left:4px solid #ad7400;padding:1rem;border-radius:4px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:1rem;margin-top:1.8rem}}
.card{{background:white;border:1px solid #dae0e8;padding:1.5rem;border-radius:12px;box-shadow:0 2px 8px #10203008}}
.card h2{{font-size:1.1rem}}.card p{{color:#475569}}
footer{{padding:1.5rem;text-align:center;color:#475569;font-size:.9rem}}
</style></head><body>
<header>{logo_html}<span>{product}</span></header>
<main><h1>Welcome to {company}</h1>
<p class="lead">A configurable, customer-branded foundation for an integrated SEO operations experience.</p>
<p class="notice"><strong>Preview only:</strong> Live keyword rankings, crawl results, and upstream OpenSEO integration are not implemented.</p>
<section class="cards" aria-label="Planned SEO modules">
<article class="card"><h2>Technical Audits</h2><p>Planned connection to verified site crawl reports.</p></article>
<article class="card"><h2>Keyword Intelligence</h2><p>Planned provider-backed keyword research and ranking data.</p></article>
<article class="card"><h2>Client Reporting</h2><p>Planned branded reports, exports, and notifications.</p></article>
</section></main><footer>{company} · Brand preview · No production SEO data</footer>
</body></html>"""

def shell(brand, title, content):
    company = escape(brand["company_name"])
    color = brand["primary_color"]
    foreground = brand["text_color"]
    favicon = brand.get("favicon_url")
    favicon_html = f'<link rel="icon" href="{escape(favicon, quote=True)}">' if favicon else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>{escape(title)} — {company}</title>{favicon_html}
<style>body{{font-family:system-ui,sans-serif;max-width:680px;margin:4rem auto;padding:1.2rem;line-height:1.6;color:#152238}}
header{{background:{color};color:{foreground};padding:1rem;border-radius:8px}}
input{{display:block;width:100%;box-sizing:border-box;padding:.75rem;margin:.4rem 0 1rem}}
button{{background:{color};color:{foreground};border:0;padding:.7rem 1.3rem;border-radius:5px;cursor:pointer}}
.notice{{background:#fff4d9;padding:.8rem}}a{{color:#184d95}}</style></head><body>
<header><strong>{company}</strong></header><main>{content}</main></body></html>"""


class Handler(BaseHTTPRequestHandler):
    # Browser sessions are only accepted on authenticated endpoints.
    def _token(self):
        try:
            cookie = SimpleCookie()
            cookie.load(self.headers.get("Cookie", ""))
            return cookie["openseo_session"].value if "openseo_session" in cookie else None
        except Exception:
            return None

    def _send(self, status, body, kind="text/html; charset=utf-8", cookies=()):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; img-src https:; base-uri 'none'; form-action 'self'")
        for c in cookies:
            self.send_header("Set-Cookie", c)
        self.end_headers()
        self.wfile.write(body)

    def _cookie(self, token, maximum=None):
        secure = "; Secure" if os.environ.get("COOKIE_SECURE", "0") == "1" else ""
        expires = f"; Max-Age={maximum}" if maximum is not None else ""
        return f"openseo_session={token}; Path=/; HttpOnly; SameSite=Strict{secure}{expires}"

    def _redirect(self, target, cookies=()):
        self.send_response(303)
        self.send_header("Location", target)
        self.send_header("Cache-Control", "no-store")
        for c in cookies:
            self.send_header("Set-Cookie", c)
        self.end_headers()

    def _form(self):
        if not self.headers.get("Content-Type", "").split(";")[0].strip() == "application/x-www-form-urlencoded":
            return None
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if size < 1 or size > 8192:
            return None
        try:
            data = self.rfile.read(size).decode("utf-8")
            return {key: values[0] for key, values in parse_qs(data, max_num_fields=20).items()}
        except (UnicodeError, ValueError):
            return None

    def _brand(self, conn):
        return brands.current(conn, self.server.brand)

    def _settings_form(self, brand, csrf, errors=(), revisions=()):
        keys = ("tenant_id", "company_name", "product_name", "domain",
                "logo_url", "favicon_url", "primary_color", "text_color", "support_email")
        fields = "".join(
            f'<label>{escape(k.replace("_", " ").title())}<input name="{k}" '
            f'value="{escape(brand.get(k, ""), quote=True)}" maxlength="400" '
            f'{"required" if k in ("tenant_id","company_name","product_name","domain","primary_color","text_color","support_email") else ""}></label>'
            for k in keys
        )
        messages = "".join(f"<li>{escape(error)}</li>" for error in errors)
        feedback = f'<ul role="alert">{messages}</ul>' if errors else ""
        history = "".join(
            f'<li>Revision {revision_id} '
            f'<form method="post" action="/settings/branding/rollback">'
            f'<input type="hidden" name="csrf" value="{escape(csrf, quote=True)}">'
            f'<input type="hidden" name="revision_id" value="{revision_id}">'
            f'<button type="submit">Restore revision {revision_id}</button></form></li>'
            for revision_id, _ in revisions
        )
        return f"""<h1>Brand settings</h1><p><a href="/dashboard">Back to dashboard</a></p>
<p>Customize the customer-facing preview. Changes are saved in SQLite and survive restarts.</p>
{feedback}<form method="post" action="/settings/branding">
<input type="hidden" name="csrf" value="{escape(csrf, quote=True)}">
{fields}<button type="submit">Save branding</button></form>
<p>Use HTTPS hosted image URLs. A separate asset-upload manager is planned.</p>
<h2>Recent saved versions</h2><p>Restoring a version creates a new revision so changes remain recoverable.</p>
<ol>{history or "<li>No saved versions yet.</li>"}</ol>"""

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/health":
            self._send(200, b'{"status":"ok"}', "application/json")
            return
        if path == "/":
            with auth.connect() as conn:
                brand = self._brand(conn)
            self._send(200, page(brand).encode())
            return
        if path == "/login":
            with auth.connect() as conn:
                ready = auth.owner_exists(conn)
            if not ready:
                content = "<h1>Owner setup required</h1><p>Initialize the one-time owner account using the trusted server console before logging in.</p>"
            else:
                content = """<h1>Sign in</h1><form method="post" action="/login">
<label>Email<input type="email" name="email" maxlength="254" required autocomplete="username"></label>
<label>Password<input type="password" name="password" required autocomplete="current-password"></label>
<button type="submit">Sign in</button></form>"""
            with auth.connect() as conn:
                brand = self._brand(conn)
            self._send(200, shell(brand, "Sign in", content).encode())
            return
        if path in ("/dashboard", "/settings/branding", "/integrations/open-seo"):
            with auth.connect() as conn:
                session = auth.session_for(conn, self._token())
                brand = self._brand(conn)
            if not session:
                self._redirect("/login")
                return
            if path == "/integrations/open-seo":
                report = upstream.health()
                if report["connected"]:
                    message = (f"Reachable and reporting healthy (version "
                               f"{escape(report['version'])}).")
                else:
                    message = "Not ready or unreachable. Verify the local OpenSEO Docker stack."
                content = f"""<h1>OpenSEO connection</h1>
<p><a href="/dashboard">Back to dashboard</a></p>
<p>{message}</p>
<p class="notice">This is a read-only health check. Keyword research, site audits,
account authorization, and paid data-provider access are not integrated.</p>"""
                self._send(200, shell(brand, "OpenSEO integration", content).encode())
                return
            if path == "/settings/branding":
                with auth.connect() as conn:
                    revisions = brands.recent(conn)
                self._send(200, shell(brand, "Brand settings",
                           self._settings_form(brand, session[1], revisions=revisions)).encode())
                return
            content = f"""<h1>Owner dashboard</h1><p>Authenticated owner session.</p>
<p><a href="/settings/branding">Manage brand settings</a></p>
<p><a href="/integrations/open-seo">Check upstream OpenSEO connection</a></p>
<p class="notice">SEO provider integrations are not yet available.</p>
<form method="post" action="/logout"><input type="hidden" name="csrf" value="{escape(session[1], quote=True)}">
<button type="submit">Sign out</button></form>"""
            self._send(200, shell(brand, "Dashboard", content).encode())
            return
        self._send(404, b"Not found", "text/plain")

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in ("/login", "/logout", "/settings/branding", "/settings/branding/rollback"):
            self._send(404, b"Not found", "text/plain")
            return
        form = self._form()
        if form is None:
            self._send(400, b"Invalid request", "text/plain")
            return
        with auth.connect() as conn:
            if path == "/settings/branding/rollback":
                session = auth.session_for(conn, self._token())
                if not session or not hmac.compare_digest(form.get("csrf", ""), session[1]):
                    self._send(403, b"Forbidden", "text/plain")
                    return
                revision = form.get("revision_id", "")
                if not revision.isascii() or not revision.isdecimal() or len(revision) > 10:
                    self._send(400, b"Invalid revision", "text/plain")
                    return
                if not brands.rollback(conn, int(revision)):
                    self._send(404, b"Revision not found", "text/plain")
                    return
                self._redirect("/settings/branding")
                return
            if path == "/settings/branding":
                session = auth.session_for(conn, self._token())
                if not session or not hmac.compare_digest(form.get("csrf", ""), session[1]):
                    self._send(403, b"Forbidden", "text/plain")
                    return
                data = brands.submitted(form)
                errors = [f"Unsupported form field: {k}" for k in brands.rejected_fields(form)]
                if not errors:
                    errors = brands.save(conn, data)
                if errors:
                    self._send(400, shell(self._brand(conn), "Brand settings",
                               self._settings_form(data, session[1], errors)).encode())
                    return
                self._redirect("/settings/branding")
                return
            if path == "/logout":
                token = self._token()
                session = auth.session_for(conn, token)
                if not session or not hmac.compare_digest(form.get("csrf", ""), session[1]):
                    self._send(403, b"Forbidden", "text/plain")
                    return
                auth.revoke_session(conn, token)
                self._redirect("/login", (self._cookie("", 0),))
                return
            if not auth.owner_exists(conn):
                self._send(403, b"Owner setup required", "text/plain")
                return
            # Per-IP in-memory cooldown; production use will require distributed limits.
            ip = self.client_address[0]
            failures = self.server.failures.get(ip, (0, 0))
            if failures[0] >= 5 and time.monotonic() - failures[1] < 300:
                self._send(429, b"Too many attempts", "text/plain")
                return
            account_id = auth.authenticate(conn, form.get("email", ""), form.get("password", ""))
            if not account_id:
                count = failures[0] + 1 if time.monotonic() - failures[1] < 300 else 1
                self.server.failures[ip] = (count, time.monotonic())
                self._send(401, b"Invalid credentials", "text/plain")
                return
            self.server.failures.pop(ip, None)
            token, _ = auth.create_session(conn, account_id)
            self._redirect("/dashboard", (self._cookie(token, auth.SESSION_TTL),))


if __name__ == "__main__":
    brand = load_brand()
    server = ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8042"))), Handler)
    server.preview = page(brand)
    server.brand = brand
    server.failures = {}
    print(f"White-label preview on port {server.server_port}", flush=True)
    server.serve_forever()
