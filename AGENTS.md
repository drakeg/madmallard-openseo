# Coding agent guidance
- Follow Mad Mallard Development Standards. Build, test, fix, and continue to the next prioritized backlog increment.
- This repository owns customer-facing OpenSEO product code and branding, not ChatGPT adapter or skill implementations.
- Preserve open-source attribution and upstream licensing and trademark requirements.
- Never claim the preview is a working SEO dashboard or expose unauthenticated customer data.
- Keep default Docker access localhost-only; trusted LAN access is opt-in.
- Never commit secrets, customer records or provider API credentials.
- First user must become owner through a secure one-time bootstrap when account functionality is implemented.
- Require browser-managed branding configuration, tenant isolation and verified upgrade persistence before commercial release.
- Keep CI tests, README badges, BACKLOG.md, SPRINTS.md, RELEASES.md and CONTRIBUTING.md synchronized.
- Maintain reviewable PRs and never invent verification outcomes.

- Persist the SQLite account/session store in a dedicated writable named volume; preserve it on updates. Require HTTPS, trusted host checks and security review before Internet deployment.
