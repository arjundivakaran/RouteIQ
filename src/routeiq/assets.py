"""Explicit packaged frontend assets shared by both HTTP adapters."""
from pathlib import Path

ASSETS = {
    "dashboard.css": "text/css",
    "dashboard.js": "text/javascript",
    "map.js": "text/javascript",
    "logo.svg": "image/svg+xml",
    "favicon.svg": "image/svg+xml",
    "api-docs.js": "text/javascript",
}
ROOT = Path(__file__).with_name("static")
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
BODY_LIMIT = 32 * 1024


def asset(name):
    content_type = ASSETS[name]
    return (ROOT / name).read_bytes(), content_type
