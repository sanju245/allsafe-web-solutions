#!/usr/bin/env python3
"""Dependency-free SEO regression test. No requests, secrets or paid services."""
import json
import sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, unquote
from xml.etree import ElementTree as ET
from collections import Counter

ROOT = Path(__file__).resolve().parents[1] / "src"
ORIGIN = "https://allsafe-web-solutions.vercel.app"
errors = []
def check(ok, message):
    if not ok:
        errors.append(message)
class Page(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.in_title = False
        self.h1 = 0
        self.ids = []
        self.links = []
        self.assets = []
        self.canonical = []
        self.descriptions = []
        self.robots = []
        self.schema = []
        self.in_json = False
        self.json_text = ""
        self.images_without_alt = 0
        self.verification = False
        self.feed(html)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.h1 += 1
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "link":
            rel = (a.get("rel") or "").lower().split()
            if "canonical" in rel:
                self.canonical.append(a.get("href"))
            if any(r in rel for r in ("stylesheet", "icon")) and a.get("href"):
                self.assets.append(a["href"])
        if tag == "meta":
            name = (a.get("name") or "").lower()
            if name == "description":
                self.descriptions.append(a.get("content"))
            if name in ("robots", "googlebot"):
                self.robots.append(a.get("content") or "")
            if name == "google-site-verification" and a.get("content"):
                self.verification = True
        if tag == "img":
            if "alt" not in a:
                self.images_without_alt += 1
            if a.get("src"):
                self.assets.append(a["src"])
        if tag == "script":
            if a.get("src"):
                self.assets.append(a["src"])
            if a.get("type") == "application/ld+json":
                self.in_json = True
                self.json_text = ""
    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.in_json:
            self.json_text += data
    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "script" and self.in_json:
            try:
                self.schema.append(json.loads(self.json_text))
            except ValueError:
                self.schema.append(None)
            self.in_json = False

pages = {}
for file in sorted(ROOT.rglob("index.html")):
    route = "/" + file.relative_to(ROOT).parent.as_posix().strip("./")
    if route != "/":
        route += "/"
    pages[ORIGIN + route] = Page(file.read_text(encoding="utf-8"))
check(len(pages) >= 8, "Existing eight pages must be retained")
ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
locs = [e.text for e in ET.parse(ROOT / "sitemap.xml").findall(".//s:loc", ns)]
check(len(locs) == len(set(locs)), "Duplicate sitemap entries")
check(set(locs) == set(pages), "Sitemap and HTML route sets differ")
robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
check("Sitemap: " + ORIGIN + "/sitemap.xml" in robots, "Sitemap declaration missing")
check(not any(line.strip().lower() == "disallow: /" for line in robots.splitlines()), "Sitewide crawl block")
check(pages[ORIGIN + "/"].verification, "Homepage Google verification missing")
links = 0
schema_count = 0
crumb_count = 0
for url, page in pages.items():
    check(page.canonical == [url], url + ": incorrect canonical")
    check(bool(page.title.strip()), url + ": missing title")
    check(len(page.descriptions) == 1 and bool(page.descriptions[0]), url + ": missing/duplicate description")
    check(page.h1 == 1, url + ": H1 count != 1")
    check(not any("noindex" in x.lower() for x in page.robots), url + ": noindex")
    check(len(page.ids) == len(set(page.ids)), url + ": duplicate IDs")
    check(page.images_without_alt == 0, url + ": missing image alt")
    check(page.schema and all(isinstance(x, dict) for x in page.schema), url + ": missing/invalid JSON-LD")
    schema_count += len(page.schema)
    for item in page.schema:
        if isinstance(item, dict) and item.get("@type") == "BreadcrumbList":
            crumb_count += 1
            crumbs = item.get("itemListElement", [])
            check([x.get("position") for x in crumbs] == [1, 2] and [x.get("item") for x in crumbs] == [ORIGIN + "/", url], url + ": incorrect breadcrumb trail")
    for href in page.links:
        target = urlsplit(urljoin(url, href))
        if (target.scheme, target.netloc) != ("https", urlsplit(ORIGIN).netloc):
            continue
        links += 1
        path = target.path if target.path.endswith("/") else target.path + "/"
        destination = pages.get(ORIGIN + path)
        check(destination is not None, url + ": broken link " + href)
        if destination and target.fragment:
            check(unquote(target.fragment) in destination.ids, url + ": broken fragment " + href)
    for href in page.assets:
        target = urlsplit(urljoin(url, href))
        if (target.scheme, target.netloc) == ("https", urlsplit(ORIGIN).netloc):
            check((ROOT / unquote(target.path).lstrip("/")).is_file(), url + ": missing asset " + href)
for label, values in [("title", [p.title for p in pages.values()]), ("description", [p.descriptions[0] for p in pages.values() if p.descriptions])]:
    check(not any(n > 1 for n in Counter(values).values()), "Duplicate " + label)
print(json.dumps({"pages": len(pages), "sitemap_urls": len(locs), "internal_links": links, "json_ld_blocks": schema_count, "breadcrumb_pages": crumb_count, "errors": errors}, indent=2))
sys.exit(bool(errors))
