# Mad Mallard OpenSEO

[![Tests](https://github.com/drakeg/madmallard-openseo/actions/workflows/ci.yml/badge.svg)](https://github.com/drakeg/madmallard-openseo/actions/workflows/ci.yml) [![License](https://img.shields.io/github/license/drakeg/madmallard-openseo)](LICENSE) [![Issues](https://img.shields.io/github/issues/drakeg/madmallard-openseo)](https://github.com/drakeg/madmallard-openseo/issues) [![PRs](https://img.shields.io/github/issues-pr/drakeg/madmallard-openseo)](https://github.com/drakeg/madmallard-openseo/pulls)

Independent customer-facing OpenSEO integration and white-label application for Mad Mallard Solutions. This is **not** the ChatGPT adapter project.

## Current capabilities
- Configurable brand name, logo, favicon URL, custom domain metadata, primary/text colors and support contact.
- Validated JSON configuration with WCAG AA text/primary color contrast checks.
- Read-only responsive brand preview, using example data; `/health` returns JSON.
- Docker Compose preview, default localhost-only for safety; set `PREVIEW_BIND=0.0.0.0` to enable access from your trusted LAN.
- Python standard-library tests and CI; no paid SEO providers required.

**Not implemented:** upstream OpenSEO authentication/API connection, live SEO dashboards, customer administration, report exports, multi-tenancy, custom-domain TLS, or provider-based SEO data. Do not deploy this unauthenticated preview on the public Internet.

## Local development
```sh
python3 -m unittest discover -s tests -v
python3 branding/validate_brand.py branding/example.json
docker compose up --build -d
curl -f http://localhost:8042/health
```
Open http://localhost:8042/ for the preview. The local independent upstream OpenSEO Docker stack may run separately at http://localhost:8032/ and is not modified by this repository.

## Attribution
Our initial brand configuration validator was moved out of the ChatGPT adapters repository following an incorrect code placement. Upstream [every-app/open-seo](https://github.com/every-app/open-seo) is a separate project; no upstream source code is copied here. Review upstream licensing, trademark terms, APIs and supported extension points before integrating or redistributing third-party application code.
