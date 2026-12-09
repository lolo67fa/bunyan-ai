"""Diagrams for the final report, drawn from the implementation (Bunyan purple identity).

    python docs/final/src/diagrams.py            # writes docs/final/img/architecture.svg and ai-workflow.svg

Every box maps to code: backend/main.py, backend/orchestrator/pipeline.py, qa_stage.py,
preview_check.py, backend/agents/*, frontend/, Dockerfile. Labels are SVG text in system fonts.
"""
from html import escape
from pathlib import Path

INK, TEXT, MUTED, ACC = "#17123a", "#3b3560", "#676184", "#5b3fa8"
PAPER, SURF, LAV, GOLD = "#ffffff", "#f3f0fb", "#ece8f8", "#8a6a2f"
OFF_BG, OFF_FG = "#f6efe2", "#7a5a1e"
OK_BG, OK_FG = "#e3f2ea", "#1e6b3e"
FONT = "'IBM Plex Sans', 'Segoe UI', Arial, sans-serif"
MONO = "'IBM Plex Mono', Consolas, monospace"
OUT = Path(__file__).resolve().parents[1] / "img"


class Svg:
    def __init__(self, w, h, title, desc):
        self.parts = []
        self.head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-labelledby="t d" font-family="{FONT}"><title id="t">{escape(title)}</title><desc id="d">{escape(desc)}</desc><defs>'
            + "".join(f'<marker id="{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" '
                      f'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{c}"/></marker>'
                      for k, c in (("a", ACC), ("g", GOLD), ("m", MUTED)))
            + f'</defs><rect width="{w}" height="{h}" fill="{PAPER}"/>')

    def text(self, x, y, s, size=16, color=TEXT, weight=400, anchor="middle", mono=False):
        fam = f' font-family="{MONO}"' if mono else ""
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" '
                          f'text-anchor="{anchor}"{fam}>{escape(s)}</text>')

    def box(self, x, y, w, h, title, lines=(), kind="agent", status=None):
        fill, stroke, sw, dash = {
            "agent": ("#ffffff", ACC, "2.5", ""), "soft": (SURF, "#cfc6ec", "1.5", ""),
            "llm": ("#ffffff", GOLD, "2.5", ' stroke-dasharray="9 6"'), "end": (ACC, ACC, "2.5", ""),
            "off": (OFF_BG, "#d9c7a0", "1.5", ""), "ok": (OK_BG, "#9fd1b3", "1.5", ""),
            "frame": ("none", ACC, "1.5", ' stroke-dasharray="6 6"')}[kind]
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" stroke="{stroke}" '
                          f'stroke-width="{sw}"{dash}/>')
        if kind == "frame":
            return
        tc = {"end": "#ffffff", "off": OFF_FG, "ok": OK_FG}.get(kind, INK)
        sc = {"end": "#ece8f8", "off": OFF_FG, "ok": OK_FG}.get(kind, MUTED)
        rows = len(lines) + (1 if status else 0)
        top = y + h / 2 - rows * 9.5 + 4
        self.text(x + w / 2, top, title, 19, tc, 600)
        for i, ln in enumerate(lines):
            self.text(x + w / 2, top + 22 + i * 19, ln, 15, sc)
        if status:
            self.text(x + w / 2, top + 22 + len(lines) * 19, status, 14, "#ffffff" if kind == "end" else ACC, 500, mono=True)

    def diamond(self, cx, cy, w, h, lines):
        self.parts.append(f'<polygon points="{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}" '
                          f'fill="{LAV}" stroke="{ACC}" stroke-width="2.5"/>')
        for i, ln in enumerate(lines):
            self.text(cx, cy - (len(lines) - 1) * 9 + 5 + i * 18, ln, 15, INK, 600)

    def arrow(self, pts, label=None, at=None, kind="a", anchor="middle", dashed=False):
        color = {"a": ACC, "g": GOLD, "m": MUTED}[kind]
        d = "M" + " L".join(f"{x} {y}" for x, y in pts)
        dash = ' stroke-dasharray="8 6"' if dashed else ""
        self.parts.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2.2"{dash} marker-end="url(#{kind})"/>')
        if label:
            for i, ln in enumerate(label.split("\n")):
                self.parts.append(f'<text x="{at[0]}" y="{at[1] + i * 17}" font-size="14.5" fill="{TEXT if kind == "a" else color}" '
                                  f'text-anchor="{anchor}" paint-order="stroke" stroke="{PAPER}" stroke-width="5" '
                                  f'stroke-linejoin="round">{escape(ln)}</text>')

    def save(self, name):
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / name).write_text(self.head + "".join(self.parts) + "</svg>\n", encoding="utf-8")


