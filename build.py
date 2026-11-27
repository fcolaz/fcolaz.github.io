#!/usr/bin/env python3
"""Build the static pages of fcolaz.github.io.

Usage:  python3 build.py          (needs PyYAML:  pip install pyyaml)

Sources                         ->  output (repo root, served by GitHub Pages)
  src/<page>.html  (templates)  ->  <page>.html
  data/publications.yml         ->  publication lists on every page
  data/news.yml                 ->  "News" list on the home page
                                ->  bib/<key>.bib and publications.bib (BibTeX)
  every page in src/            ->  sitemap.xml (robots.txt is static and points to it)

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
SITE = "https://fcolaz.github.io/"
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
        need = {"journal": ["journal"], "conference": ["conference", "booktitle"], "preprint": []}[p["type"]]
        for key in need:
            if key not in p:
                sys.exit(f"{where}: a {p['type']} needs '{key}'")
        bad = set(p.get("topics", [])) - TOPICS
        if bad:
            sys.exit(f"{where}: unknown topic(s) {sorted(bad)}")


PUBLISHERS = {"10.1109": "IEEE Xplore", "10.23919": "IEEE Xplore", "10.22331": "Quantum",
              "10.1002": "Wiley", "10.1007": "Springer"}
LATEX = {"á": r"{\'a}", "é": r"{\'e}", "í": r"{\'\i}", "ó": r"{\'o}", "ú": r"{\'u}", "ñ": r"{\~n}",
         "Á": r"{\'A}", "É": r"{\'E}", "ć": r"{\'c}", "č": r"{\v{c}}", "Č": r"{\v{C}}", "š": r"{\v{s}}",
         "ä": r'{\"a}', "ö": r'{\"o}', "ü": r'{\"u}', "Ä": r'{\"A}', "Ö": r'{\"O}', "Ü": r'{\"U}',
         "ß": r"{\ss}", "–": "--", "—": "---", "‐": "-", "&": r"\&", "%": r"\%", "_": r"\_", "#": r"\#"}
STOP = {"quantum", "a", "an", "the", "on", "of", "for", "and", "to", "in", "with", "via", "from", "at", "by"}


def tex(s):
    return "".join(LATEX.get(c, c) for c in str(s))


def ascii_fold(s):
    import unicodedata
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


def split_authors(s):
    """'A. B, C. D, and E. F' -> ['A. B', 'C. D', 'E. F']"""
    return [a.strip() for a in re.split(r",\s*and\s+|\s+and\s+|,\s*", s) if a.strip()]


def bib_name(a):
    """'F. García Herrero' -> 'García Herrero, F.'  (initials = leading tokens ending in '.')"""
    toks = a.split()
    i = 0
    while i < len(toks) - 1 and toks[i].endswith("."):
        i += 1
    return f"{' '.join(toks[i:])}, {' '.join(toks[:i])}" if i else a


PROPER = {"Raptor", "Bloom", "Calderbank", "Shor", "Steane", "Baum", "Welch", "Pauli", "Tanner", "Ku", "Ka",
          "Reed", "Solomon", "Aloha"}


def bib_title(t):
    """Protect acronyms (QEC, ALOHA, 5G) and proper names (Raptor, Calderbank-Shor-Steane) from lowercasing."""
    def protect(w):
        core = re.sub(r"^\W+|\W+$", "", w)
        parts = re.split(r"[-‐/]", core)
        if (any(len(re.findall(r"[A-Z]", x)) >= 2 for x in parts) or re.search(r"\d[A-Za-z]|[a-z][A-Z]", core)
                or any(x in PROPER for x in parts)):
            return w.replace(core, "{" + tex(core) + "}")
        return tex(w)
    return " ".join(protect(w) for w in t.split())


def assign_keys(pubs):
    seen = {}
    for p in sorted(pubs, key=lambda p: (p["year"], p.get("month") or 0)):
        if p.get("bibkey"):
            continue
        first = bib_name(split_authors(p["authors"])[0]).split(",")[0]
        words = [w.replace("-", "") for w in re.findall(r"[A-Za-z0-9-]+", ascii_fold(p["title"]))]
        word = next((w for w in words if w.lower() not in STOP), "paper")
        key = re.sub(r"[^a-z0-9]", "", ascii_fold(first).lower()) + str(p["year"]) + word.lower()
        n = seen.get(key, 0)
        seen[key] = n + 1
        p["bibkey"] = key if n == 0 else key + "abcdefghij"[n]


def bibtex(p):
    kind = {"journal": "article", "conference": "inproceedings", "preprint": "misc"}[p["type"]]
    f = [("author", " and ".join(tex(bib_name(a)) for a in split_authors(p["authors"]))),
         ("title", bib_title(p["title"]))]
    if p["type"] == "journal":
        f += [("journal", tex(p["journal"])), ("volume", p.get("volume")), ("number", p.get("number")),
              ("pages", str(p["pages"]).replace("-", "--") if p.get("pages") else None)]
    elif p["type"] == "conference":
        f += [("booktitle", tex(p["booktitle"])), ("address", tex(p.get("location") or "") or None),
              ("pages", str(p["pages"]).replace("-", "--") if p.get("pages") else None)]
    f += [("year", p["year"]), ("month", MONTHS[p["month"] - 1].lower() if p.get("month") else None)]
    if p.get("doi"):
        f.append(("doi", p["doi"]))
    elif p.get("url"):
        f.append(("url", p["url"]))
    if p.get("arxiv"):
        f += [("eprint", p["arxiv"]), ("archivePrefix", "arXiv")]
    if p["type"] == "preprint" and p.get("arxiv"):
        f.append(("note", f"arXiv:{p['arxiv']}"))
    body = ",\n".join(f"  {k} = {{{v}}}" if k != "month" else f"  {k} = {v}" for k, v in f if v not in (None, ""))
    return f"@{kind}{{{p['bibkey']},\n{body}\n}}\n"


def venue_text(p):
    if p["type"] == "journal":
        bits = [f"<em>{esc(p['journal'])}</em>"]
        if p.get("volume"): bits.append(f"vol. {esc(p['volume'])}")
        if p.get("number"): bits.append(f"no. {esc(p['number'])}")
        if p.get("pages"):
            pg = str(p["pages"])
            bits.append(("pp. " if "-" in pg else "p. ") + esc(pg.replace("-", "–")))
        return ", ".join(bits) + ", "
    if p["type"] == "conference":
        return f"<em>{esc(p['conference'])}</em>" + (f", {esc(p['location'])}" if p.get("location") else "") + ", "
    return f"<em>arXiv:{esc(p['arxiv'])}</em>, " if p.get("arxiv") else ""


def publisher_link(p):
    if p.get("doi"):
        label = PUBLISHERS.get(p["doi"].split("/")[0], "Publisher")
        return f"https://doi.org/{p['doi']}", label
    if p.get("url"):
        return p["url"], "IEEE Xplore" if "ieeexplore" in p["url"] else "Publisher"
    return None


def free_link(p):
    if p.get("arxiv"):
        return f"https://arxiv.org/abs/{p['arxiv']}", "arXiv"
    if p.get("pdf"):
        return p["pdf"], "elib" if "elib.dlr.de" in p["pdf"] else "PDF"
    return None


def render_pub(p):
    authors = esc(p["authors"]).replace(esc(ME), f"<strong>{esc(ME)}</strong>")
    date = (MONTHS[p["month"] - 1] + " " if p.get("month") else "") + str(p["year"])
    links = []
    for lk in (publisher_link(p), free_link(p)):
        if lk:
            links.append(f'<a href="{esc(lk[0])}">{esc(lk[1])}</a>')
    if p.get("code"):
        links.append(f'<a href="{esc(p["code"])}">Code</a>')
    links.append(f'<a class="bib-toggle" href="bib/{p["bibkey"]}.bib" download '
                 f'aria-expanded="false" aria-controls="bib-{p["bibkey"]}">BibTeX</a>')
    note = f' <span class="note">{esc(p["note"])}</span>' if p.get("note") else ""
    return (
        f'<li class="pub" id="{p["bibkey"]}">'
        f'<span class="pub-title">{esc(p["title"])}</span>'
        f'<span class="pub-authors">{authors}</span>'
        f'<span class="pub-venue">{venue_text(p)}{date}.{note}</span>'
        f'<span class="pub-links">{"".join(links)}</span>'
        f'<div class="bib" id="bib-{p["bibkey"]}" hidden><pre>{esc(bibtex(p))}</pre>'
        f'<button type="button" class="bib-copy">Copy</button></div>'
        "</li>"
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
    assign_keys(pubs)
    bibdir = ROOT / "bib"
    bibdir.mkdir(exist_ok=True)
    for old in bibdir.glob("*.bib"):
        old.unlink()
    ordered = sorted(pubs, key=lambda p: (-p["year"], -(p.get("month") or 0)))
    for p in ordered:
        (bibdir / f"{p['bibkey']}.bib").write_text(bibtex(p), encoding="utf-8")
    (ROOT / "publications.bib").write_text(
        "% Publications of Francisco Lázaro, generated from data/publications.yml\n\n"
        + "\n".join(bibtex(p) for p in ordered), encoding="utf-8")
    news = load("news.yml")
    year = str(datetime.date.today().year)
    pages = []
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
        url = SITE if src.stem == "index" else SITE + src.name
        page = page.replace("</head>", f'<link rel="canonical" href="{url}">\n</head>', 1)
        pages.append(url)
        (ROOT / src.name).write_text(page, encoding="utf-8")
        print("built", src.name)
    pages.sort(key=lambda u: (u != SITE, u))
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc></url>\n" for u in pages)
        + "</urlset>\n", encoding="utf-8")
    print("built sitemap.xml")


if __name__ == "__main__":
    main()
