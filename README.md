# Semiconductor PCB Lab

A first single-sided PCB for Arun Kumar Gharami’s lab work with Professor María Mercedes Larrondo-Petrie. The board demonstrates an onsemi 2N3904 NPN low-side switch. A shunt at J2 enables a red LED powered from a regulated 5 V input at J1.

## Design files

- `hardware/transistor-switch.kicad_pro` opens in KiCad 10 with the standard symbol and footprint libraries.
- The 40 × 32 mm layout uses 0.80 mm B.Cu traces, no vias, and through-hole parts. Components mount on the blank face, with joints on the copper face.
- `hardware/cam/` carries the bottom artwork, outline, combined Excellon drill file and the CircuitPro import map. Review the drill sizes against the actual parts.
- `docs/` includes the rule-check reports, drill report and reusable lab record.
- `site/` is a static illustrated guide with the schematic, board views, six fabrication steps, equipment notes, and downloadable design kit.

## Reproduce the checks and exports

Run from the repository root using KiCad 10.

```sh
kicad-cli sch erc --exit-code-violations -o docs/erc.txt hardware/transistor-switch.kicad_sch
kicad-cli pcb drc --schematic-parity --exit-code-violations -o docs/drc.txt hardware/transistor-switch.kicad_pcb
kicad-cli pcb export gerbers --no-x2 --no-netlist --disable-aperture-macros --layers B.Cu,Edge.Cuts -o hardware/cam/ hardware/transistor-switch.kicad_pcb
kicad-cli pcb export drill --generate-report --report-path docs/drill-report.txt -o hardware/cam/ hardware/transistor-switch.kicad_pcb
kicad-cli sch export pdf -o site/downloads/transistor-switch-schematic.pdf hardware/transistor-switch.kicad_sch
```

Open the Gerber and drill files together in KiCad Gerber Viewer. For future board revisions update both the KiCad source and the website's drawings, PDF and ZIP before committing. Log the operator, setup, coupon and results with the Git commit. This revision passed KiCad ERC, PCB DRC and schematic parity. CircuitPro import, fabrication and bench testing are pending.

## Run the guide

`python3 -m http.server 8000 --directory site` serves the guide at `http://localhost:8000`. Vercel uses the repository's `vercel.json` to publish the static `site` directory. The project contains no lab photos or student records.

## PCB design library

The homepage provides 20 single-sided and 20 double-sided KiCad design exercises
and a supervised LPKF ProtoMat S64 workflow. Each lesson includes a parts list,
pin connections, layout guidance, expected bench results, and a printable PDF.
Every lesson also links to an editable KiCad 10 project with a routed PCB.
All 40 build kits include the original routed KiCad project, a START-HERE file,
layout sheets, a schematic, rule-check reports and a cam/ directory with
Gerber copper, outline and metric Excellon data for operator review. Rebuild them with KiCad 10 installed,
including the standard footprint libraries and the `pcbnew` Python module.

```sh
/usr/bin/python3 curriculum/build_kicad.py
```

Edit the lesson content in `curriculum/boards.txt` and `curriculum/workflow.txt`.
Run `python curriculum/build.py` with ReportLab, PyMuPDF and KiCad CLI 10 installed to regenerate the
static lessons and PDFs.

## Interactive PCB viewer

The lesson viewer presents the board outline, pad positions, component references,
and copper tracks exported from the distributed KiCad layouts. Each component
links to its connected nets, and the assembly, front and mirrored back views
provide different perspectives on the same layout. Every KiCad ZIP includes a
component guide with the same circuit overview and pin connections.

Edit the explanations in `curriculum/circuit-behavior.txt`. After rebuilding
the KiCad packages, regenerate viewer data and refresh the guides.

```sh
/usr/bin/python3 curriculum/build_viewers.py
python curriculum/build.py
```
