"""Read the exact KiCad boards shipped in the lesson ZIPs and export viewer geometry."""
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import subprocess
from xml.etree import ElementTree
from zipfile import ZipFile

import pcbnew as pcb

from build_kicad import ROOT, boards

SITE = ROOT / "site"
COPPER_LAYERS = (pcb.F_Cu, pcb.B_Cu)
LAYER_LABEL = {pcb.F_Cu: "front", pcb.B_Cu: "back"}
DESCRIPTIONS = {
    "C": "Stores charge. Its placement and connected nets determine whether it times a change or bypasses a supply.",
    "D": "A diode conducts preferentially in one direction. The cathode and anode must match the footprint.",
    "D_LED": "Emits light when forward current flows from anode to cathode.",
    "J": "Connects this board to an external supply, switch, signal or instrument. Use the pad list to confirm the wiring.",
    "LDR": "Its resistance decreases as more light reaches the sensor.",
    "Q": "A transistor uses its control terminal to switch the load current path.",
    "R": "Sets a current or voltage relationship between its two connected points.",
    "RV": "A movable wiper taps the voltage along the resistive element.",
    "SW": "Changes the connection between its terminals when operated.",
    "TH": "An NTC thermistor decreases in resistance as temperature rises.",
    "TP": "Provides a place to connect a meter or probe to this circuit node.",
    "U": "The integrated circuit performs the signal operation described above. Follow its numbered pins through the linked nets.",
    "V": "A wire stitch connects the front and back copper at this hole when the board is milled without plating.",
}


def mm(value):
    return round(pcb.ToMM(value), 4)


def point(position):
    return [mm(position.x), mm(position.y)]


def relative(position, origin):
    return [round(coordinate - base, 4) for coordinate, base in zip(point(position), origin)]


def short_net(item):
    return item.GetNetname().lstrip("/") if item.GetNetCode() > 0 and not item.GetNetname().startswith("unconnected-") else ""


def behavior_data():
    result = {}
    for line in (ROOT / "curriculum" / "circuit-behavior.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        slug, summary, *notes = line.split("|")
        parts = dict(note.split("=", 1) for note in notes[0].split("; ")) if notes else {}
        result[slug] = (summary, parts)
    return result


def symbol_pin_names(contents):
    document = ElementTree.fromstring(contents)
    return {
        (node.attrib["ref"], node.attrib["pin"]):
            re.sub(r"_" + re.escape(node.attrib["pin"]) + r"$", "", node.get("pinfunction", ""))
        for node in document.findall("./nets/net/node")
    }


def pad_data(pad, origin, pin_names, ref):
    number = pad.GetNumber()
    name = pin_names.get((ref, number), pad.GetPinFunction())
    return {
        "pin": number,
        "name": name,
        "net": short_net(pad),
        "at": relative(pad.GetPosition(), origin),
        "size": point(pad.GetSize()),
        "hole": point(pad.GetDrillSize()),
        "angle": round(pad.GetOrientationDegrees(), 2),
        "shape": "ellipse" if pad.GetShape() in (pcb.PAD_SHAPE_CIRCLE, pcb.PAD_SHAPE_OVAL) else "rect",
        "layers": [LAYER_LABEL[layer] for layer in COPPER_LAYERS if pad.IsOnLayer(layer)],
    }


def layout_data(board, summary, notes, pin_names):
    boundary = board.GetBoardEdgesBoundingBox()
    edge = [shape for shape in board.GetDrawings() if shape.GetLayer() == pcb.Edge_Cuts]
    if len(edge) == 1 and edge[0].GetShapeStr() == "Rect":
        a, b = point(edge[0].GetStart()), point(edge[0].GetEnd())
        origin = [min(x, y) for x, y in zip(a, b)]
        dimensions = [round(abs(x - y), 4) for x, y in zip(a, b)]
    else:
        origin, dimensions = point(boundary.GetOrigin()), point(boundary.GetSize())
    parts = []
    for fp in sorted(board.GetFootprints(), key=lambda fp: fp.GetReference()):
        ref, value = fp.GetReference(), fp.GetValue()
        category = re.match(r"[A-Z]+", ref).group()
        if category == "D" and "LED" in value.upper():
            category = "D_LED"
        bounds = fp.GetBoundingBox(False, False)
        parts.append({
            "ref": ref, "value": value, "role": notes.get(ref, DESCRIPTIONS[category]),
            "footprint": f"{fp.GetFPID().GetLibNickname()} · {fp.GetFPID().GetLibItemName()}",
            "side": LAYER_LABEL[fp.GetLayer()],
            "anchor": relative(fp.GetPosition(), origin),
            "box": [*relative(bounds.GetOrigin(), origin), *point(bounds.GetSize())],
            "pads": [pad_data(pad, origin, pin_names, ref) for pad in sorted(fp.Pads(), key=lambda pad: pad.GetNumber()) if pad.GetNumber()],
        })
    tracks = [
        [*relative(trace.GetStart(), origin), *relative(trace.GetEnd(), origin),
         mm(trace.GetWidth()), LAYER_LABEL[trace.GetLayer()], short_net(trace)]
        for trace in board.GetTracks()
    ]
    return {"size": dimensions, "summary": summary, "parts": parts, "tracks": tracks}


def main():
    notes = behavior_data()
    output = SITE / "board-data"
    output.mkdir(exist_ok=True)
    assert len(notes) == len(boards()) == 40
    for number, slug, row in boards():
        with TemporaryDirectory() as temp:
            source = ROOT / "hardware" / "transistor-switch.kicad_pcb"
            package = SITE / "downloads" / "transistor-switch-kit.zip"
            if number == 1:
                netlist = Path(temp) / "connectivity.xml"
                subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                                "-o", str(netlist), str(source.with_suffix(".kicad_sch"))], check=True)
                pins = symbol_pin_names(netlist.read_bytes())
            else:
                package = SITE / "downloads" / "kicad" / f"{slug}-kicad.zip"
                source = Path(temp) / f"{slug}.kicad_pcb"
                with ZipFile(package) as archive:
                    source.write_bytes(archive.read(f"{slug}/{source.name}"))
                    pins = symbol_pin_names(archive.read(f"{slug}/connectivity.xml"))
            board = pcb.LoadBoard(str(source))
            data = layout_data(board, *notes[slug], pins)
            assert data["parts"] and data["tracks"] and all(part["pads"] for part in data["parts"])
            (output / f"{slug}.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")
            # Build guides are generated during packaging in resources.py.


if __name__ == "__main__":
    main()