def architecture():
    s = Svg(1600, 940, "BUNYAN AI system architecture",
            "Browser, React frontend, FastAPI backend, Business Analyst (mock; Claude only in protected mode), orchestrator, "
            "four deterministic agents, QA in Chromium with the preview rendering check, storage, preview and ZIP, "
            "one Docker image on Railway.")
    s.box(280, 30, 1020, 760, "", kind="frame")
    s.text(300, 58, "One Docker image on Railway · non-root · health check /health (60 s) · volume /data", 15, ACC, 600, anchor="start")
    s.box(40, 110, 200, 110, "User", ["web browser", "idea in Arabic or English"], "soft")
    s.box(310, 90, 240, 130, "React 19 + Vite", ["idea, review, stages,", "Tests view, preview", "Arabic interface"])
    s.box(600, 90, 290, 130, "FastAPI backend", ["REST API, signed guest cookie", "owner check on every route", "quotas, Origin check"])
    s.box(940, 80, 330, 150, "1 · Business Analyst", ["idea → requirements.json", "mock mode: live demo", "llm mode: protected, off"])
    s.box(1340, 90, 230, 130, "Anthropic Claude API", ["claude-opus-5-5", "access codes + $5 budget", "switched off on the demo"], "llm")
    s.box(1340, 280, 230, 120, "GitHub + Actions", ["CI on every push / PR", "Docker image check", "manual paid BA test"], "soft")
    s.arrow([(240, 165), (306, 165)], "HTTPS", (273, 156))
    s.arrow([(550, 155), (596, 155)])
    s.arrow([(890, 155), (936, 155)])
    s.arrow([(1270, 155), (1336, 155)], kind="g", dashed=True)
    s.arrow([(1455, 280), (1455, 224)], "paid test", (1500, 256), kind="g", dashed=True)
    s.box(310, 280, 960, 74, "Orchestrator · backend/orchestrator/pipeline.py",
          ["starts only after approval · runs agents 2–5 in order · validates every hand-off (Pydantic)"])
    s.arrow([(745, 220), (745, 276)], "approve →\nbackground task", (760, 242), anchor="start")
    y = 420
    s.box(310, y, 210, 110, "2 · Architect", ["→ architecture.json", "deterministic rules"])
    s.box(560, y, 210, 110, "3 · Developer", ["→ index.html, style.css,", "app.js (CRUD template)"])
    s.box(810, y, 210, 110, "4 · QA Tester", ["8 checks → test_report.json", "+ preview rendering check"])
    s.box(1060, y, 210, 110, "5 · Project Manager", ["→ project_plan.md,", "risks.md (rules)"])
    s.arrow([(415, 354), (415, 416)])
    s.arrow([(520, 475), (556, 475)])
    s.arrow([(770, 475), (806, 475)])
    s.arrow([(1020, 475), (1056, 475)])
    s.arrow([(915, 420), (915, 390), (665, 390), (665, 416)], "repair ≤ 2 · re-test only if files changed", (790, 382))
    s.box(810, 588, 210, 100, "Playwright + Chromium", ["real browser · sandboxed", "preview as the user gets it"], "soft")
    s.arrow([(915, 530), (915, 584)])
    s.box(310, 570, 460, 140, "Project storage · /data volume",
          ["project.json, requirements.json, architecture.json,", "app/, test_report.json, preview_check.json,",
           "repair_history.json, project_plan.md, risks.md"], "soft")
    s.arrow([(415, 530), (415, 566)])
    s.box(1060, 570, 210, 140, "Preview + ZIP", ["one sandboxed document", "(CSP sandbox + hashes)", "download all files"], "end")
    s.arrow([(1165, 530), (1165, 566)])
    s.arrow([(1165, 710), (1165, 830), (140, 830), (140, 224)], "result returned to the user", (650, 822))
    s.text(40, 880, "Only the Business Analyst can call a model, and only in protected llm mode (off on the public demo). "
           "Agents 2–5 are deterministic; the AI repair strategy is experimental and off.", 15.5, TEXT, anchor="start")
    s.text(40, 908, "Dashed gold = paid Claude path, switched off in production. Railway: one service, volume /data, "
           "deployed by scripts/railway_deploy.py.", 15.5, MUTED, anchor="start")
    s.save("architecture.svg")


