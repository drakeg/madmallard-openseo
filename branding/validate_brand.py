#!/usr/bin/env python3
"""Validate a portable OpenSEO customer-brand configuration without network access."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
SLUG = re.compile(r"^[a-z][a-z0-9-]{1,62}$")
ALLOWED = {"tenant_id", "company_name", "product_name", "domain", "logo_url",
           "favicon_url", "primary_color", "text_color", "support_email"}
REQUIRED = {"tenant_id", "company_name", "product_name", "domain",
            "primary_color", "text_color", "support_email"}


def contrast(a, b):
    def luminance(color):
        channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        normalized = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
                      for v in channels]
        return sum(c * w for c, w in zip(normalized, (0.2126, 0.7152, 0.0722)))
    x, y = sorted((luminance(a), luminance(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def validate(data):
    errors = []
    if not isinstance(data, dict):
        return ["Brand configuration must be a JSON object"]
    for key in sorted(REQUIRED - data.keys()):
        errors.append(f"Missing required field: {key}")
    for key in sorted(data.keys() - ALLOWED):
        errors.append(f"Unsupported field: {key}")
    for key in ALLOWED & data.keys():
        if not isinstance(data[key], str) or not data[key].strip():
            errors.append(f"{key} must be a nonempty string")
    if errors:
        return errors
    if not SLUG.fullmatch(data["tenant_id"]):
        errors.append("tenant_id must be a lowercase slug (2–63 characters)")
    for key in ("company_name", "product_name"):
        if len(data[key]) > 100:
            errors.append(f"{key} must be at most 100 characters")
    domain = data["domain"].lower()
    if not re.fullmatch(r"(?=.{4,253}$)[a-z0-9-]+(?:\.[a-z0-9-]+)+", domain):
        errors.append("domain must be a hostname without scheme or path")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", data["support_email"]):
        errors.append("support_email must be a valid email address")
    for key in ("logo_url", "favicon_url"):
        if key in data:
            u = urlparse(data[key])
            if u.scheme != "https" or not u.hostname or u.username or u.password:
                errors.append(f"{key} must be an absolute HTTPS URL without credentials")
            elif not u.path.lower().endswith((".png", ".webp", ".jpg", ".jpeg", ".ico")):
                errors.append(f"{key} must reference a supported raster image")
    for key in ("primary_color", "text_color"):
        if not HEX.fullmatch(data[key]):
            errors.append(f"{key} must be a six-digit hex color")
    if not errors and contrast(data["primary_color"], data["text_color"]) < 4.5:
        errors.append("primary_color and text_color require WCAG AA 4.5:1 contrast")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    args = parser.parse_args()
    try:
        errors = validate(json.loads(args.config.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Unable to read brand configuration: {exc}\n")
    if errors:
        parser.exit(1, "\n".join(errors) + "\n")
    print("Brand configuration valid")


if __name__ == "__main__":
    main()
