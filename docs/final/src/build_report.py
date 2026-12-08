"""Builds docs/final/BUNYAN-AI-Final-Project-Report.pdf from the Markdown source.

    python docs/final/src/build_report.py [--edge PATH]

Needs Python with `markdown` and `pypdf`, and Microsoft Edge or Chrome (headless print to PDF).
Two passes: the first finds the page of every section, the second writes them into the contents.
"""
import argparse
import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown
from pypdf import PdfReader

FINAL = Path(__file__).resolve().parents[1]
REPO = FINAL.parents[1]
SOURCE = FINAL / "BUNYAN-AI-Final-Project-Report.md"
PDF = FINAL / "BUNYAN-AI-Final-Project-Report.pdf"
EDGES = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
         r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", "microsoft-edge", "google-chrome", "chromium"]

CSS = """
@page { size: A4; margin: 17mm 15mm 19mm;
  @bottom-left { content: "BUNYAN AI · Final Project Report"; font: 8pt 'IBM Plex Sans', sans-serif; color: #8a83a8; }
  @bottom-right { content: counter(page); font: 600 8.5pt 'IBM Plex Sans', sans-serif; color: #5b3fa8; } }
@page cover { margin: 0; @bottom-left { content: none } @bottom-right { content: none } }
@page wide { size: A4 landscape; margin: 14mm 14mm 17mm; }
:root { --ink:#17123a; --text:#3b3560; --muted:#676184; --acc:#5b3fa8; --lav:#ece8f8; --line:#e2dcf3; --soft:#f7f5fd; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; font-family: 'IBM Plex Sans', 'IBM Plex Sans Arabic', 'Segoe UI', sans-serif; font-size: 9.6pt;
  line-height: 1.5; color: var(--text); }
bdi, [lang=ar] { font-family: 'IBM Plex Sans Arabic', sans-serif; }
a { color: var(--acc); text-decoration: none; border-bottom: 1px solid #d9d0f2; }
code { font-family: 'IBM Plex Mono', monospace; font-size: .86em; background: var(--soft); border: 1px solid var(--line);
  border-radius: 3px; padding: 0 .25em; overflow-wrap: anywhere; }
h1, h2, h3 { color: var(--ink); font-weight: 600; line-height: 1.25; break-after: avoid; }
h2 { font-size: 18pt; margin: 0 0 4mm; padding-bottom: 2.5mm; border-bottom: 2px solid var(--acc); break-before: page; }
h2 .num { color: var(--acc); margin-right: 2mm; }
h3 { font-size: 12pt; margin: 6mm 0 2mm; color: var(--acc); }
p { margin: 0 0 2.6mm; } ul, ol { margin: 0 0 3mm; padding-left: 5.5mm; } li { margin: .6mm 0; }
table { width: 100%; border-collapse: collapse; margin: 2mm 0 4.5mm; font-size: 8.4pt; break-inside: auto; }
thead { display: table-header-group; }
tr { break-inside: avoid; }
th { background: var(--lav); color: var(--ink); text-align: left; font-weight: 600; padding: 1.6mm 2mm; border-bottom: 1px solid #cfc6ec; }
td { padding: 1.5mm 2mm; border-bottom: 1px solid var(--line); vertical-align: top; overflow-wrap: anywhere; }
td:first-child, th:first-child { min-width: 19mm; } td:first-child code { white-space: nowrap; font-size: 7pt; }
td.id { white-space: nowrap; min-width: 11mm; font-weight: 600; color: var(--ink); }
tr:nth-child(even) td { background: #fcfbff; }
table.kv td:first-child { width: 26%; font-weight: 600; color: var(--ink); }
table.kv th { display: none; }
.wide-page { page: wide; }
.wide-page table { font-size: 7.6pt; }
.wide-page h3 { margin-top: 0; }
figure { margin: 3mm 0 5mm; break-inside: avoid; text-align: center; }
figure img { max-width: 100%; max-height: 118mm; border: 1px solid var(--line); border-radius: 6px; }
figure.diagram img { max-height: 160mm; border: 0; }
figcaption { font-size: 8.3pt; color: var(--muted); margin-top: 1.5mm; }
.shots { display: grid; grid-template-columns: 1fr 1fr; gap: 4mm 5mm; }
.shots figure { margin: 0; } .shots figure img { max-height: 62mm; }
/* cover */
.cover { page: cover; height: 297mm; position: relative; background: #1e1b4b; color: #f4f1ff; padding: 30mm 22mm;
  display: flex; flex-direction: column; break-after: page; overflow: hidden; }
.cover .brand { display: flex; align-items: center; gap: 5mm; font-size: 14pt; font-weight: 600; letter-spacing: 1px; }
.cover .brand svg { height: 15mm; width: auto; }
.cover h1 { color: #fff; font-size: 34pt; line-height: 1.12; margin: 34mm 0 6mm; max-width: 150mm; }
.cover .sub { font-size: 13.5pt; color: #c9bff2; max-width: 150mm; line-height: 1.45; }
.cover .rule { width: 22mm; height: 1.4mm; background: #b8962f; margin: 10mm 0; }
.cover .meta { margin-top: auto; font-size: 10pt; color: #d9d2f7; line-height: 1.7; }
.cover .meta b { color: #fff; }
.cover .team { margin-top: 6mm; display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 2mm 6mm; font-size: 9.5pt; }
.cover .team div { border-top: 1px solid #4b3f8f; padding-top: 1.5mm; } .cover .team span { color: #a99be6; display: block; font-size: 8pt; }
/* contents */
.toc { break-after: page; } .toc h2 { break-before: auto; }
.toc ol { list-style: none; padding: 0; margin: 0; } .toc li { display: flex; gap: 2mm; margin: 0; padding: 0.75mm 0; border-bottom: 1px dotted #e4ddf6; font-size: 9.4pt; } .toc a { border: 0; }
.toc li.l2 { font-weight: 600; color: var(--ink); padding-top: 2.2mm; } .toc li.l3 { padding-left: 7mm; font-size: 8.8pt; }
.toc .t { flex: 1; } .toc .p { color: var(--acc); font-weight: 600; min-width: 8mm; text-align: right; }
"""

