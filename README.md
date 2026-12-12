# Mad Mallard OpenSEO

[![Python 3.15](https://img.shields.io/badge/Python-3.15-3776AB?logo=python&logoColor=white)](Dockerfile) [![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](compose.yaml) [![SQLite](https://img.shields.io/badge/SQLite-persistent-003B57?logo=sqlite&logoColor=white)](app/auth.py)

[![Tests](https://github.com/drakeg/madmallard-openseo/actions/workflows/ci.yml/badge.svg)](https://github.com/drakeg/madmallard-openseo/actions/workflows/ci.yml) [![License](https://img.shields.io/github/license/drakeg/madmallard-openseo)](LICENSE) [![Issues](https://img.shields.io/github/issues/drakeg/madmallard-openseo)](https://github.com/drakeg/madmallard-openseo/issues) [![PRs](https://img.shields.io/github/issues-pr/drakeg/madmallard-openseo)](https://github.com/drakeg/madmallard-openseo/pulls)

Independent customer-facing OpenSEO integration and white-label application for Mad Mallard Solutions. This is **not** the ChatGPT adapter project.

## Current capabilities
- Owner-managed brand name, logo URL, favicon URL, custom domain metadata, primary/text colors and support contact, persisted in SQLite with a 20-version history and owner-controlled rollback.
- Validated JSON configuration with WCAG AA text/primary color contrast checks.
- Responsive brand preview, using example data; `/health` returns JSON.
- Persistent single-owner authentication with password hashing, opaque session cookies, logout CSRF protection and limited login attempts.
- Docker Compose preview, default localhost-only for safety; set `PREVIEW_BIND=0.0.0.0` to enable access from your trusted LAN.
- Python standard-library tests and CI; no paid SEO providers required.

**Not implemented:** upstream OpenSEO API connection, live SEO dashboards, staff accounts, direct logo uploads, report exports, multi-tenancy, custom-domain TLS, or provider-based SEO data. Do not deploy this unauthenticated preview on the public Internet.

## Local development
```sh
python3 -m unittest discover -s tests -v
python3 branding/validate_brand.py branding/example.json
docker compose up --build -d
curl -f http://localhost:8042/health
# One-time trusted console operation; password entered without echo:
docker compose exec -it preview python -m app.auth init-owner --email owner@example.com
```
Open http://localhost:8042/login to sign in, then use the dashboard link to configure branding at `/settings/branding`. The public preview at / reflects saved settings. Owner setup is deliberately console-only at this milestone; web self-registration is permanently closed after initial setup. State persists in the `openseo_state` named Docker volume. Keep this volume when redeploying; back it up securely.

For public HTTPS reverse-proxy deployments, set `COOKIE_SECURE=1` and enforce TLS and trusted-host/origin validation before publishing. This version is **local/LAN development only**; do not expose it directly to the Internet. The auth layer has not yet undergone a production security review. The `domain` field is metadata only; configuring DNS/TLS and an HTTPS reverse proxy is separate. The owner can restore prior saved settings from the branding page; each restoration creates a new version. The local independent upstream OpenSEO Docker stack may run separately at http://localhost:8032/ and is not modified by this repository.

## Attribution
Our initial brand configuration validator was moved out of the ChatGPT adapters repository following an incorrect code placement. Upstream [every-app/open-seo](https://github.com/every-app/open-seo) is a separate project; no upstream source code is copied here. Review upstream licensing, trademark terms, APIs and supported extension points before integrating or redistributing third-party application code.
