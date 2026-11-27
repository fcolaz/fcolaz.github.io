# fcolaz.github.io

Personal page of Francisco Lázaro, served by GitHub Pages.

## Updating

1. **New paper** – add an entry at the top of `data/publications.yml`
   (fields are explained at the top of the file; `topics` decides which research page lists it).
2. **News** – add a line to `data/news.yml`.
3. **Text** – edit the templates in `src/` (`_header.html`, `_footer.html` and `_head.html` are shared by all pages).
4. Rebuild and commit (this also regenerates `bib/*.bib`, `publications.bib` and `sitemap.xml`) the generated pages:

```bash
pip install pyyaml      # once
python3 build.py
git add -A && git commit -m "Update publications" && git push
```

Each publication shows a button to the published version (via its DOI), one to the free version (arXiv if available, otherwise elib/PDF) and a BibTeX button that opens the entry on the page with a copy button (without JavaScript it downloads `bib/<key>.bib`).

The `*.html` and `.bib` files are generated, so edit `src/` and `data/`, not those files.
Fonts (Inter, Source Serif 4, SIL OFL) are self-hosted in `assets/fonts/`, so the site makes no requests to Google or other CDNs.
