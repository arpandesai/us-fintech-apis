#!/usr/bin/env python3
"""Render site/social-preview.png (1280x640), the image shown when the repo or site is shared.

Upload the same file in GitHub: Settings > General > Social preview.
Needs Playwright with Chromium (pip install playwright && playwright install chromium); it is not part of CI.

Usage:
    python scripts/social_preview.py
"""

from __future__ import annotations

import asyncio
import html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "social-preview.png"
CHIPS = ["Bank data", "Payments", "Cards", "Identity", "Credit", "Payroll", "Brokerage", "Crypto"]

PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
* { box-sizing: border-box; margin: 0; }
body { width: 1280px; height: 640px; background: #0f1113; color: #ebe9e4;
  font-family: Inter, ui-sans-serif, system-ui, "Segoe UI", Roboto, Arial, sans-serif; }
.frame { position: relative; height: 100%; padding: 72px 80px; overflow: hidden;
  background: radial-gradient(900px 500px at 100% 0%, rgba(82,196,163,0.16), transparent 60%); }
.grid { position: absolute; inset: 0; opacity: 0.35;
  background-image: linear-gradient(#1c2024 1px, transparent 1px), linear-gradient(90deg, #1c2024 1px, transparent 1px);
  background-size: 40px 40px; mask-image: linear-gradient(90deg, transparent 35%, #000 100%); }
.top { position: relative; display: flex; align-items: center; gap: 16px; font: 500 24px/1 ui-monospace, Menlo, monospace; color: #9ba1a7; }
h1 { position: relative; margin-top: 64px; font-size: 112px; line-height: 1; letter-spacing: -0.035em; font-weight: 750; }
p { position: relative; margin-top: 26px; max-width: 980px; font-size: 34px; line-height: 1.35; color: #b9bec3; }
p b { color: #52c4a3; font-weight: 650; }
.chips { position: absolute; left: 80px; right: 80px; bottom: 64px; display: flex; flex-wrap: nowrap; gap: 10px; }
.chip { white-space: nowrap; padding: 11px 16px; border-radius: 999px; background: #1a1e22; border: 1px solid #2a2e33;
  font: 500 20px/1 ui-monospace, Menlo, monospace; color: #c9cdd1; }
</style></head><body><div class="frame"><div class="grid"></div>
<div class="top">
  <svg width="44" height="44" viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#52c4a3"/><path d="M12.5 8.5c-3 0-4 1.6-4 4.2v1.6c0 1-.6 1.7-1.7 1.7 1.1 0 1.7.7 1.7 1.7v1.6c0 2.6 1 4.2 4 4.2M19.5 8.5c3 0 4 1.6 4 4.2v1.6c0 1 .6 1.7 1.7 1.7-1.1 0-1.7.7-1.7 1.7v1.6c0 2.6-1 4.2-4 4.2" stroke="#0f1113" stroke-width="2.2" fill="none" stroke-linecap="round"/></svg>
  <span>github.com/arpandesai/us-fintech-apis</span>
</div>
<h1>US Fintech APIs</h1>
<p><b>150+ APIs</b> to build US fintech products on. Official docs, sandbox access, coverage, alternatives for each.</p>
<div class="chips">CHIPS</div>
</div></body></html>"""


async def main() -> None:
    from playwright.async_api import async_playwright

    chips = "".join(f'<span class="chip">{html.escape(c)}</span>' for c in CHIPS)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 640})
        await page.set_content(PAGE.replace("CHIPS", chips))
        await page.screenshot(path=str(OUT))
        await browser.close()
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    asyncio.run(main())
