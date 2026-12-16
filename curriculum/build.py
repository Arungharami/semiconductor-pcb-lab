"""Generate the static PCB catalog and matching PDF lessons. Requires ReportLab."""
import re
import json
from preview import generate
from dataclasses import dataclass
from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Table, TableStyle

SOURCE = Path(__file__).resolve().parent
SITE = SOURCE.parent / "site"
LPKF = "https://www.lpkf.com/en/industries-technologies/research-in-house-pcb-prototyping/products/lpkf-protomat-s64"
KICAD = "https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html"
LIBRARY_NOTE = (
    "Every lesson includes an editable KiCad project and a printable PDF. "
    "Lab fabrication and powered bench validation are pending."
)
STYLES = {
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=26, leading=29, spaceAfter=10, textColor=colors.HexColor("#0c272b")),
    "section": ParagraphStyle("section", fontName="Helvetica-Bold", fontSize=13, leading=16, spaceBefore=12, spaceAfter=4, textColor=colors.HexColor("#125c49")),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=10, leading=14, spaceAfter=6, alignment=TA_LEFT),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=9, leading=12),
}


@dataclass(frozen=True)
class Board:
    number: int
    name: str
    goal: str
    parts: str
    connections: str
    layout: str
    test: str

    @property
    def slug(self):
        return re.sub(r"[^a-z0-9]+", "-", self.name.lower()).strip("-")

    @property
    def two_layers(self):
        return self.number > 20

    @property
    def track(self):
        return "double" if self.two_layers else "single"

    @property
    def layer_label(self):
        return "Double-sided" if self.two_layers else "Single-sided"

    @property
    def kicad(self):
        if self.number == 1:
            return "/downloads/transistor-switch-kit.zip"
        return f"/downloads/kicad/{self.slug}-kicad.zip"

    @property
    def cam(self):
        if self.two_layers:
            return "F.Cu + B.Cu + Edge.Cuts + Excellon. Check top-to-bottom registration and continuity across each layer transition."
        return "B.Cu + Edge.Cuts + Excellon. Mount through-hole parts on the blank face and solder on the copper face."

    @property
    def nets(self):
        return [tuple(row.split(": ", 1)) for row in self.connections.split("; ")]

    @property
    def status(self):
        if self.number == 1:
            return "KiCad and CAM kit available. KiCad checks passed. Supervised fabrication and bench validation are pending."
        return "Editable KiCad schematic and routed PCB available. Review part fit and obtain operator approval before fabrication."


def records(filename):
    for line in (SOURCE / filename).read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            yield tuple(line.split("|"))


WORKFLOW = list(records("workflow.txt"))
BOARDS = [Board(number, *row) for number, row in enumerate(records("boards.txt"), 1)]


def page(title, body, script=""):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Learn to design, mill, assemble and test printed circuit boards with the Semiconductor PCB Lab.">
<meta name="robots" content="noindex">
<title>{escape(title)} · Semiconductor PCB Lab</title>
<link rel="stylesheet" href="/catalog.css">{script}</head>
<body><header class="top"><div class="wrap nav"><a class="brand" href="/"><i class="chip" aria-hidden="true"></i>Semiconductor PCB Lab</a>
<nav aria-label="Main"><a href="/#designs">Design library</a><a href="/workflow.html">Build guide</a>
<a href="/transistor-switch.html">Starter lab</a></nav></div></header>
{body}<footer><div class="wrap">Semiconductor PCB Lab · LPKF ProtoMat S64 &amp; KiCad</div></footer></body></html>"""


def steps():
    return "".join(
        f"<details><summary>{n}. {escape(title)}</summary><p>{escape(body)}</p></details>"
        for n, (title, body) in enumerate(WORKFLOW, 1)
    )


def references():
    return f'<p><a href="{LPKF}">LPKF ProtoMat S64 manufacturer overview</a> · <a href="{KICAD}">KiCad PCB Editor documentation</a></p>'


def card(board):
    data = json.loads((SITE / "board-data" / f"{board.slug}.json").read_text())
    index = f"{board.name} {board.goal} {board.parts}".lower()
    lesson_url = f"/boards/{board.slug}.html"
    return f"""<article class="card" data-board="{escape(index, quote=True)}" data-track="{board.track}">
