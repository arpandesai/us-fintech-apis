#!/usr/bin/env python3
"""Tell Bing, and the search engines that share its IndexNow pings, that the website's pages changed.

ChatGPT search and Microsoft Copilot draw on Bing's index, so this is how new or updated pages reach them
quickly. Run after the site is deployed (the Website workflow does this). It never fails the build: problems
are reported as warnings.

Usage:
    python scripts/indexnow.py
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import build_site  # noqa: E402

ENDPOINT = "https://api.indexnow.org/indexnow"
RESULTS = {
    200: "URLs submitted.",
    202: "URLs received; the key is still being validated.",
    400: "Bad request: the payload is malformed.",
    403: "Key not valid: the key file was not found on the site or does not match.",
    422: "Some URLs do not belong to the host or are outside the key file's folder.",
    429: "Too many requests: try again later.",
}


def warn(message: str) -> None:
    print(f"::warning title=IndexNow::{message}")


def main() -> int:
    config, categories, _schema, apis_by_category = build.load_all()
    key = config.get("indexnow_key")
    if not key:
        warn("No indexnow_key in config.yaml; nothing submitted.")
        return 0
    site = build_site.Site(config, categories, apis_by_category)
    urls = [site.abs(p) for p in site.all_paths()]
    payload = {
        "host": urlparse(site.url).hostname,
        "key": key,
        "keyLocation": site.abs(f"{key}.txt"),
        "urlList": urls,
    }
    request = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            status = response.status
    except urllib.error.HTTPError as err:
        status = err.code
    except (urllib.error.URLError, TimeoutError) as err:
        warn(f"Could not reach {ENDPOINT}: {err}")
        return 0
    message = RESULTS.get(status, "Unexpected response.")
    print(f"IndexNow: HTTP {status} for {len(urls)} URLs. {message}")
    if status not in (200, 202):
        warn(f"HTTP {status}. {message}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
