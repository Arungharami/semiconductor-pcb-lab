import portal
from resources import meta
"""Generate the static PCB catalog and matching PDF lessons. Requires ReportLab."""
import re
import json
from preview import generate
from dataclasses import dataclass
from html import escape
from pathlib import Path

from tempfile import TemporaryDirectory
from fabrication import (dimensions, drill_summary, export_all, holes, instructions,
                         layer_map, pcb_handoff, read_data, write_package)
from print_guide import guide

SOURCE = Path(__file__).resolve().parent
SITE = SOURCE.parent / "site"
LPKF = "https://www.lpkf.com/en/industries-technologies/research-in-house-pcb-prototyping/products/lpkf-protomat-s64"
KICAD = "https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html"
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
        return "B.Cu + Edge.Cuts + Excellon. Fit through-hole parts from the blank face and any surface-mount parts on the copper face."

    @property
    def nets(self):
        return [tuple(row.split(": ", 1)) for row in self.connections.split("; ")]

    @property
    def status(self):
        if self.number == 1:
            return "KiCad and CAM kit available. KiCad checks passed. Supervised fabrication and bench validation are pending."
        return "KiCad layout and CAM files checked digitally. Supervised machining and physical testing are pending."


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
<meta name="description" content="Learn to design, mill, assemble and test printed circuit boards with the FAU Semiconductor Virtual PCB Laboratory.">
<link rel="icon" href="/favicon.svg"><meta name="robots" content="noindex">
<title>{escape(title)} · {portal.PROJECT}</title>
<link rel="stylesheet" href="/catalog.css"><script defer src="/academy.js"></script>{script}<link rel="stylesheet" href="/academy.css"></head>
<body>{portal.navigation()}<div id="main"></div>
{body}<footer><div class="wrap">{portal.CREDITS}</div></footer></body></html>"""


def steps():
    return "".join(
        f"<details><summary>{n}. {escape(title)}</summary><p>{escape(body)}</p></details>"
        for n, (title, body) in enumerate(WORKFLOW, 1)
    )


def references():
    return f'<p><a href="{LPKF}">LPKF ProtoMat S64 manufacturer overview</a> · <a href="{KICAD}">KiCad PCB Editor documentation</a></p>'


def card(board):
    data = json.loads((SITE / "board-data" / f"{board.slug}.json").read_text())
    m = meta(board)
    index = (' '.join([board.name,board.goal,board.parts,data['summary'],*m['topics']]+[p['ref']+' '+p['value'] for p in data['parts']])).lower()
    lesson_url = f"/boards/{board.slug}.html"
    return f"""<article class="card" data-board="{escape(index, quote=True)}" data-track="{board.track}" data-level="{m['level']}" data-topics="{",".join(m['topics'])}">