<a href="{lesson_url}" class="card-main">
<div class="preview"><img src="/previews/{board.slug}.svg" alt="" loading="lazy" width="320" height="204">
<span class="tag {board.track}">{board.layer_label}</span></div>
<div class="card-copy"><h3>{escape(board.name)}</h3><p>{escape(board.goal)}</p>
<small>{len(data["parts"])} components &nbsp; · &nbsp; {len(board.nets)} nets</small></div></a>
<div class="card-actions"><a class="open" href="{lesson_url}">Open board <span aria-hidden="true">↗</span></a>
<a href="{board.kicad}" download aria-label="Download {escape(board.name, quote=True)} KiCad ZIP">KiCad ZIP</a>
<a href="/downloads/boards/{board.slug}.pdf" download aria-label="Download {escape(board.name, quote=True)} PDF">PDF</a></div>
</article>"""


def home():
    cards = "".join(card(board) for board in BOARDS)
    return page("PCB design studio", f"""<main class="wrap">
<section class="hero"><div class="intro-copy">
<p class="kicker">Interactive electronics lab</p>
<h1>PCB design studio</h1>
<p>Explore 40 KiCad boards. Trace connections, learn what each part does, and try your own layout.</p>
<div class="actions"><a class="button" href="/boards/2n3904-transistor-switch.html">Open starter board <span aria-hidden="true">↗</span></a>
<a class="ghost" href="/workflow.html">Build guide</a></div></div>
<a class="featured" href="/boards/2n3904-transistor-switch.html" aria-label="Explore the transistor switch">
<img src="/previews/2n3904-transistor-switch.svg" width="480" height="350" alt="Assembled transistor switch illustration">
<span>2N3904 transistor switch &nbsp;·&nbsp; 40 × 32 mm</span></a></section>
<section id="designs" class="section"><div class="library-head"><h2>Design library</h2>
<div class="filters" role="search" aria-label="Filter PCB designs">
<label class="search"><input id="board-search" aria-label="Search designs and parts" type="search" placeholder="Search boards or components"></label>
</div></div>
<div class="toolbar"><div class="switch" role="group" aria-label="Copper layers">
<button type="button" data-filter="all" aria-pressed="true">All boards</button>
<button type="button" data-filter="single" aria-pressed="false">Single-sided</button>
<button type="button" data-filter="double" aria-pressed="false">Double-sided</button>
</div><span id="result-count" role="status">40 designs</span></div>
<div id="empty" hidden><h3>No matching boards</h3><button type="button" class="button">Clear filters</button></div>
<div class="grid">{cards}</div>
<p class="fine">Illustrations show component placement and routing. Verify footprints and machining settings with your lab operator before fabrication. Physical testing is pending.</p>
</section></main>""", '<script defer src="/catalog.js"></script>')


def workflow_page():
    return page("A–Z workflow", f"""<main class="wrap section">
<p class="kicker">KiCad → CircuitPro PM → ProtoMat S64 → Bench</p>
<h1>A–Z PCB workflow</h1>
<p class="lead">Follow these steps with any lesson. Start with a single-sided board. Try the registration coupon before your first double-sided circuit.</p>
<div class="details-grid"><section class="panel"><h2>Single-sided</h2>
<p>Export bottom copper, the board outline and the drill data. Begin with through-hole parts mounted on the blank face.</p>
<a href="/boards/2n3904-transistor-switch.html">Open the starter lesson</a></section>
<section class="panel"><h2>Double-sided</h2><p>Export both copper layers, the outline and drill data. Prove flip registration on a coupon and plan how each connection crosses between layers.</p>
<a href="/boards/two-layer-registration-coupon.html">Open the registration coupon</a></section></div>
<h2>From schematic to bench</h2>{steps()}
<div class="note">Machine setup and machining require a trained lab operator using the installed CircuitPro version and the local lab procedure.</div>
{references()}</main>""")


def board_viewer(board):
    return f"""<section class="pcb-viewer" data-pcb="{board.slug}" aria-labelledby="pcb-heading">
