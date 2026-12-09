"""Builds docs/final/BUNYAN-AI-Final-Project-Report.pdf from the Markdown source.

    python docs/final/src/build_report.py [--edge PATH]

Needs Python with `markdown` and `pypdf`, and Microsoft Edge or Chrome (headless print to PDF).
Two passes: the first finds the page of every section, the second writes them into the contents.
"""
import argparse
import base64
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
.wide-page { }
.keep { break-inside: avoid; }
.affil { break-inside: avoid; margin: 5mm 0 5mm; padding: 4.5mm 6mm; border: 1px solid var(--line); border-left: 3px solid var(--acc);
  border-radius: 2mm; background: var(--soft); }
.affil h4 { margin: 0 0 2mm; font-size: 11pt; color: var(--acc); font-weight: 600; }
.affil p { margin: 0; line-height: 1.65; color: var(--ink); }
.affil .lead-by { margin-top: 2.5mm; color: var(--muted); font-size: 8.6pt; text-transform: uppercase; letter-spacing: .6px; }
.affil .name { font-size: 11pt; font-weight: 600; color: var(--ink); }
.diagram-page { break-after: page; }
.diagram-page + * { break-before: page; }
.diagram-page h3 { margin: 1mm 0 2mm; } .diagram-start { break-before: page; }
.diagram-page figure { margin: 0; } .diagram-page figure.diagram img { display: block; margin: 0 auto; height: 222mm; max-height: none; width: auto; max-width: 100%; }
.diagram-page figcaption { margin-top: 2mm; }
.wide-page table { font-size: 8.1pt; line-height: 1.4; table-layout: fixed; }
.wide-page td, .wide-page th { padding: 1.15mm 1.5mm; }
.wide-page td code { font-size: 7.2pt; overflow-wrap: anywhere; word-break: normal; }
.wide-page td:first-child, .wide-page th:first-child { min-width: 0; }
table.exp th:nth-child(1) { width: 6%; } table.exp th:nth-child(2) { width: 13%; } table.exp th:nth-child(3) { width: 12%; }
table.exp th:nth-child(4) { width: 14%; } table.exp th:nth-child(5) { width: 10%; } table.exp th:nth-child(6) { width: 12%; }
table.exp th:nth-child(7) { width: 14%; } table.exp th:nth-child(8) { width: 19%; }
table.team th:nth-child(1) { width: 17%; } table.team th:nth-child(2) { width: 14%; } table.team th:nth-child(3) { width: 13%; }
table.team th:nth-child(4) { width: 33%; } table.team th:nth-child(5) { width: 23%; }
table.team td:first-child code { font-size: 7pt; white-space: normal; overflow-wrap: anywhere; }
.wide-page h3 { margin-top: 0; }
figure { margin: 3mm 0 5mm; break-inside: avoid; text-align: center; }
figure img { max-width: 100%; max-height: 118mm; border: 1px solid var(--line); border-radius: 6px; }
figure.diagram img { max-height: 160mm; border: 0; }
figcaption { font-size: 8.3pt; color: var(--muted); margin-top: 1.5mm; }
.shots { display: grid; grid-template-columns: 1fr 1fr; gap: 4mm 5mm; }
.shots figure { margin: 0; } .shots figure img { max-height: 62mm; }
/* cover: inspired by the live site's homepage hero (night-time Riyadh, docs: frontend/src/styles/landing.css) */
.cover { page: cover; height: 297mm; position: relative; background: #0b0d1f; color: #f4f2fa; break-after: page;
  overflow: hidden; isolation: isolate; font-family: 'IBM Plex Sans', sans-serif; }