def workflow():
    s = Svg(1600, 1000, "BUNYAN AI workflow from idea to application",
            "Idea, Business Analyst with clarification loop, review and approval, Architect, Developer, QA in Chromium, "
            "repair loop of at most two repairs, preview rendering check, Project Manager, completed or failed.")
    ya, ha = 150, 110
    s.box(40, ya, 200, ha, "1 · Idea", ["Arabic or English", "3–4,000 characters"], "soft")
    s.box(300, ya, 240, ha, "2 · Business Analyst", ["mock on the demo", "→ requirements.json"], status="analyzing")
    s.diamond(690, 205, 200, 130, ["Clear and", "in scope?"])
    s.box(580, 20, 220, 74, "3 · Clarification", ["user answers questions"], "soft", status="awaiting_clarification")
    s.box(590, 300, 200, 56, "Rejected", [], "off")
    s.text(800, 333, "unsupported features listed", 14.5, OFF_FG, anchor="start")
    s.box(850, ya, 220, ha, "4 · User review", ["nothing is built yet"], status="awaiting_approval")
    s.diamond(1180, 205, 160, 120, ["Approve?"])
    s.arrow([(240, 205), (296, 205)])
    s.arrow([(540, 205), (588, 205)])
    s.arrow([(690, 140), (690, 98)], "missing info", (700, 124), anchor="start")
    s.arrow([(580, 57), (470, 57), (470, 146)], "answers saved,\nre-analysed", (520, 40))
    s.arrow([(690, 270), (690, 296)])
    s.text(600, 288, "out of scope", 14.5, TEXT, anchor="end")
    s.arrow([(790, 205), (846, 205)], "ready", (818, 196))
    s.arrow([(1070, 205), (1098, 205)])
    s.arrow([(1180, 145), (1180, 8), (420, 8), (420, 146)], None)
    s.text(1000, 28, "request changes (feedback ≥ 3 characters)", 14.5, TEXT)
    s.arrow([(1260, 205), (1320, 205), (1320, 372), (145, 372), (145, 416)])
    s.text(1330, 198, "approve", 14.5, TEXT, anchor="start")
    s.text(1000, 364, "orchestrator starts in the background", 14.5, TEXT)
    yb, hb = 420, 110
    cy = yb + hb / 2
    s.box(40, yb, 190, hb, "5 · Architect", ["→ architecture.json"], status="designing")
    s.box(270, yb, 190, hb, "6 · Developer", ["→ index.html,", "style.css, app.js"], status="developing")
    s.box(500, yb, 210, hb, "7 · QA Tester", ["8 checks, Playwright", "in Chromium"], status="testing")
    s.diamond(810, cy, 160, 120, ["QA", "result?"])
    s.box(950, yb, 190, hb, "Preview check", ["rendered as the", "user's browser gets it"], "ok")
    s.box(1180, yb, 190, hb, "9 · Project Manager", ["plan + risks from", "the real results"], status="documenting")
    s.box(1400, yb, 170, hb, "10 · Completed", ["preview, ZIP,", "Tests view"], "end", status="completed")
    s.arrow([(230, cy), (266, cy)])
    s.arrow([(460, cy), (496, cy)])
    s.arrow([(710, cy), (730, cy)])
    s.arrow([(890, cy), (946, cy)], "passed", (918, cy - 9))
    s.arrow([(1140, cy), (1176, cy)])
    s.arrow([(1370, cy), (1396, cy)])
    s.box(1400, 640, 170, 120, "Failed", ["QA blocked or a", "stage error:", "code shown, files kept"], "off")
    s.arrow([(810, cy - 60), (810, 398), (1590, 398), (1590, 700), (1574, 700)], "blocked", (1530, 392), kind="m",
            anchor="end")
    yc = 690
    s.diamond(810, yc, 190, 120, ["8 · Repairs", "used < 2?"])
    s.box(480, yc - 50, 210, 100, "Repair", ["restore_from_contracts", "(deterministic)"], status="repairing")
    s.diamond(330, yc, 160, 120, ["Files", "changed?"])
    s.arrow([(810, cy + 60), (810, yc - 62)], "failed", (820, cy + 82), anchor="start")
    s.arrow([(715, yc), (694, yc)])
    s.text(705, yc - 12, "yes", 14.5, TEXT)
    s.arrow([(480, yc), (414, yc)])
    s.arrow([(330, yc - 60), (330, 600), (560, 600), (560, 534)], "yes → QA re-tests", (350, 592), anchor="start")
    s.arrow([(905, yc), (1010, yc), (1010, 534)])
    s.text(915, yc + 28, "no: 2 repairs used →", 14.5, TEXT, anchor="start")
    s.text(915, yc + 45, "failure reported", 14.5, TEXT, anchor="start")
    s.arrow([(330, yc + 60), (330, 820), (1080, 820), (1080, 534)], "no: stop (no_change), nothing claimed, no re-test",
            (700, 812))
    s.text(40, 880, "Only the Business Analyst can use Claude (protected llm mode, off on the public demo). The AI repair strategy "
           "is experimental and off; the live repair is deterministic.", 15.5, TEXT, anchor="start")
    s.text(40, 908, "Repairs: at most 2, counted only if a file changed (SHA-256); QA re-tests after each one. If QA still "
           "fails, the run completes with qa = failed and the PM reports it.", 15.5, MUTED, anchor="start")
    s.text(40, 936, "Preview check: verified / failed / unavailable, shown next to the 8 checks; the app is 'ready' only "
           "when the preview is verified. Status names are the real values in pipeline.py.", 15.5, MUTED, anchor="start")
    s.save("ai-workflow.svg")


if __name__ == "__main__":
    architecture()
    workflow()
    print("written to", OUT)
