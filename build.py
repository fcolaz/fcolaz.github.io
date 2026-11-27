#!/usr/bin/env python3
"""Build the static pages of fcolaz.github.io.

Usage:  python3 build.py          (needs PyYAML:  pip install pyyaml)

Sources                         ->  output (repo root, served by GitHub Pages)
  src/<page>.html  (templates)  ->  <page>.html
  data/publications.yml         ->  publication lists on every page
  data/news.yml                 ->  "News" list on the home page

Markers recognised inside templates:
  <!-- PUBLICATIONS -->                    all publications, grouped by type
  <!-- PUBLICATIONS topic=qec -->          only those tagged with that topic
  <!-- NEWS -->                            news list (newest first)
  <!-- PUBCOUNT -->                        total number of publications
  <!-- INCLUDE header -->                  pastes src/_header.html (same for footer)
  {{year}}                                 current year (footer)
"""
import datetime
import html
import pathlib
import re
import sys

try:
    import yaml
except ImportError:
    sys.exit("PyYAML is missing:  pip install pyyaml")

ROOT = pathlib.Path(__file__).resolve().parent
ME = "F. Lázaro"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
SECTIONS = [("preprint", "Preprints"), ("journal", "Journal articles"), ("conference", "Conference papers")]
TOPICS = {"qec", "setrec", "random-access", "fountain", "other"}
TYPES = {t for t, _ in SECTIONS}


def esc(s):
    return html.escape(str(s), quote=True)


def load(name):
    with open(ROOT / "data" / name, encoding="utf-8") as f:
        return yaml.safe_load(f) or []


def check(pubs):
    for i, p in enumerate(pubs, 1):
        where = f"publications.yml entry {i} ({p.get('title', '?')!r})"
        for key in ("type", "authors", "title", "year"):
            if key not in p:
                sys.exit(f"{where}: missing '{key}'")
        if p["type"] not in TYPES:
            sys.exit(f"{where}: type must be one of {sorted(TYPES)}")
        bad = set(p.get("topics", [])) - TOPICS
        if bad:
            sys.exit(f"{where}: unknown topic(s) {sorted(bad)}")


def render_pub(p):
    authors = esc(p["authors"]).replace(esc(ME), f"<strong>{esc(ME)}</strong>")
    date = (MONTHS[p["month"] - 1] + " " if p.get("month") else "") + str(p["year"])
    where = f"<em>{esc(p['venue'])}</em>, " if p.get("venue") else (
        f"<em>arXiv:{esc(p['arxiv'])}</em>, " if p.get("arxiv") else "")
    links = []
    if p.get("url") or p.get("doi"):
        href = p.get("url") or f"https://doi.org/{p['doi']}"
        links.append(f'<a href="{esc(href)}">{"DOI" if p.get("doi") else "Publisher"}</a>')
    if p.get("arxiv"):
        links.append(f'<a href="https://arxiv.org/abs/{esc(p["arxiv"])}">arXiv</a>')
    if p.get("pdf"):
        links.append(f'<a href="{esc(p["pdf"])}">PDF</a>')
    if p.get("code"):
        links.append(f'<a href="{esc(p["code"])}">Code</a>')
    note = f' <span class="note">{esc(p["note"])}</span>' if p.get("note") else ""
    return (
        '<li class="pub">'
        f'<span class="pub-title">{esc(p["title"])}</span>'
        f'<span class="pub-authors">{authors}</span>'
        f'<span class="pub-venue">{where}{date}.{note}</span>'
        + (f'<span class="pub-links">{"".join(links)}</span>' if links else "")
        + "</li>"
    )


def render_pubs(pubs, topic=None):
    sel = [p for p in pubs if topic is None or topic in p.get("topics", [])]
    sel.sort(key=lambda p: (-p["year"], -(p.get("month") or 0)))
    out = []
    for typ, heading in SECTIONS:
        group = [p for p in sel if p["type"] == typ]
        if group:
            out.append(f'<h3 class="pub-heading">{heading} <span class="count">{len(group)}</span></h3>')
            out.append('<ol class="pubs">' + "\n".join(render_pub(p) for p in group) + "</ol>")
    return "\n".join(out)


def render_news(news):
    items = sorted(news, key=lambda n: str(n["date"]), reverse=True)
    rows = []
    for n in items:
        y, m = str(n["date"]).split("-")[:2]
        rows.append(f'<li><time>{MONTHS[int(m) - 1]} {y}</time><span>{n["text"]}</span></li>')
    return '<ul class="news">' + "\n".join(rows) + "</ul>"


def main():
    pubs = load("publications.yml")
    check(pubs)
    news = load("news.yml")
    year = str(datetime.date.today().year)
    for src in sorted((ROOT / "src").glob("[!_]*.html")):
        page = src.read_text(encoding="utf-8")
        page = re.sub(r"<!-- INCLUDE ([\w-]+) -->",
                      lambda m: (ROOT / "src" / f"_{m.group(1)}.html").read_text(encoding="utf-8"), page)
        page = page.replace('data-nav="' + src.stem + '"', 'data-nav="' + src.stem + '" aria-current="page"')
        page = re.sub(r"<!-- PUBLICATIONS topic=([\w-]+) -->", lambda m: render_pubs(pubs, m.group(1)), page)
        page = page.replace("<!-- PUBLICATIONS -->", render_pubs(pubs))
        page = page.replace("<!-- NEWS -->", render_news(news))
        page = page.replace("<!-- PUBCOUNT -->", str(len(pubs)))
        page = page.replace("{{year}}", year)
        (ROOT / src.name).write_text(page, encoding="utf-8")
        print("built", src.name)


if __name__ == "__main__":
    main()