TEAM = [("Ghala Alshreef", "Founder & project lead · Business Analyst"), ("Naifah", "Software Architect agent"),
        ("Yara", "Developer agent"), ("Sara", "QA Tester agent"), ("Jood", "Frontend · Project Manager agent"),
        ("Alanoud", "Backend API")]


def find_browser(arg):
    for cand in ([arg] if arg else []) + EDGES:
        if cand and (Path(cand).exists() or shutil.which(cand)):
            return cand
    sys.exit("Edge or Chrome not found: pass --edge PATH")


def cover():
    logo = (REPO / "frontend/brand/logo/bunyan-mark-dark.svg").read_text(encoding="utf-8")
    logo = re.sub(r"<\?xml[^>]*>", "", logo)
    team = "".join(f"<div><b>{html.escape(n)}</b><span>{html.escape(r)}</span></div>" for n, r in TEAM)
    return f"""<section class="cover"><div class="brand">{logo}<span>BUNYAN AI · <bdi lang="ar">بُنيان</bdi></span></div>
<h1>From an idea to a tested web application, with five AI agents</h1>
<p class="sub">Final project report: product requirements, system architecture and AI workflow, technology decisions,
challenges, testing and results, team contributions and links.</p><div class="rule"></div>
<div class="meta"><b>Tuwaiq Club · King Saud University</b><br>Six-member team · December 2026<br>
Repository: github.com/lolo67fa/bunyan-ai<br>Live platform: bunyan-production-dfa4e72b.up.railway.app
<div class="team">{team}</div></div></section>"""