<h2 id="pcb-heading">Board explorer</h2>
<p id="pcb-behavior">Select a part to see what it does and how it connects.</p>
<div class="pcb-controls" id="pcb-controls" hidden>
<div class="pcb-buttons" role="group" aria-label="Board view">
<button type="button" data-layer="assembly" aria-pressed="true">Layout</button>
<button type="button" data-layer="preview" aria-pressed="false">Illustration</button>
<button type="button" data-layer="front" aria-pressed="false">Front copper</button>
<button type="button" data-layer="back" aria-pressed="false">Back copper</button>
<button type="button" data-layer="edit" aria-pressed="false">Redesign</button>
</div>
<div class="pcb-buttons" role="group" aria-label="Zoom">
<button type="button" data-zoom="-0.35" aria-label="Zoom out">−</button>
<button type="button" data-zoom="fit">Fit</button>
<button type="button" data-zoom="0.35" aria-label="Zoom in">+</button>
</div>
</div>
<div class="pcb-workbench">
<div class="pcb-stage">
<img class="board-art" src="/previews/{board.slug}.svg" alt="Illustration of the original component placement" hidden>
<canvas role="img" aria-label="KiCad board layout. Use the component and net menus to inspect it without the drawing.">The parts list and connection schedule follow this viewer.</canvas>
<div class="pcb-caption"><div class="pcb-legend" aria-label="Copper colors">
<span class="pcb-front">Front copper</span><span class="pcb-back">Back copper</span><span class="pcb-highlight">Selected net</span>
</div><p id="pcb-status">Loading the KiCad layout…</p></div>
</div>
<div class="pcb-inspector">
<section id="edit-tools" hidden><h3>Redesign placement</h3>
<p>Drag a component or select it below and use the arrows. Each step moves it 0.5 mm.</p>
<div class="nudge" role="group" aria-label="Move selected component">
<button data-move="-1,0" aria-label="Move left">←</button><button data-move="0,-1" aria-label="Move up">↑</button>
<button data-move="0,1" aria-label="Move down">↓</button><button data-move="1,0" aria-label="Move right">→</button></div>
<div class="edit-actions"><button id="undo" disabled>Undo</button><button id="reset" disabled>Reset</button></div>
<p id="edit-message" role="status"></p>
<button id="export" class="button" disabled>Download PCB draft</button>
<p>Drafts keep pad connections and remove copper tracks. Save in a copy of the KiCad project, reroute, then run DRC. Changes last until you leave this page.</p></section>
<label>Component<select id="pcb-part" aria-controls="pcb-part-details" aria-label="Select component"><option>Loading…</option></select></label>
<label>Connection<select id="pcb-net" aria-describedby="pcb-trace" aria-label="Select net"><option>Loading…</option></select></label>
<p id="pcb-trace" role="status"></p>
<div id="pcb-part-details" aria-live="polite">
<h3 id="pcb-part-title">Select a component</h3><p id="pcb-part-role"></p><p id="pcb-footprint"></p>
<table id="pcb-pin-table" hidden><thead><tr><th scope="col">Pad</th><th scope="col">Net</th></tr></thead><tbody id="pcb-pins"></tbody></table>
</div></div>
</div></section>"""


def lesson(board):
    parts = "".join(f"<li>{escape(part)}</li>" for part in board.parts.split("; "))
    nets = "".join(f'<tr><th scope="row">{escape(net)}</th><td>{escape(pins)}</td></tr>' for net, pins in board.nets)
    kit = ""
    if board.number == 1:
        kit = '<a href="/transistor-switch.html">Open illustrated starter lab</a>'
    return page(board.name, f"""<main class="wrap section">
