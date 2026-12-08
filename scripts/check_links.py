#!/usr/bin/env python3
"""Check every website, docs and pricing link in data/apis/*.yaml.

Broken links (404, 410, 5xx, DNS or connection failures) fail the run.
Links a site refuses to automated checkers (401, 403, 405, 429) are reported as warnings only.

Usage:
    python scripts/check_links.py
    python scripts/check_links.py --report link-report.md
"""

from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ("website", "docs", "pricing")
BLOCKED = {401, 403, 405, 429}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; us-fintech-apis-linkcheck/1.0; +https://github.com)",
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
}


def collect():
    links: dict[str, list[str]] = {}
    for path in sorted((ROOT / "data" / "apis").glob("*.yaml")):
        for api in yaml.safe_load(path.read_text(encoding="utf-8")) or []:
            for field in FIELDS:
                url = api.get(field)
                if url:
                    links.setdefault(url, []).append(f"{api['id']}.{field}")
    return links


def check(url: str):
    last = None
    for attempt in range(3):
        try:
            resp = requests.head(url, headers=HEADERS, allow_redirects=True, timeout=20)
            if resp.status_code in (403, 404, 405) or resp.status_code >= 500:
                resp = requests.get(url, headers=HEADERS, allow_redirects=True, timeout=25, stream=True)
                resp.close()
            return url, resp.status_code, None
        except requests.RequestException as exc:
            last = exc
            time.sleep(2 * (attempt + 1))
    return url, None, f"{type(last).__name__}: {last}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", help="write a Markdown report to this path")
    args = parser.parse_args()

    links = collect()
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(check, links))

    broken, warnings = [], []
    for url, status, error in sorted(results):
        where = ", ".join(links[url])
        if error or status in (404, 410) or (status and status >= 500):
            broken.append((url, status or error, where))
        elif status in BLOCKED:
            warnings.append((url, status, where))

    print(f"Checked {len(links)} links: {len(broken)} broken, {len(warnings)} blocked automated checks")
    lines = ["## Link check", "", f"Checked {len(links)} links.", ""]
    if broken:
        lines += ["### Broken", "", "| URL | Result | Used by |", "|---|---|---|"]
        lines += [f"| {u} | {s} | {w} |" for u, s, w in broken]
        lines.append("")
    if warnings:
        lines += [
            "### Could not check automatically",
            "",
            "These sites refuse automated requests. Open them by hand if in doubt.",
            "",
            "| URL | Status | Used by |",
            "|---|---|---|",
        ]
        lines += [f"| {u} | {s} | {w} |" for u, s, w in warnings]
        lines.append("")
    report = "\n".join(lines)
    print(report)
    if args.report:
        Path(args.report).write_text(report, encoding="utf-8")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
