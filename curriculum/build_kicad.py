"""Build the editable PCB lesson packages with KiCad 10's pcbnew Python module."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import pairwise
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import tempfile
from uuid import NAMESPACE_URL, uuid5
from zipfile import ZIP_DEFLATED, ZipFile

from devices import DEVICES, device, symbol_graphics
import pcbnew as pcb

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LIB = Path(os.environ.get("KICAD10_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
GRID = 0.635
TRACE = 0.50
CLEAR = 0.29
FRONT, BACK = pcb.F_Cu, pcb.B_Cu


@dataclass
class Part:
    ref: str
    value: str
    footprint: str
    pins: dict
    nets: dict


def boards():
    rows = [row.split("|") for row in (HERE / "boards.txt").read_text().splitlines() if row and not row.startswith("#")]
    return [(number, re.sub(r"[^a-z0-9]+", "-", row[0].lower()).strip("-"), row)
            for number, row in enumerate(rows, 1)]


def footprint(ref, value, aliases):
    kind = re.match(r"[A-Z]+", ref).group()
    keys = set(aliases)
    if kind == "R":
        return "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", {}
    if kind == "C":
        if "+" in keys:
            return "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm", {"+": "1", "-": "2"}
        return "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", {}
    if kind == "D":
        if "LED" in value:
            return "LED_THT:LED_D3.0mm", {"K": "1", "A": "2"}
        package = "D_DO-41_SOD81" if "1N5819" in value else "D_DO-35_SOD27"
        return f"Diode_THT:{package}_P7.62mm_Horizontal", {"K": "1", "A": "2"}
    if kind == "U":
        count = 14 if "74HC" in value else 8
        return f"Package_DIP:DIP-{count}_W7.62mm", {}
    if kind == "Q":
        return "Package_TO_SOT_SMD:SOT-23", {"G": "1", "S": "2", "D": "3"}
    if kind == "RV":
        return "Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical", {}
    if kind == "LDR":
        return "OptoDevice:R_LDR_4.9x4.2mm_P2.54mm_Vertical", {}
    if kind in {"TP", "V"}:
        return "TestPoint:TestPoint_THTPad_2.0x2.0mm_Drill1.0mm", {"1": "1"}
    if kind == "SW" and "momentary" in value:
        return "Button_Switch_THT:SW_PUSH_6mm_H7.3mm", {}
    if kind == "TH":
        return "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", {}
    # Headers accept an external switch or jack pigtail where no vendor footprint was specified.
    if keys == {"A", "B", "C"}:
        ordered = ("A", "C", "B")
    elif keys == {"+", "-"}:
        ordered = ("+", "-")
    elif keys == {"T", "R", "S"}:
        ordered = ("T", "R", "S")
    else:
        ordered = sorted(aliases, key=lambda key: (key in {"G", "GND"}, key))
    return (f"Connector_PinHeader_2.54mm:PinHeader_1x{len(keys):02}_P2.54mm_Vertical",
            {key: str(index) for index, key in enumerate(ordered, 1)})


def load_footprint(identifier):
    library, name = identifier.split(":")
    shape = pcb.FootprintLoad(str(LIB / (library + ".pretty")), name)
    if shape is None:
        raise RuntimeError(f"Missing footprint {identifier}")
    shape.SetFPID(pcb.LIB_ID(library, name))
    return shape


def parts_for(row):
    aliases = defaultdict(dict)
    values = {}
    for specification in row[2].split("; "):
        refs, _, value = specification.partition(" ")
        if value.startswith("and "):
            second, _, value = value.removeprefix("and ").partition(" ")
            refs = f"{refs}/{second}"
        span = re.fullmatch(r"([A-Z]+)(\d+)-\1(\d+)", refs)
        expanded = (refs.split("/") if span is None else
                    [f"{span[1]}{number}" for number in range(int(span[2]), int(span[3])+1)])
        for ref in expanded:
            values[ref] = value or ref
    for connection in row[3].split("; "):
        net, terminals = connection.split(": ", 1)
        for terminal in terminals.split(", "):
            ref, _, pin = terminal.partition(".")
            if not pin and ref[-1] in "+-":
                ref, pin = ref[:-1], ref[-1]
            pin = pin or "1"
            if pin in aliases[ref]:
                raise ValueError(f"Repeated terminal: {terminal}")
            aliases[ref][pin] = net
    parts = []
    for ref in values:
        value = values[ref]
        identifier, translated = footprint(ref, value, aliases[ref])
        pads = {pad.GetNumber() for pad in load_footprint(identifier).Pads() if pad.GetNumber()}
        pins = {pad: pad for pad in pads}
        nets = {}
        for alias, net in aliases[ref].items():
            pad = translated.get(alias, alias)
            if pad not in pins:
                raise ValueError(f"{ref}.{alias} is missing from {identifier}")
            pins[pad] = alias
            nets[pad] = net
        parts.append(Part(ref, value, identifier, pins, nets))
    if set(aliases) - set(values):
        raise ValueError(f"Missing part values: {set(aliases) - set(values)}")
    return parts


def quote(value):
    return json.dumps(value, ensure_ascii=False)


def key(slug, name):
    return str(uuid5(NAMESPACE_URL, f"semiconductor-pcb-design.vercel.app/{slug}/{name}"))


def point_mm(x, y):
    return pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y))


def schematic(slug, title, parts):
    root_id = key(slug, "root")
    library, symbols = [], []
    font = "(font (size 1.27 1.27))"
    for index, part in enumerate(parts):
        model = device(part.value)
        if model:
            for i,label in enumerate(DEVICES[model][2].split(),1):
                part.pins[str(i)] = label
        symbol_name = f"{model or 'Lesson'}_{part.ref}"
        lib_id = f"Lesson:{symbol_name}"
        pins = sorted(part.pins, key=int)
        half = (len(pins) + 1) * 1.27
        hide_names = " (hide yes)" if part.ref.rstrip("0123456789") in ("R","D","C","SW") else ""
        body = [
            f'(symbol {quote(lib_id)} (pin_names (offset 0.508){hide_names}) (in_bom yes) (on_board yes)',
            f'(property "Reference" {quote(re.match("[A-Z]+", part.ref).group())} (at 2.54 {half+2.54} 0) (effects {font}))',
            f'(property "Value" {quote(symbol_name)} (at 2.54 {half+5.08} 0) (effects {font}))',
            f'(property "Footprint" {quote(part.footprint)} (at 0 0 0) (effects {font} (hide yes)))',
            f'(symbol "{symbol_name}_0_1" {symbol_graphics(part, half)})',
            f'(symbol "{symbol_name}_1_1"',
        ]
        x, y = 50.8 + (index % 4) * 91.44, 48.26 + (index // 4) * 68.58
        symbol_id = key(slug, part.ref)
        instance = [
            f'(symbol (lib_id {quote(lib_id)}) (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "{symbol_id}")',
            f'(property "Reference" {quote(part.ref)} (at {x} {y-half-5.08} 0) (effects {font} (justify left)))',
            f'(property "Value" {quote(part.value)} (at {x} {y-half-2.54} 0) (effects {font} (justify left)))',
            f'(property "Footprint" {quote(part.footprint)} (at {x} {y} 0) (effects {font} (hide yes)))',
        ]
        for pin_index, pin in enumerate(pins):
            pin_y = half - (pin_index + 1) * 2.54
            number = quote(pin)
            body.append(f'(pin passive line (at -5.08 {pin_y} 0) (length 5.08) (name {quote(part.pins[pin])} (effects {font})) (number {number} (effects {font})))')
            instance.append(f'(pin {number} (uuid "{key(slug, part.ref+pin)}"))')
            px, py = x - 5.08, y - pin_y
            net = part.nets.get(pin)
            if net:
                lx = px - 22.86
                symbols.extend([
                    f'(wire (pts (xy {lx} {py}) (xy {px} {py})) (stroke (width 0) (type default)) (uuid "{key(slug,"wire"+part.ref+pin)}"))',
                    f'(label {quote(net)} (at {lx} {py} 0) (effects {font} (justify left bottom)) (uuid "{key(slug,"label"+part.ref+pin)}"))',
                ])
            else:
                symbols.append(f'(no_connect (at {px} {py}) (uuid "{key(slug,"nc"+part.ref+pin)}"))')
        body.append("))")
        library.extend(body)
        instance.append(f'(instances (project "{slug}" (path "/{root_id}" (reference "{part.ref}") (unit 1)))))')
        symbols.extend(instance)
    document = "\n".join([
        f'(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0") (uuid "{root_id}")',
        '(paper "A3")', f'(title_block (title {quote(title)}) (rev "0.1"))',
        "(lib_symbols", *library, ")", *symbols,
        f'(sheet_instances (path "/" (page "1"))))', "",
    ])
    symbol_library = "\n".join(library).replace('symbol "Lesson:', 'symbol "')
    return document, f'(kicad_symbol_lib (version 20251024) (generator kicad_symbol_editor)\n{symbol_library}\n)\n'


def segment(board, net, a, b, layer):
    if math.dist(a,b) < 0.000001:
        return
    track = pcb.PCB_TRACK(board)
    track.SetStart(point_mm(*a))
    track.SetEnd(point_mm(*b))
    track.SetWidth(pcb.FromMM(TRACE))
    track.SetLayer(layer)
    track.SetNet(net)
    board.Add(track)


def gridpoint(x, y):
    return round(x / GRID), round(y / GRID)


def mm(cell):
    return cell[0] * GRID, cell[1] * GRID


def stamp(field, x, y, rx, ry, net):
    """Rasterize an inflated copper envelope onto routing nodes."""
    first = gridpoint(x-rx, y-ry)
    last = gridpoint(x+rx, y+ry)
    for gx in range(first[0], last[0]+1):
        for gy in range(first[1], last[1]+1):
            if abs(gx*GRID-x) < rx and abs(gy*GRID-y) < ry:
                field[(gx, gy)].add(net)


def pathfind(start, targets, field, net, limits):
    bound_x, bound_y = limits
    target = min(targets, key=lambda pt: abs(pt[0]-start[0])+abs(pt[1]-start[1]))
    # The search can terminate at any tree node. Use the nearest target only to guide it.
    def distance(pt):
        return abs(pt[0]-target[0])+abs(pt[1]-target[1])
    queue = [(distance(start), 0, start)]
    costs, parents = {start: 0}, {}
    while queue:
        _, cost, current = heappop(queue)
        if cost != costs[current]:
            continue
        if current in targets:
            route = [current]
            while route[-1] != start:
                route.append(parents[route[-1]])
            return list(reversed(route))
        x, y = current
        for nxt in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if not (3 <= nxt[0] <= bound_x and 3 <= nxt[1] <= bound_y):
                continue
            if field.get(nxt, set()) - {net}:
                continue
            if cost+1 < costs.get(nxt, math.inf):
                costs[nxt] = cost+1
                parents[nxt] = current
                heappush(queue, (cost+1+distance(nxt), cost+1, nxt))
    return None


def compressed(route):
    if len(route) < 3:
        return route
    return [route[0], *(b for a,b,c in zip(route, route[1:], route[2:]) if (a[0] != c[0] and a[1] != c[1])), route[-1]]


def layout(slug, two, parts, seed):
    rng = random.Random(seed)
    board = pcb.BOARD()
    root_id = key(slug, "root")
    netinfo = {}
    for net in sorted({net for part in parts for net in part.nets.values()}):
        netinfo[net] = pcb.NETINFO_ITEM(board, "/" + net)
        board.Add(netinfo[net])
    fields = {layer: defaultdict(set) for layer in (FRONT, BACK)}
    locations = defaultdict(list)
    columns = 3 if len(parts) >= 6 else 2
    spacing = 0.635
    width = (columns*31+4)*spacing
    height = (math.ceil(len(parts)/columns)*31+4)*spacing
    limit = (round(width/GRID)-3, round(height/GRID)-3)
    shape = pcb.PCB_SHAPE()
    shape.SetShape(pcb.SHAPE_T_RECT)
    shape.SetStart(point_mm(0, 0))
    shape.SetEnd(point_mm(width, height))
    shape.SetWidth(pcb.FromMM(0.05))
    shape.SetLayer(pcb.Edge_Cuts)
    board.Add(shape)
    placement = list(parts)
    ic = next((p for p in parts if p.ref=="U1"),None)
    positions = {}
    if ic:
        # Pin 8 or 14 is at the upper right of the DIP. Bypass the rail there.
        positions = {"U1":(28,27), "J1":(6,8), "J2":(6,31), "J3":(6,53),
                     "C1":(40,18), "R1":(52,28), "R2":(52,39), "R3":(19,56),
                     "D1":(72,53), "RV1":(30,59), "SW1":(15,59), "C2":(14,28)}
        if slug=="555-pulse-generator":
            positions.update(C1=(16,33), C2=(47,48), C3=(40,18), R1=(51,26), R2=(51,36), J2=(6,48))
        elif slug=="schmitt-rc-button":
            positions.update(C2=(15,28), R1=(9,18), R2=(10,41), J2=(5,51), SW1=(45,59))
        elif slug=="led-logic-and-indicator":
            positions.update(R1=(11,19), R2=(10,47), R3=(51,49), J2=(5,30))
        elif slug=="inverting-logic-probe":
            positions.update(R1=(11,18),J3=(56,30))
    elif seed:
        rng.shuffle(placement)
    for index, part in enumerate(placement):
        fp = load_footprint(part.footprint)
        fp.SetReference(part.ref)
        fp.SetValue(part.value)
        fp.Reference().SetVisible(True)
        fp.Value().SetVisible(False)
        path = pcb.KIID_PATH()
        for identity in (root_id, key(slug, part.ref)):
            path.push_back(pcb.KIID(identity))
        fp.SetPath(path)
        origin = point_mm((11 + index % columns * 31)*spacing, (10 + index // columns * 31)*spacing)
        if positions:
            origin=point_mm(*(coordinate*spacing for coordinate in positions[part.ref]))
        fp.SetPosition(origin)
        board.Add(fp)
        if not two and part.ref.startswith("Q"):
            fp.Flip(origin, False)
        for pad in fp.Pads():
            pad_number = pad.GetNumber()
            net = part.nets.get(pad_number)
            if net:
                pad.SetNet(netinfo[net])
            pos, size = pad.GetPosition(), pad.GetSize()
            x, y = pcb.ToMM(pos.x), pcb.ToMM(pos.y)
            layers = tuple(layer for layer in (FRONT, BACK) if pad.IsOnLayer(layer))
            token = net or f"NC-{part.ref}-{pad_number}"
            for layer in layers:
                stamp(fields[layer], x, y, pcb.ToMM(size.x)/2+TRACE/2+CLEAR, pcb.ToMM(size.y)/2+TRACE/2+CLEAR, token)
            if net and layers:
                candidate = ((x,y), layers, part.ref)
                if candidate not in locations[net]:
                    locations[net].append(candidate)
    nets = sorted(locations, key=lambda net: (-len(locations[net]), net))
    if seed:
        rng.shuffle(nets)
    if slug == "two-channel-mosfet-leds":
        # Escape tight SOT-23 pads before routing wide through-hole loops.
        nets.sort(key=lambda net: not any(pin[2].startswith("Q") for pin in locations[net]))
    used = set()
    for index, net in enumerate(nets):
        pins = locations[net]
        if len(pins) < 2:
            continue
        if ic:
            # Prefer a short chain from the bypass to the supply pin.
            def rank(pin):
                return (pin[2] != ("C3" if slug=="555-pulse-generator" else "C1"),pin[2]!="U1")
            remaining=sorted(pins,key=rank)
            pins=[remaining.pop(0)]
            while remaining:
                nxt=min(remaining,key=lambda item:math.dist(pins[-1][0],item[0]))
                remaining.remove(nxt)
                pins.append(nxt)
        if slug == "two-layer-registration-coupon" and net == "LOOP":
            pins.sort(key=lambda pin: ("TP1", "V1", "V2", "TP2").index(pin[2]))
        for subindex, (a, b) in enumerate(pairwise(pins)):
            origin, end = gridpoint(*a[0]), gridpoint(*b[0])
            candidates = [BACK]
            if two:
                candidates = [FRONT, BACK] if index % 2 == 0 else [BACK, FRONT]
                if slug == "two-layer-registration-coupon" and net == "LOOP":
                    candidates = [FRONT] if subindex != 1 else [BACK]
            for layer in candidates:
                if layer not in a[1] or layer not in b[1]:
                    continue
                route = pathfind(origin, {end}, fields[layer], net, limit)
                if route is None:
                    continue
                used.add(layer)
                steps = compressed(route)
                segments = [a[0], *map(mm, steps), b[0]]
                for start, finish in pairwise(segments):
                    segment(board, netinfo[net], start, finish, layer)
                    if start != finish:
                        count = max(1, math.ceil(math.dist(start, finish)/(GRID/2)))
                        for step in range(count+1):
                            x,y = [u+(v-u)*step/count for u,v in zip(start,finish)]
                            stamp(fields[layer], x,y, TRACE+CLEAR, TRACE+CLEAR, net)
                break
            else:
                return None, f"{net} ({a[2]} to {b[2]})"
    if two and used != {FRONT, BACK}:
        return None, "both layers require copper"
    return board, ""


def check(command, workdir):
    return subprocess.run(["kicad-cli", *command], cwd=workdir, capture_output=True, text=True, check=False)


def project_file(slug):
    template = json.loads((ROOT / "hardware" / "transistor-switch.kicad_pro").read_text())
    template.setdefault("meta", {})["filename"] = slug + ".kicad_pro"
    template.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rules", {}).update(min_clearance=0.20, min_track_width=0.40)
    for netclass in template.get("net_settings", {}).get("classes", []):
        netclass["clearance"] = 0.20
        netclass["track_width"] = TRACE
    return json.dumps(template, indent=2) + "\n"


def package(number, slug, row, output):
    global GRID
    GRID = 0.3175 if slug in {"two-channel-mosfet-leds","schmitt-rc-button"} else 0.635
    parts = parts_for(row)
    with tempfile.TemporaryDirectory(prefix=slug+"-") as tmp:
        working = Path(tmp)
        sch = slug + ".kicad_sch"
        board_file = slug + ".kicad_pcb"
        project = slug + ".kicad_pro"
        document, symbol_library = schematic(slug, row[0], parts)
        (working / sch).write_text(document)
        (working / "lesson.kicad_sym").write_text(symbol_library)
        (working / "sym-lib-table").write_text(
            '(sym_lib_table (version 7) (lib (name "Lesson") (type "KiCad") '
            '(uri "${KIPRJMOD}/lesson.kicad_sym") (options "") (descr "Project-specific pin-block symbols")))\n'
        )
        libraries = sorted({part.footprint.split(":")[0] for part in parts})
        table = ['(fp_lib_table (version 7)']
        for library in libraries:
            table.append(f'(lib (name "{library}") (type "KiCad") '
                         f'(uri "${{KICAD10_FOOTPRINT_DIR}}/{library}.pretty") (options "") (descr ""))')
        (working / "fp-lib-table").write_text("\n".join([*table, ")", ""]))
        (working / project).write_text(project_file(slug))
        erc = check(["sch","erc","-o","erc.txt",sch], working)
        if erc.returncode != 0 or not (working/"erc.txt").is_file():
            return f"ERC could not run: {erc.stderr}"
        netlist = check(["sch","export","netlist","--format","kicadxml","-o","connectivity.xml",sch], working)
        if netlist.returncode:
            return f"Netlist export failed: {netlist.stderr}"
        last = ""
        for seed in range(12 if any(p.ref=="U1" for p in parts) else 45):
            board, issue = layout(slug, number > 20, parts, seed)
            if not board:
                last = issue
                continue
            pcb.SaveBoard(str(working / board_file), board)
            drc = check(["pcb","drc","--schematic-parity","--severity-error","--exit-code-violations","-o","drc.txt",board_file], working)
            if drc.returncode == 0:
                break
            last = (working / "drc.txt").read_text()[:2100] if (working / "drc.txt").exists() else drc.stderr
        else:
            return f"Routing/DRC: {last}"
        readme = [
            row[0], "=" * len(row[0]), "",
            f"Open {project} in KiCad 10. The package includes editable schematic and board files, a netlist and rule-check reports.",
            "The schematic uses labeled pin blocks. Confirm exact device pinout, package and drill fit against the parts stocked for the lab.",
            "The pads are numbered in KiCad. The labels inside connector pin blocks map those numbers to the lesson's named terminals.",
            "Use the KiCad files for design review. Prototype fabrication and powered bench testing are pending.",
        ]
        if number > 20:
            readme.append("On unplated stock, add approved interconnects or solder accessible leads on both faces wherever a net crosses layers. Verify each transition before assembly.")
        else:
            readme.append("Signal routing uses bottom copper. Export B.Cu, Edge.Cuts and drills for the approved lab workflow.")
        if any(part.ref.startswith("SW") and part.footprint.startswith("Connector") for part in parts):
            readme.append("Switch positions implemented as headers use a wired switch. Follow the pin names shown in the schematic.")
        if slug == "trs-breakout":
            readme.append("J1 is a header for a panel jack pigtail. Verify the jack's tip, ring and sleeve with a meter.")
        (working / "README.txt").write_text("\n".join(readme) + "\n")
        with ZipFile(output / f"{slug}-kicad.zip", "w", ZIP_DEFLATED) as archive:
            for filename in (project, sch, board_file, "lesson.kicad_sym", "sym-lib-table", "fp-lib-table", "connectivity.xml", "erc.txt", "drc.txt", "README.txt"):
                archive.write(working / filename, f"{slug}/{filename}")
        return f"OK (routing pass {seed+1})"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug", nargs="*")
    parser.add_argument("--output", type=Path, default=ROOT / "site/downloads/kicad")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    failures = 0
    for number, slug, row in boards():
        if number == 1 or (args.slug and slug not in args.slug):
            continue
        try:
            status = package(number, slug, row, args.output)
        except (ValueError, RuntimeError) as exc:
            status = str(exc)
        print(f"{slug}: {status}", flush=True)
        failures += not status.startswith("OK")
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