<a href="{lesson_url}" class="card-main">
<div class="preview"><img src="/previews/{board.slug}.svg" alt="" loading="lazy" width="320" height="204">
<span class="tag {board.track}">{board.layer_label}</span></div>
<div class="card-copy"><h3>{escape(board.name)}</h3><p>{escape(board.goal)}</p>
<small>{m['level']} · {m['dimensions']}<br>{m['count']} parts · {m['holes']} holes · {escape(m['input'])}<br>PCB checks passed · CAM geometry verified</small></div></a>
<div class="card-actions"><a class="open" href="{lesson_url}">Open board <span aria-hidden="true">↗</span></a>
<a href="{board.kicad}" download aria-label="Download {escape(board.name, quote=True)} KiCad and CAM build kit">Build kit ↓</a>
<a href="/downloads/boards/{board.slug}.pdf" download aria-label="Download {escape(board.name, quote=True)} PDF">PDF</a></div>
</article>"""


def home():
    cards = "".join(card(board) for board in BOARDS)
    return page("PCB design studio", f"""<main class="wrap">
{portal.headline(BOARDS[0])}
<section id="designs" class="section"><div class="library-head"><h2>Design library</h2>
<div class="filters" role="search" aria-label="Filter PCB designs">
<label class="search"><input id="board-search" aria-label="Search designs and parts" type="search" placeholder="Search boards or components"></label>
</div></div>
<p class="kit-hint">Each build kit includes the editable KiCad project, a printable layout guide and the copper, outline and drill files for CircuitPro PM.</p>
{portal.filters()}<div class="toolbar"><div class="switch" role="group" aria-label="Copper layers">
<button type="button" data-filter="all" aria-pressed="true">All boards</button>
<button type="button" data-filter="single" aria-pressed="false">Single-sided</button>
<button type="button" data-filter="double" aria-pressed="false">Double-sided</button>
</div><span id="result-count" role="status">40 designs</span></div>
<div id="empty" hidden><h3>No matching boards</h3><button type="button" class="button">Clear filters</button></div>
<div class="grid">{cards}</div>
<p class="fine">Illustrations show component placement and routing. Verify footprints and machining settings with your lab operator before fabrication. Physical testing is pending.</p>
</section></main>""", '<script defer src="/catalog.js"></script><script defer src="/scene.js"></script>')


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
<h2>Use a finished layout</h2>
<ol class="quick-start">
<li><strong>Choose your board.</strong> Download its build kit and extract the ZIP. Open START-HERE.txt for the correct KiCad project and file map.</li>
<li><strong>Check the physical parts.</strong> Open Build-guide.pdf. Print the fit sheet at 100%, measure its 20 mm bar, and compare pin spacing with your parts.</li>
<li><strong>Prepare the S64 job.</strong> Take the full kit to the operator. Import the files in cam/ into the installed CircuitPro PM template. Compare the overlay with the drawings before the scrap trial.</li>
<li><strong>Finish the board.</strong> Follow the checklist for your board through machining, inspection, assembly and testing. Keep a record of measurements.</li>
</ol>
<a class="button" href="/#designs">Choose a build kit</a>
<h2 class="from-scratch">Design or modify a board</h2>
<p>If you move any part, reroute the PCB in KiCad, rerun electrical and design checks and regenerate the manufacturing files. The kit’s cam/ folder matches only the original layout.</p>{steps()}
<div class="note">Machine setup and machining require a trained lab operator using the installed CircuitPro version and the local lab procedure.</div>
{references()}</main>""")


def board_viewer(board):
    front_button = '<button type="button" data-layer="front" aria-pressed="false">Front copper</button>' if board.two_layers else ''
    return f"""<section id="studio" class="pcb-viewer" data-pcb="{board.slug}" aria-labelledby="pcb-heading">
<h2 id="pcb-heading">Design studio</h2>
<p id="pcb-behavior">Select a part to see what it does and how it connects.</p>
<div class="pcb-controls" id="pcb-controls" hidden>
<div class="pcb-buttons" role="group" aria-label="Board view">
<button type="button" data-layer="assembly" aria-pressed="true">Layout</button>
<button type="button" data-layer="preview" aria-pressed="false">Placement</button>
<button data-layer="schematic">Schematic</button><button data-layer="model">3D board</button><button data-layer="overlay">CAM overlay</button>
{front_button}
<button type="button" data-layer="back" aria-pressed="false">Back copper</button>
<button type="button" data-layer="drills" aria-pressed="false">Drill map</button>
<button type="button" data-layer="edit" aria-pressed="false">Redesign</button>
</div>
<div class="pcb-buttons" role="group" aria-label="Zoom">
<button type="button" data-zoom="-0.35" aria-label="Zoom out">−</button>
<button type="button" data-zoom="fit">Fit</button>
<button type="button" data-zoom="0.35" aria-label="Zoom in">+</button>
</div>
</div>
<div class="pcb-workbench">
<aside class="parts"><label>Find a part or net<input type="search" id="findPart"></label><div id="tree"></div><a href="#files">Design files ↓</a></aside>
<div class="pcb-stage">
<div id="three" hidden>{portal.scene(board)}</div>
<div id="wiring" hidden></div>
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
<div class="edit-actions"><button id="undo" disabled>Undo</button><button id="redo" disabled>Redo</button><button id="reset" disabled>Reset</button></div>
<label><input type="checkbox" id="air" checked> Ratsnest</label><label><input type="checkbox" id="ghost"> Compare with original</label>
<button id="turn">Rotate 90°</button><button id="saveRev">Save revision</button><select id="revs" aria-label="Saved revisions"><option>Saved revisions</option></select>
<p id="edit-message" role="status"></p>
<button id="export" class="button" disabled>Download PCB draft</button>
<p>Drafts keep pad connections and remove copper tracks. Save in a copy of the KiCad project, reroute, then run DRC. Export new Gerbers and drills for this draft. The build kit matches the original layout. Save a revision below to keep your work on this device.</p></section>
<label>Component<select id="pcb-part" aria-controls="pcb-part-details" aria-label="Select component"><option>Loading…</option></select></label>
<label>Connection<select id="pcb-net" aria-describedby="pcb-trace" aria-label="Select net"><option>Loading…</option></select></label>
<p id="pcb-trace" role="status"></p>
<div id="pcb-part-details" aria-live="polite">
<h3 id="pcb-part-title">Select a component</h3><p id="pcb-part-role"></p><p id="pcb-footprint"></p><div id="deviceGuide">{''.join(f'<section hidden data-guide="{p["ref"]}">{portal.chip_info(p)}</section>' for p in read_data(board)['parts'])}</div>
<table id="pcb-pin-table" hidden><thead><tr><th scope="col">Pad</th><th scope="col">Net</th></tr></thead><tbody id="pcb-pins"></tbody></table>
</div></div>
</div></section>"""