<a href="/#designs">← All PCB designs</a>
<div class="lesson-head"><div><p class="kicker">{board.layer_label}</p>
<h1>{escape(board.name)}</h1><p class="lead">{escape(board.goal)}</p></div>
<div class="actions"><a class="button" id="project-zip" href="{board.kicad}" download>KiCad ZIP ↓</a>
<a class="ghost" href="/downloads/boards/{board.slug}.pdf" download>PDF ↓</a>{kit}</div></div>
{board_viewer(board)}
<div class="details-grid"><section class="panel"><h2>Parts list</h2><ul>{parts}</ul></section>
<section class="panel"><h2>Connection schedule</h2><p>Join all pins on each row into one net.</p>
<table><thead><tr><th scope="col">Net</th><th scope="col">Pins to connect</th></tr></thead><tbody>{nets}</tbody></table></section></div>
<div class="details-grid"><section class="panel"><h2>Plan the layout</h2><p>{escape(board.layout)}</p><p>{escape(board.cam)}</p></section>
<section class="panel"><h2>Test the board</h2><p>{escape(board.test)}</p></section></div>
<h2>Build it step by step</h2><p class="fine">{escape(board.status)} Unzip the package and open its .kicad_pro file in KiCad 10.</p>{steps()}{references()}</main>""",
    '<link rel="stylesheet" href="/board-viewer.css"><script defer src="/placement.js"></script><script defer src="/board-viewer.js"></script>')


def paragraph(text, style="body"):
    return Paragraph(escape(text), STYLES[style])


def pdf(board):
    path = SITE / "downloads" / "boards" / f"{board.slug}.pdf"
    document = SimpleDocTemplate(str(path), pagesize=(612, 792), rightMargin=45,
        leftMargin=45, topMargin=39, bottomMargin=42, title=board.name,
        author="Semiconductor PCB Lab", invariant=True)
    table = Table(
        [[paragraph("Net", "cell"), paragraph("Pins to connect", "cell")]]
        + [[paragraph(net, "cell"), paragraph(pins, "cell")] for net, pins in board.nets],
        colWidths=[115, 407], repeatRows=1,
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d7efe6")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f7f5")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    sections = [
        paragraph(f"SEMICONDUCTOR PCB LAB  /  {board.layer_label.upper()}"),
        paragraph(board.name, "title"), paragraph(board.goal), paragraph(board.status),
    ]
    project_url = f"https://semiconductor-pcb-design.vercel.app{board.kicad}"
    sections.append(Paragraph(f'<link href="{project_url}" color="#125c49">Download the KiCad project ZIP</link>', STYLES["body"]))
    sections += [
        paragraph("Parts list", "section"), paragraph(board.parts),
        paragraph("Connection schedule", "section"), paragraph("Join all pins on each row into one net."), table,
        paragraph("Placement, routing and CAM", "section"), paragraph(board.layout), paragraph(board.cam),
        paragraph("Expected bench results", "section"), paragraph(board.test),
        PageBreak(), paragraph("A–Z fabrication workflow", "title"),
    ]
    for number, (title, body) in enumerate(WORKFLOW, 1):
        sections.append(Paragraph(f"<b>{number}. {escape(title)}.</b> {escape(body)}", STYLES["body"]))
    sections.append(Paragraph(f'<link href="{LPKF}" color="#125c49">LPKF ProtoMat S64 overview</link> &nbsp;·&nbsp; <link href="{KICAD}" color="#125c49">KiCad PCB Editor documentation</link>', STYLES["body"]))

    def footer(canvas, doc):
        canvas.setStrokeColor(colors.HexColor("#d7e2df"))
        canvas.line(45, 33, 567, 33)
        canvas.setFont("Helvetica", 9)
        canvas.setFillColor(colors.HexColor("#4c6368"))
        canvas.drawString(45, 20, board.name)
        canvas.drawRightString(567, 20, str(doc.page))

    document.build(sections, onFirstPage=footer, onLaterPages=footer)


def main():
    assert len(BOARDS) == len({board.slug for board in BOARDS}) == 40
    for folder in (SITE / "boards", SITE / "downloads" / "boards"):
        folder.mkdir(parents=True, exist_ok=True)
    generate(BOARDS)
    (SITE / "index.html").write_text(home())
    (SITE / "workflow.html").write_text(workflow_page())
    for board in BOARDS:
        (SITE / "boards" / f"{board.slug}.html").write_text(lesson(board))
        pdf(board)


if __name__ == "__main__":
    main()