.cover .bg { position: absolute; inset: 0 0 auto 0; height: 168mm; z-index: -2; }
.cover .bg img { width: 100%; height: 100%; object-fit: cover; object-position: 63% 30%; }
.cover::before { content: ''; position: absolute; inset: 0 0 auto 0; height: 170mm; z-index: -1;
  background: linear-gradient(180deg, rgb(11 13 31 / .55) 0%, rgb(11 13 31 / .08) 28%, rgb(11 13 31 / .5) 58%, #0b0d1f 84%),
              linear-gradient(90deg, rgb(11 13 31 / .7) 0%, rgb(11 13 31 / 0) 60%); }
.cover .nav { display: flex; align-items: center; justify-content: space-between; padding: 14mm 18mm 0; }
.cover .brand { display: flex; align-items: center; gap: 3.5mm; font-size: 12.5pt; font-weight: 600; letter-spacing: .6px; color: #f4f2fa; }
.cover .brand svg { height: 10mm; width: auto; }
.cover .nav .tag { font-size: 8.5pt; color: #c8c4da; border: 1px solid rgb(255 255 255 / .22); background: rgb(255 255 255 / .06);
  border-radius: 999px; padding: 1.6mm 4mm; }
.cover .hero { position: absolute; left: 18mm; right: 18mm; top: 92mm; }
.cover .eyebrow { display: flex; align-items: center; gap: 3mm; font-size: 9.5pt; font-weight: 500; color: #c9bff2; letter-spacing: .3px; }
.cover .eyebrow::before { content: ''; width: 8mm; height: 1px; background: #e3c998; }
.cover h1 { color: #f4f2fa; font-size: 33pt; line-height: 1.08; font-weight: 700; letter-spacing: -.3px; margin: 5mm 0 5mm; max-width: 165mm; }
.cover .grad { background: linear-gradient(100deg, #f4f2fa 5%, #c9bff2 55%, #e3c998 100%); -webkit-background-clip: text;
  background-clip: text; color: transparent; }
.cover .lead { font-size: 11.5pt; line-height: 1.65; color: #c8c4da; max-width: 160mm; margin: 0; }
.cover .actions { display: flex; gap: 3.5mm; margin-top: 7mm; }
.cover .btn { display: inline-flex; align-items: center; gap: 2.5mm; border-radius: 999px; padding: 2.6mm 6mm; font-size: 9.5pt;
  font-weight: 600; border: 1px solid transparent; }
.cover .btn.primary { background: linear-gradient(135deg, #f1edff 0%, #c9bff2 100%); color: #17123a; }
.cover .btn.ghost { background: rgb(255 255 255 / .06); border-color: rgb(255 255 255 / .22); color: #f4f2fa; }
.cover .agents { display: grid; grid-template-columns: 1fr 1.35fr; gap: 4mm; margin-top: 9mm; }
.cover .agents div { border: 1px solid rgb(201 191 242 / .18); border-radius: 3.5mm; padding: 3.5mm 4.5mm; background: rgb(30 27 75 / .6); }
.cover .agents .k { font-family: 'IBM Plex Mono', monospace; font-size: 7.5pt; color: #e3c998; letter-spacing: 1.2px; display: block; margin-bottom: 1.2mm; }
.cover .agents b { display: block; color: #f4f2fa; font-size: 10pt; margin-bottom: 1mm; }
.cover .agents span.d { font-size: 8.6pt; color: #c8c4da; line-height: 1.5; }
.cover .foot { position: absolute; left: 18mm; right: 18mm; bottom: 14mm; }
.cover .meta { display: flex; justify-content: space-between; align-items: flex-end; font-size: 9pt; color: #c8c4da; line-height: 1.6; }
.cover .meta b { color: #f4f2fa; }
.cover .coords { font-family: 'IBM Plex Mono', monospace; font-size: 8pt; color: #e3c998; letter-spacing: 1.6px; text-align: right; }
.cover .coords span { display: block; color: #9692ae; letter-spacing: .8px; }
.cover .team { margin-top: 5mm; display: grid; grid-template-columns: repeat(3, 1fr); gap: 2mm 6mm; font-size: 9pt; }
.cover .team div { border-top: 1px solid rgb(201 191 242 / .18); padding-top: 1.5mm; }
.cover .team span { color: #9692ae; display: block; font-size: 7.8pt; }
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
    hero = (REPO / "frontend/public/landing/hero-1600.webp").as_uri()  # the same photo as the site's homepage
    team = "".join(f"<div><b>{html.escape(n)}</b><span>{html.escape(r)}</span></div>" for n, r in TEAM)
    return f"""<section class="cover"><div class="bg"><img src="{hero}" alt=""></div>
<div class="nav"><div class="brand">{logo}<span>BUNYAN AI</span></div></div>
<div class="hero">
<span class="eyebrow">Tuwaiq Club · King Saud University · Riyadh</span>
<h1>From an idea to a tested web application, <span class="grad">with a five-agent pipeline.</span></h1>
<p class="lead">Product requirements, system architecture and AI workflow, technology decisions, challenges,
testing and results, team contributions and links.</p>
<div class="actions"><a class="btn primary" href="https://bunyan-production-dfa4e72b.up.railway.app">Open the live platform →</a>
<a class="btn ghost" href="https://drive.google.com/file/d/1SSKTCSMvHQsBlkDPmS0P_UUBFXyvuWCb/view?usp=drivesdk">Watch the demo ▶</a>
<a class="btn ghost" href="https://github.com/lolo67fa/bunyan-ai">GitHub repository</a></div>
<div class="agents">
<div><span class="k">01 · LANGUAGE MODEL</span><b>Business Analyst</b><span class="d">Claude in a protected mode, switched off
on the public site. Visitors get a free deterministic mock.</span></div>
<div><span class="k">02–05 · DETERMINISTIC</span><b>Architect · Developer · QA Tester · Project Manager</b><span class="d">Rules,
a tested template, real-browser checks and reports from real results. No language model; an experimental AI repair
strategy exists but is off and has never run with a paid request.</span></div>
</div></div>
<div class="foot"><div class="meta"><div><b>Six-member team</b><br>github.com/lolo67fa/bunyan-ai<br>
bunyan-production-dfa4e72b.up.railway.app</div>
<p class="coords">RUH · 24.7136° N · 46.6753° E<span>RIYADH, SAUDI ARABIA</span></p></div>
<div class="team">{team}</div></div></section>"""


def rotated_svg(path):
    """The diagram turned a quarter turn (counter-clockwise), as a data URI, so it fills a portrait page."""
    svg = path.read_text(encoding="utf-8")
    m = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg)
    w, h = int(m.group(1)), int(m.group(2))
    wrapped = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {h} {w}" width="{h}" height="{w}">'
               f'<g transform="translate(0 {w}) rotate(-90)">{svg}</g></svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(wrapped.encode("utf-8")).decode("ascii")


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
        if cls == "diagram":
            src = rotated_svg(FINAL / src)
        return f'<figure class="{cls}"><img src="{src}" alt="{html.escape(alt)}"><figcaption>{html.escape(alt)}</figcaption></figure>'
    out = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)" ?/?></p>', fig, out)
    # screenshots two per row
    out = re.sub(r'((?:<figure class="shot">.*?</figure>\s*){2,})',
                 lambda m: f'<div class="shots">{m.group(1)}</div>', out, flags=re.S)
    # short IDs (FR-01, US-3, E07) never break across lines
    out = re.sub(r"<td>((?:FR|NFR|US|AC|E)-?\d{1,2})</td>", r'<td class="id">\1</td>', out)
    # the key/value table of §1.1 (empty header row)
    out = out.replace("<table>\n<thead>\n<tr>\n<th></th>\n<th></th>", '<table class="kv">\n<thead>\n<tr>\n<th></th>\n<th></th>', 1)
    # tables with 7+ columns: fixed column widths, kept with their heading and legend
    def wide(m):
        return f'<div class="wide-page">{m.group(0)}</div>'
    # the automated-results table and its source line stay on one page
    out = re.sub(r'<h3 id="45-[^"]*">.*?</table>\s*<p>Source:.*?</p>', lambda m: f'<div class="keep">{m.group(0)}</div>', out, count=1, flags=re.S)
    out = re.sub(r'<h3 id="46-experiments">.*?</table>', lambda m: wide(m).replace("<table>", '<table class="exp">', 1), out, flags=re.S)
    out = re.sub(r'<h2 id="5-[^"]*">.*?</table>', lambda m: wide(m).replace("<table>", '<table class="team">', 1), out, count=1, flags=re.S)
    # each diagram gets its own portrait page (turned a quarter turn), with its heading
    def diagram(m):
        return f'<div class="diagram-page">{m.group(0)}</div>'
    out = re.sub(r'<h2 id="2-[^"]*">.*?<figure class="diagram">.*?</figure>', diagram, out, count=1, flags=re.S)
    out = re.sub(r'<h3 id="22-[^"]*">.*?<figure class="diagram">.*?</figure>', diagram, out, count=1, flags=re.S)
    out = out.replace('<div class="diagram-page"><h3 id="22-', '<div class="diagram-page diagram-start"><h3 id="22-', 1)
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