def fabrication_panel(board):
    data = read_data(board)
    views={'F_Cu.gtl':'front','B_Cu.gbl':'back','Holes.drl':'drills','Edge_Cuts.gm1':'overlay'}
    layer_rows = ''.join(f'<tr><td><button data-open="{views[name]}">{name}</button></td><td>{role}</td></tr>' for name, role in layer_map(board))
    tasks = portal.tasks(board,data)
    face = ''
    if board.two_layers:
        contacts=pcb_handoff(data)
        face=f'<p><strong>Top-side contacts to inspect</strong><br>{escape(contacts)}. Check access on both faces before fitting headers or sockets. A drilled hole alone cannot join the copper layers.</p>'
    if board.slug == 'push-button-mosfet-switch':
        face='<p><strong>Back-mounted part</strong><br>Fit Q1 on the copper face. Have the operator check the fine SOT-23 pad spacing on scrap first.</p>'
    return f"""<section id="fabricate" class="fabricate" aria-labelledby="fab-title">
<div class="lesson-head"><div><p class="kicker">LPKF ProtoMat S64</p><h2 id="fab-title">Make this board</h2></div>
<div class="actions"><a class="button" href="{board.kicad}" download>Download build kit ↓</a>
<a class="ghost" href="/downloads/boards/{board.slug}.pdf" target="_blank" rel="noopener">View layout PDF ↗</a></div></div>
<p>Extract the ZIP and read <strong>START-HERE.txt</strong>. Print the fit sheet in <strong>Build-guide.pdf</strong> at actual size. Use the <strong>cam/</strong> folder for the original routed board.</p>
<div class="fab-grid"><div><section class="panel">
<h3>CircuitPro PM file map</h3><p>Select a file to preview its layer. The overlay shows where copper should remain and holes should align. Isolation gaps depend on the operator’s toolpath.</p><button data-open="overlay">Show overlay</button><p class="fab-size">{dimensions(data)} · {sum(holes(data).values())} holes</p>
<table><thead><tr><th>File in cam/</th><th>CircuitPro layer</th></tr></thead><tbody>{layer_rows}</tbody></table>
<p><strong>Drill sizes and counts</strong><br>{drill_summary(data)}</p>
<p>Use metric units and one shared origin. Compare the overlay with the layout PDF. Apply the machine’s orientation step only once.</p>
{face}
<p class="fine">Operator review and a scrap trial come before machining. If you change the layout, export new CAM files from KiCad.</p>
</section></div>
<section class="panel" data-checklist="{board.slug}"><div class="check-title"><h3>16-stage checklist</h3><output aria-live="polite">0 / 16</output></div>
<progress max="16" value="0" aria-label="16-stage checklist completion"></progress>
<ol>{tasks}</ol><p class="save-state"></p><button type="button" class="clear-checks">Clear checklist</button></section></div></section>"""


