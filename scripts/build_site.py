#!/usr/bin/env python3
"""Build the directory website (GitHub Pages) from the files in data/.

Usage:
    python scripts/build_site.py            # validate, then write the site to _site/

The site is built and deployed by .github/workflows/pages.yml; _site/ is never committed.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402  (shares loading, validation and helpers with the Markdown build)

ROOT = build.ROOT
OUT = ROOT / "_site"
ASSETS = ROOT / "site"

GOOD_SANDBOX = {"self-serve", "free-tier"}

ICON_MENU = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'
ICON_CLOSE = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>'
ICON_SEARCH = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>'
ICON_OUT = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17L17 7M9 7h8v8"/></svg>'
LOGO = '<svg width="24" height="24" viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="var(--accent)"/><path d="M12.5 8.5c-3 0-4 1.6-4 4.2v1.6c0 1-.6 1.7-1.7 1.7 1.1 0 1.7.7 1.7 1.7v1.6c0 2.6 1 4.2 4 4.2M19.5 8.5c3 0 4 1.6 4 4.2v1.6c0 1 .6 1.7 1.7 1.7-1.1 0-1.7.7-1.7 1.7v1.6c0 2.6-1 4.2-4 4.2" stroke="var(--accent-ink)" stroke-width="2.2" fill="none" stroke-linecap="round"/></svg>'


def e(text) -> str:
    return html.escape(str(text), quote=True)


class Site:
    def __init__(self, config, categories, apis_by_category):
        self.config = config
        self.categories = categories
        self.apis = apis_by_category
        self.url = config["site_url"].rstrip("/") + "/"
        self.base = urlparse(self.url).path or "/"
        self.reviewed = build.month_label(config["reviewed"])
        self.total = sum(len(v) for v in apis_by_category.values())
        self.cat_by_slug = {c["slug"]: c for c in categories}
        self.pages: list[str] = []  # site-relative paths, for the sitemap

    # ------------------------------------------------------------------ paths

    def href(self, path: str = "") -> str:
        return self.base + path

    def abs(self, path: str = "") -> str:
        return self.url + path

    def api_path(self, api) -> str:
        return f"apis/{api['id']}/"

    def cat_path(self, category) -> str:
        return f"categories/{category['slug']}/"

    def all_paths(self) -> list[str]:
        paths = ["", "about/"]
        for c in self.categories:
            paths.append(self.cat_path(c))
            paths += [self.api_path(a) for a in build.sort_apis(self.apis[c["slug"]])]
        return paths

    # ------------------------------------------------------------------ pieces

    def menu(self) -> str:
        cats = "".join(
            f'<li><a href="{self.href(self.cat_path(c))}"><span>{e(c["name"])}</span>'
            f'<span class="count">{len(self.apis[c["slug"]])}</span></a></li>'
            for c in self.categories
        )
        repo = self.config["repo"]
        return f"""
<div class="scrim" data-menu-close></div>
<nav id="menu" class="menu" aria-label="Site">
  <div class="menu-head">
    <span class="menu-title">Menu</span>
    <button type="button" class="icon-btn" data-menu-close aria-label="Close menu">{ICON_CLOSE}</button>
  </div>
  <ul>
    <li><a href="{self.href()}"><span>Home</span></a></li>
    <li><a href="{self.href('about/')}"><span>About</span></a></li>
  </ul>
  <h2>Categories</h2>
  <ul>{cats}</ul>
  <h2>Project</h2>
  <ul>
    <li><a href="{e(repo)}"><span>GitHub repository</span></a></li>
    <li><a href="{e(repo)}/issues/new?template=add-api.yml"><span>Suggest an API</span></a></li>
    <li><a href="{self.href('apis.json')}"><span>Download the data (JSON)</span></a></li>
  </ul>