def body_html(pages=None):
    text = SOURCE.read_text(encoding="utf-8")
    text = re.sub(r"^# .*\n", "", text, count=1)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"(?m)^([^\n|#>*\-\d\s][^\n]*)\n(\s*(?:[-*]|\d+\.) )", r"\1\n\n\2", text)  # lists after a paragraph
    text = re.sub(r"(?m)^ {2,3}(?=\S)", "    ", text)  # nested list items: python-markdown needs 4 spaces
    text = re.sub(r"(?m)^(\s+\S[^\n]*)\n(?=(?:[-*]|\d+\.) )", r"\1\n\n", text)  # an item after an indented line
    # Every Arabic phrase is isolated, so it never reorders the English text around it.
    text = re.sub(r'<bdi lang="ar">(.*?)</bdi>', r"\1", text)
    text = re.sub(r"[؀-ۿ][؀-ۿً-ٟ\s…،]*[؀-ۿ…]|[؀-ۿ]",
                  lambda m: f'<bdi lang="ar">{m.group(0)}</bdi>', text)
    out = markdown.markdown(text, extensions=["tables", "sane_lists", "toc"])
    # figures: an image alone in a paragraph becomes a figure with its alt text as caption
    def fig(m):
        src, alt = m.group(2), html.unescape(m.group(1))
        cls = "diagram" if src.endswith(".svg") else "shot"
        return f'<figure class="{cls}"><img src="{src}" alt="{html.escape(alt)}"><figcaption>{html.escape(alt)}</figcaption></figure>'
    out = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)" ?/?></p>', fig, out)
    # screenshots two per row
    out = re.sub(r'((?:<figure class="shot">.*?</figure>\s*){2,})',
                 lambda m: f'<div class="shots">{m.group(1)}</div>', out, flags=re.S)
    # short IDs (FR-01, US-3, E07) never break across lines
    out = re.sub(r"<td>((?:FR|NFR|US|AC|E)-?\d{1,2})</td>", r'<td class="id">\1</td>', out)
    # the key/value table of §1.1 (empty header row)
    out = out.replace("<table>\n<thead>\n<tr>\n<th></th>\n<th></th>", '<table class="kv">\n<thead>\n<tr>\n<th></th>\n<th></th>', 1)
    # tables with 7+ columns go on a landscape page together with their heading and legend
    def wide(m):
        return f'<div class="wide-page">{m.group(0)}</div>'
    out = re.sub(r'<h3 id="46-experiments">.*?</table>', wide, out, flags=re.S)
    out = re.sub(r'<h2 id="(\d)-', lambda m: f'<h2 id="{m.group(1)}-', out)
    # contents from the headings
    heads = re.findall(r'<h([23]) id="([^"]+)">(.*?)</h\1>', out)
    items = []
    for level, hid, title in heads:
        plain = re.sub(r"<[^>]+>", "", title)
        page = (pages or {}).get(plain, "")
        items.append(f'<li class="l{level}"><a class="t" href="#{hid}">{title}</a><span class="p">{page}</span></li>')
    toc = f'<section class="toc"><h2 id="contents">Contents</h2><ol>{"".join(items)}</ol></section>'
    return cover() + toc + out, [re.sub(r"<[^>]+>", "", t) for _, _, t in heads]


def render(browser, pages=None):
    content, titles = body_html(pages)
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>BUNYAN AI · Final Project Report</title>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600&family=IBM+Plex+Sans+Arabic:wght@400;600&family=IBM+Plex+Mono&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>{content}</body></html>"""
    page = FINAL / "_build.html"
    page.write_text(doc, encoding="utf-8")
    try:
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                        "--virtual-time-budget=15000", f"--print-to-pdf={PDF}", page.as_uri()],
                       check=True, capture_output=True, timeout=300)
    finally:
        page.unlink(missing_ok=True)
    return titles


def page_numbers(titles):
    reader = PdfReader(str(PDF))
    texts = [" ".join(p.extract_text().split()) for p in reader.pages]
    # the body starts after the last contents page (the one listing the final heading)
    last = " ".join(titles[-1].split())
    start = next((i for i in range(1, len(texts)) if last in texts[i]), 1) + 1
    found = {}
    for title in titles:
        needle = " ".join(title.split())
        for i in range(start, len(texts)):  # headings appear in order
            if needle in texts[i]:
                found[title] = i + 1
                start = i
                break
    return found, len(reader.pages)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--edge")
    browser = find_browser(parser.parse_args().edge)
    titles = render(browser)
    pages, _ = page_numbers(titles)
    render(browser, pages)
    pages2, total = page_numbers(titles)
    missing = [t for t in titles if t not in pages2]
    print(f"{PDF.name}: {total} pages; sections located {len(pages2)}/{len(titles)}" + (f"; missing {missing}" if missing else ""))


if __name__ == "__main__":
    main()
