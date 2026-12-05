"""Read-only, branded OpenSEO portal preview. No real customer SEO data or login."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from html import escape
import json
import os
import sys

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
    logo_html = f'<img class="logo" src="{escape(logo, quote=True)}" alt="{company} logo">' if logo else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>{product} — Preview</title>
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
<p class="notice"><strong>Preview only:</strong> Live keyword rankings, crawl results, customer accounts, and upstream OpenSEO integration are not implemented.</p>
<section class="cards" aria-label="Planned SEO modules">
<article class="card"><h2>Technical Audits</h2><p>Planned connection to verified site crawl reports.</p></article>
<article class="card"><h2>Keyword Intelligence</h2><p>Planned provider-backed keyword research and ranking data.</p></article>
<article class="card"><h2>Client Reporting</h2><p>Planned branded reports, exports, and notifications.</p></article>
</section></main><footer>{company} · Brand preview · No production SEO data</footer>
</body></html>"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/health":
            body, kind, status = b'{"status":"ok"}', "application/json", 200
        elif path == "/":
            body, kind, status = self.server.preview.encode(), "text/html; charset=utf-8", 200
        else:
            body, kind, status = b"Not found", "text/plain", 404
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; img-src https:; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    brand = load_brand()
    server = ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8042"))), Handler)
    server.preview = page(brand)
    print(f"White-label preview on port {server.server_port}", flush=True)
    server.serve_forever()