def lesson(board):
    parts = "".join(f"<li>{escape(part)}</li>" for part in board.parts.split("; "))
    nets = "".join(f'<tr data-netrow="{escape(net)}"><th scope="row">{escape(net)}</th><td>{escape(pins)}</td></tr>' for net, pins in board.nets)
    kit = ""
    if board.number == 1:
        kit = '<a href="/transistor-switch.html">Open illustrated starter lab</a>'
    return page(board.name, f"""<main class="wrap section">
<a href="/#designs">← All PCB designs</a>
<div class="lesson-head"><div><p class="kicker">{board.layer_label}</p>
<h1>{escape(board.name)}</h1><p class="lead">{escape(board.goal)}</p></div>
<div class="actions"><a class="button" id="project-zip" href="{board.kicad}" download>KiCad + CAM ZIP ↓</a>
<a class="ghost" href="/downloads/boards/{board.slug}.pdf" download>Lab manual ↓</a><a class="ghost" href="#fabricate">Make this board ↓</a>{kit}</div></div>
<div class="actions jump"><select id="changeBoard" aria-label="Switch project">{portal.options(BOARDS)}</select><a href="#studio">Studio</a><a href="#bench">Bench</a><a href="#fabricate">Manufacturing</a><a href="#files">Files</a><a href="#report">Lab record</a></div>
{board_viewer(board)}
{portal.bench(board)}
{fabrication_panel(board)}
{portal.resources(board)}
{portal.report(board)}
<div class="details-grid"><section class="panel"><h2>Parts list</h2><ul>{parts}</ul></section>
<section class="panel"><h2>Connection schedule</h2><p>Join all pins on each row into one net.</p>
<table><thead><tr><th scope="col">Net</th><th scope="col">Pins to connect</th></tr></thead><tbody>{nets}</tbody></table></section></div>
<div class="details-grid"><section class="panel"><h2>Plan the layout</h2><p>{escape(board.layout)}</p><p>{escape(board.cam)}</p></section>
<section class="panel"><h2>Test the board</h2><p>{escape(board.test)}</p></section></div>
<h2>Design your own version</h2><p class="fine">{escape(board.status)} Unzip the package and open its .kicad_pro file in KiCad 10.</p>{steps()}{references()}</main>""",
    '<link rel="stylesheet" href="/board-viewer.css"><script defer src="/checklist.js"></script><script defer src="/placement.js"></script><script defer src="/scene.js"></script><script defer src="/studio.js"></script><script defer src="/board-viewer.js"></script><script defer src="/bench.js"></script>')


def build_site():
    from circuits import generate_circuits
    generate_circuits(BOARDS)
    generate(BOARDS)
    (SITE/'labs.json').write_text(json.dumps([meta(b) for b in BOARDS],ensure_ascii=False))
    for key,(title,content) in portal.extra_pages(BOARDS).items():
        (SITE/(key+'.html')).write_text(page(title, f'<main class="wrap section"><p class="kicker">Virtual PCB laboratory</p><h1>{title}</h1>{content}</main>', '<script defer src="/placement.js"></script>'))
    (SITE / "index.html").write_text(home())
    (SITE / "workflow.html").write_text(workflow_page())
    for board in BOARDS:
        (SITE / "boards" / f"{board.slug}.html").write_text(lesson(board))


def main():
    assert len(BOARDS) == len({board.slug for board in BOARDS}) == 40
    with TemporaryDirectory() as tmp:
        export_all(BOARDS,Path(tmp))
        for board in BOARDS:
            folder=Path(tmp)/board.slug
            write_package(board,folder,guide(board,folder))
    build_site()


if __name__ == "__main__":
    main()
