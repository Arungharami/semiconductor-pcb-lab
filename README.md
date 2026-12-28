# FAU Semiconductor Virtual PCB Laboratory

Professor María Mercedes Larrondo-Petrie, Ph.D. · Faculty Advisor and Project Lead  
Arun Kumar Gharami · Ph.D. Researcher and Platform Developer  
Florida Atlantic University · College of Engineering and Computer Science · Department of Electrical Engineering and Computer Science

[Open the laboratory](https://semiconductor-pcb-design.vercel.app/) · [First circuit](https://semiconductor-pcb-design.vercel.app/boards/2n3904-transistor-switch.html) · [Downloads](https://semiconductor-pcb-design.vercel.app/downloads.html) · [Engineering ledger](docs/engineering-review.md)

This research and teaching project connects an editable KiCad design with the steps a student takes to prepare a supervised prototype. It includes 20 single-sided boards and 20 double-sided boards. Each lesson has its own 8- or 9-page manual and project archive.

## First session

1. Open the 2N3904 switch. Select Q1 and trace BASE, COL and GND in the studio. VCC is the 5 V rail.
2. Close the virtual J2 shunt. Predict the LED current, check the assumed drops, and record the prediction separately from actual measurements.
3. Review the schematic, board and corresponding CAM files. Print the fit sheet at 100% and check the 20 mm bar and real parts.
4. Follow the 16 stages with a trained operator. Have the operator approve the exact material, tool selection, orientation and trial coupon using the installed S64 procedure. A drill hole alone creates no connection between faces.
5. Export the lab record and keep a backup of local progress. Checklist entries are self-reports. Clearing site data removes saved work.

## What has been checked

See [the audit](docs/audit.md) and [the per-design ledger](docs/engineering-review.md). KiCad checks, CAM geometry checks and physical testing have separate meanings. The distributed kits are ready for educational review. CircuitPro import, stocked-part fit, physical fabrication and bench tests remain pending.

The virtual bench uses analytical examples for the transistor switch, indicator, divider, RC filters, NE555 and AND gate. Other designs offer guided predictions and bare-board continuity exercises. No external instrument is connected. WebGL parts illustrate assembly using actual pad positions and approximate bodies. The original 2D drawings remain available without WebGL.

## Source and build

Vercel serves the static site directory. No npm runtime, database or account is required. To inspect the application locally, serve the directory over HTTP.

```sh
python -m http.server 8080 --directory site
```

The source of each distributed design is the editable project inside its ZIP. The original starter hardware is also retained in the hardware directory. The course descriptions and teaching notes live in curriculum/boards.txt and curriculum/circuit-behavior.txt. Make board edits on a branch. Keep one matching schematic, project and layout in each kit. Preserve the KiCad netlist and symbol library.

For a complete build use KiCad 10 with its standard libraries, the system Python with pcbnew, and a Python environment with ReportLab and PyMuPDF. Run from the repository root.

```sh
/usr/bin/python3 curriculum/build_viewers.py
python curriculum/build.py
python tests/review.py
python tests/verify.py
mkdir -p /tmp/pcb-revisions
node tests/drafts.cjs /tmp/pcb-revisions
/usr/bin/python3 tests/check_drafts.py /tmp/pcb-revisions
```

Use Node 24 for the draft tests. The Chromium workflow exercises the site at six viewport sizes and stores screenshots. For a text-only interface rebuild use `PYTHONPATH=curriculum python -c 'from build import build_site; build_site()'`.

The generator in curriculum/build_kicad.py creates initial routed designs. Run it with a separate output directory for new experiments. The optional refresh.py migration replaces generated lesson schematics and normalizes collinear segments. Preserve hand-edited projects separately before using either generator. Rebuild all derived files after any CAD change.

## Student drafts

The placement editor snaps movements to 0.5 mm, rotates footprints about KiCad anchors, checks approximate bounding boxes and retains pad nets. It exports a board without routes. The RC and timer experiments can also export a matching project and schematic with revised values. The original ZIP always contains the original routed layout.

Open a copy in KiCad. Confirm package, pin mapping and mechanical clearance. Reroute, run ERC and DRC with schematic parity, then regenerate Gerbers and Excellon in the same coordinate system and review the new job with the operator. Never combine original manufacturing outputs with a draft.