</nav>"""

    def layout(self, *, path: str, title: str, description: str, body: str, jsonld=None, index=True) -> str:
        canonical = self.abs(path)
        ld = ""
        for block in jsonld or []:
            ld += f'<script type="application/ld+json">{json.dumps(block, ensure_ascii=False)}</script>\n'
        robots = "" if index else '<meta name="robots" content="noindex">\n'
        m = self.config["maintainer"]
        return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
{robots}<link rel="canonical" href="{e(canonical)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(self.config['title'])}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:image" content="{e(self.abs('social-preview.png'))}">
<meta property="og:image:width" content="1280">
<meta property="og:image:height" content="640">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#fbfaf7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0f1113" media="(prefers-color-scheme: dark)">
<link rel="icon" href="{self.href('favicon.svg')}" type="image/svg+xml">
<link rel="stylesheet" href="{self.href('assets/style.css')}">
{ld}</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="bar">
  <a class="brand" href="{self.href()}">{LOGO}<span>{e(self.config['title'])}</span></a>
  <button type="button" class="icon-btn menu-btn" aria-controls="menu" aria-expanded="false" aria-label="Open menu">{ICON_MENU}</button>
</header>
{self.menu()}
<main id="main">
{body}
</main>
<footer>
  <div class="wrap">
    <span>Reviewed {e(self.reviewed)}</span>
    <span>Maintained by <a href="{e(m['url'])}">{e(m['name'])}</a></span>
    <span>Data under <a href="{e(self.config['repo'])}/blob/main/LICENSE-DATA">CC BY 4.0</a></span>
    <span><a href="{e(self.config['repo'])}">GitHub</a></span>
  </div>
</footer>
<script src="{self.href('assets/site.js')}" defer></script>
</body>
</html>
"""

    def chips(self, api) -> str:
        sandbox = build.sandbox_label(api)
        cls = "chip ok" if api.get("sandbox") in GOOD_SANDBOX else "chip"
        text = f"Sandbox: {sandbox}" if api.get("sandbox") else "Sandbox: see docs"
        return (
            f'<p class="chips"><span class="{cls}">{e(text)}</span>'
            f'<span class="chip">{e(api.get("coverage", "Coverage: see docs"))}</span></p>'
        )

    def api_item(self, api, *, best_for=False) -> str:
        best = f'<p class="api-best"><b>Best for</b> {e(api["best_for"])}</p>' if best_for else ""
        return (
            f'<li class="api"><div class="api-head">'
            f'<a class="api-name" href="{self.href(self.api_path(api))}">{e(api["name"])}</a>'
            f'<span class="api-provider">{e(api["provider"])}</span></div>'
            f'<p class="api-summary">{e(api["summary"])}</p>{best}{self.chips(api)}</li>'
        )

    def crumbs(self, trail) -> tuple[str, dict]:
        """trail: list of (name, site-relative path or None for the current page)."""
        parts = []
        for name, path in trail:
            parts.append(f'<a href="{self.href(path)}">{e(name)}</a>' if path is not None else f'<span aria-current="page">{e(name)}</span>')
        sep = ' <span aria-hidden="true">/</span> '
        nav = f'<nav class="crumbs" aria-label="Breadcrumb">{sep.join(parts)}</nav>'
        ld = {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": name, "item": self.abs(path if path is not None else self.current)}
                for i, (name, path) in enumerate(trail)
            ],
        }
        return nav, ld

    # ------------------------------------------------------------------ pages

    def write(self, path: str, text: str, *, sitemap=True) -> None:
        target = OUT / path
        if path == "" or path.endswith("/"):
            target = target / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        if sitemap:
            self.pages.append(path)

    def home(self) -> None:
        index = []
        for c in self.categories:
            for a in build.sort_apis(self.apis[c["slug"]]):
                words = [a["name"], a["provider"], a.get("owner", ""), a.get("formerly", ""), c["name"],
                         a["summary"], a["best_for"], *a["capabilities"], *(a.get("notes") or [])]
                index.append({
                    "n": a["name"], "p": a["provider"], "s": a["summary"], "c": c["name"],
                    "u": self.href(self.api_path(a)),
                    "b": f"Sandbox: {build.sandbox_label(a)}" if a.get("sandbox") else "Sandbox: see docs",
                    "k": 1 if a.get("sandbox") in GOOD_SANDBOX else 0,
                    "g": a.get("coverage", "Coverage: see docs"),
                    "t": " ".join(w for w in words if w).lower(),
                })
        index_json = json.dumps(index, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        cards = "".join(
            f'<li><a href="{self.href(self.cat_path(c))}"><span class="cat-name">{e(c["name"])}'
            f'<span class="cat-count">{len(self.apis[c["slug"]])}</span></span>'
            f'<span class="cat-desc">{e(c["description"])}</span></a></li>'
            for c in self.categories
        )
        tagline = " ".join(self.config["tagline"].split())
        body = f"""
<section class="hero">
  <h1>{e(self.config['title'])}</h1>
  <p class="lede">{e(tagline)}</p>
  <p class="meta">{self.total} APIs · {len(self.categories)} categories · Reviewed {e(self.reviewed)}</p>
  <form class="search" role="search" action="{self.href()}" onsubmit="return false">
    <label class="sr-only" for="q">Search APIs</label>
    {ICON_SEARCH}
    <input id="q" name="q" type="search" placeholder="Search: IBKR, ACH, KYC…" autocomplete="off" spellcheck="false">
  </form>
  <p id="result-count" class="meta" aria-live="polite"></p>
  <ol id="results" class="api-list" hidden></ol>
</section>
<section id="categories" aria-labelledby="categories-title">
  <h2 id="categories-title">Browse by category</h2>
  <ul class="cat-grid">{cards}</ul>
</section>
<script type="application/json" id="search-index">{index_json}</script>"""
        ld = [{
            "@context": "https://schema.org", "@type": "WebSite",
            "name": self.config["title"], "url": self.url, "description": tagline,
        }]
        title = f"{self.config['title']}: {self.total} APIs for Building US Fintech Products"
        desc = f"{tagline} {self.total} APIs across {len(self.categories)} categories, with docs, sandbox access, coverage and alternatives for each."
        self.write("", self.layout(path="", title=title, description=desc, body=body, jsonld=ld))

    def category(self, c) -> None:
        apis = build.sort_apis(self.apis[c["slug"]])
        path = self.cat_path(c)
        self.current = path
        nav, ld = self.crumbs([("Home", ""), (c["name"], None)])
        items = "".join(self.api_item(a, best_for=True) for a in apis)
        body = f"""
{nav}
<h1>{e(c['name'])}</h1>
<p class="lede">{e(c['description'])}</p>
<p class="meta">{len(apis)} APIs · Sorted A to Z · Reviewed {e(self.reviewed)}</p>
<ol class="api-list spaced">{items}</ol>"""
        title = f"{c['name']}: Compare {len(apis)} Providers | {self.config['title']}"
        names = ", ".join(a["name"] for a in apis[:6])
        desc = f"{c['description']} Compare {len(apis)} US fintech APIs, including {names}."
        self.write(path, self.layout(path=path, title=title, description=desc, body=body, jsonld=[ld]))

    def api(self, c, a) -> None:
        path = self.api_path(a)
        self.current = path
        title = build.page_title(a)
        nav, ld = self.crumbs([("Home", ""), (c["name"], self.cat_path(c)), (title, None)])
        formerly = f'<p class="formerly">Formerly {e(a["formerly"])}</p>' if a.get("formerly") else ""
        buttons = [f'<a class="btn primary" href="{e(a["docs"])}" rel="noopener" target="_blank">Official docs {ICON_OUT}</a>']
        if a["website"] != a["docs"]:
            buttons.append(f'<a class="btn" href="{e(a["website"])}" rel="noopener" target="_blank">Website {ICON_OUT}</a>')
        if a.get("pricing"):
            buttons.append(f'<a class="btn" href="{e(a["pricing"])}" rel="noopener" target="_blank">Pricing {ICON_OUT}</a>')
        facts = [("Provider", e(a["provider"]))]
        if a.get("owner") and a["owner"] != a["provider"]:
            facts.append(("Part of", e(a["owner"])))
        if a.get("formerly"):
            facts.append(("Formerly", e(a["formerly"])))
        facts += [
            ("Category", f'<a href="{self.href(self.cat_path(c))}">{e(c["name"])}</a>'),
            ("Best for", e(a["best_for"])),
            ("Sandbox", e(build.sandbox_label(a))),
            ("Coverage", e(a.get("coverage", "See docs"))),
        ]
        dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts)
        caps = "".join(f"<li>{e(x)}</li>" for x in a["capabilities"])
        notes = ""
        if a.get("notes"):
            notes = "<h2>Integration notes</h2><ul>" + "".join(f"<li>{e(x)}</li>" for x in a["notes"]) + "</ul>"
        qa = build.quick_answers(c, a, self.apis[c["slug"]])
        def answer_html(q, ans):
            if ans.startswith("https://"):
                return f'<a href="{e(ans)}" rel="noopener" target="_blank">{e(build.link_label(ans))}</a>'
            return e(ans)
        answers = "<h2>Quick answers</h2><div class=\"qa\">" + "".join(
            f"<h3>{e(q)}</h3><p>{answer_html(q, ans)}</p>" for q, ans in qa
        ) + "</div>"
        faq = {
            "@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in qa
            ],
        }
        others = [x for x in build.sort_apis(self.apis[c["slug"]]) if x["id"] != a["id"]]
        alts = ""
        if others:
            alts = (
                f"<h2>Alternatives to {e(title)}</h2>"
                f'<p>Other options in <a href="{self.href(self.cat_path(c))}">{e(c["name"])}</a>:</p>'
                f'<ol class="api-list">{"".join(self.api_item(x) for x in others)}</ol>'
            )
        update = f"{self.config['repo']}/issues/new?template=update-api.yml&title={quote('Update: ' + a['name'])}"
        body = f"""
{nav}
<article>
<h1>{e(title)}</h1>
{formerly}
<p class="lede">{e(a['summary'])}</p>
<div class="actions">{''.join(buttons)}</div>
<dl class="facts">{dl}</dl>
<div class="prose">
<h2>What you can do</h2>
<ul>{caps}</ul>
{notes}
{answers}
</div>
{alts}
<p class="update">Reviewed {e(self.reviewed)}. Something out of date? <a href="{e(update)}">Suggest an update</a>.</p>
</article>"""
        page_title = f"{title}: Docs, Sandbox, Alternatives | {self.config['title']}"
        desc = f"{a['summary']} Sandbox: {build.sandbox_label(a).lower()}. Coverage: {a.get('coverage', 'see docs')}."
        if others:
            desc += f" Compare {len(others)} alternatives."
        self.write(path, self.layout(path=path, title=page_title, description=desc, body=body, jsonld=[ld, faq]))

    def about(self) -> None:
        path = "about/"
        self.current = path
        nav, ld = self.crumbs([("Home", ""), ("About", None)])
        repo = self.config["repo"]
        disclosure = ""
        if self.config.get("disclosure"):
            disclosure = f"<h2>Disclosure</h2><p>{e(' '.join(self.config['disclosure'].split()))}</p>"
        body = f"""
{nav}
<h1>About</h1>
<p class="lede">{e(' '.join(self.config['tagline'].split()))}</p>
<div class="prose">
<h2>How listings are chosen</h2>
<ul>
  <li>The provider offers a documented API that US companies can integrate with.</li>
  <li>The provider is operating as of the review date.</li>
  <li>Summaries are written in our own words and describe what the API does, not how good it is.</li>
  <li>Listings are free. Nobody pays to be included, and entries in each category are sorted A to Z.</li>
  <li>Every link is checked automatically each week.</li>
</ul>
{disclosure}
<h2>Use the data</h2>
<ul>
  <li><a href="{self.href('apis.json')}">apis.json</a> has every listing with all of its fields.</li>
  <li><a href="{self.href('llms.txt')}">llms.txt</a> summarizes the directory, and <a href="{self.href('llms-full.txt')}">llms-full.txt</a> has every listing in full, for ChatGPT, Codex, Claude, Perplexity, Gemini and other AI tools.</li>
  <li>The data is licensed under <a href="{e(repo)}/blob/main/LICENSE-DATA">CC BY 4.0</a>: reuse it freely with a link back.</li>
</ul>
<h2>Contribute</h2>
<p>Spotted something out of date, or know an API that belongs here? <a href="{e(repo)}/issues/new?template=add-api.yml">Suggest an API</a>, <a href="{e(repo)}/issues/new?template=update-api.yml">report an outdated listing</a> or read the <a href="{e(repo)}/blob/main/CONTRIBUTING.md">contributing guide</a>. Corrections from providers are welcome.</p>
</div>"""
        self.write(path, self.layout(path=path, title=f"About | {self.config['title']}",
                                     description=f"How {self.config['title']} chooses, writes and checks its listings.",
                                     body=body, jsonld=[ld]))

    def not_found(self) -> None:
        self.current = "404.html"
        body = f"""
<h1>Page not found</h1>
<p class="lede">That page isn't here. It may have moved when an API was renamed.</p>
<p><a class="btn primary" href="{self.href()}">Search all {self.total} APIs</a></p>"""
        self.write("404.html", self.layout(path="404.html", title=f"Page not found | {self.config['title']}",
                                           description="Page not found.", body=body, index=False), sitemap=False)

    def llms(self) -> None:
        m = self.config["maintainer"]
        tagline = " ".join(self.config["tagline"].split())
        out = [f"# {self.config['title']}", "",
               f"> {tagline} {self.total} APIs across {len(self.categories)} categories, reviewed {self.reviewed}. Maintained by {m['name']}.", "",
               f"Each entry links to its page on this site, which has capabilities, integration notes, sandbox access, coverage and alternatives. Every listing in full: {self.abs('llms-full.txt')}. Data: {self.abs('apis.json')}", ""]
        for c in self.categories:
            out += [f"## {c['name']}", "", c["description"], ""]
            for a in build.sort_apis(self.apis[c["slug"]]):
                out.append(f"- [{a['name']}]({self.abs(self.api_path(a))}): {a['summary']} Best for: {a['best_for'].rstrip('.')}. Docs: {a['docs']}")
            out.append("")
        (OUT / "llms.txt").write_text("\n".join(out), encoding="utf-8")

    def sitemap(self) -> None:
        lastmod = last_commit_date()
        urls = "".join(f"<url><loc>{e(self.abs(p))}</loc><lastmod>{lastmod}</lastmod></url>" for p in self.pages)
        (OUT / "sitemap.xml").write_text(
            f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n',
            encoding="utf-8",
        )
        (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {self.abs('sitemap.xml')}\n", encoding="utf-8")

    def build(self) -> None:
        if OUT.exists():
            shutil.rmtree(OUT)
        OUT.mkdir()
        shutil.copytree(ASSETS / "assets", OUT / "assets")
        shutil.copy(ASSETS / "favicon.svg", OUT / "favicon.svg")
        self.current = ""
        self.home()
        for c in self.categories:
            self.category(c)
            for a in self.apis[c["slug"]]:
                self.api(c, a)
        self.about()
        self.not_found()
        self.llms()
        (OUT / "llms-full.txt").write_text(build.render_llms_full(self.config, self.categories, self.apis, self.total), encoding="utf-8")
        if self.config.get("indexnow_key"):
            key = self.config["indexnow_key"]
            (OUT / f"{key}.txt").write_text(key, encoding="utf-8")
        shutil.copy(ASSETS / "social-preview.png", OUT / "social-preview.png")
        (OUT / "apis.json").write_text(build.render_json(self.config, self.categories, self.apis, self.total), encoding="utf-8")
        self.sitemap()


def last_commit_date() -> str:
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cs"], cwd=ROOT, capture_output=True, text=True, check=True)
        if out.stdout.strip():
            return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        pass
    return dt.date.today().isoformat()


def main() -> int:
    config, categories, schema, apis_by_category = build.load_all()
    errors = build.validate(config, categories, schema, apis_by_category)
    if not str(config.get("site_url", "")).startswith("https://"):
        errors.append("config.yaml: 'site_url' must be the website's https:// address")
    if errors:
        print(f"Found {len(errors)} problem(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    site = Site(config, categories, apis_by_category)
    site.build()
    print(f"Wrote {len(site.pages)} pages to {OUT.relative_to(ROOT)}/ for {site.url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
