"""Project KiCad pad and trace coordinates into a component illustration."""
from html import escape
from math import atan2, degrees
from pathlib import Path
import json

SITE = Path(__file__).resolve().parent.parent / "site"
PALETTES = [
    ("#15866f", "#09524c", "#0b3638", "#55cab3"),
    ("#386bb1", "#183966", "#102444", "#75b0e4"),
    ("#7160a9", "#44316e", "#2b214b", "#a590e0"),
    ("#238899", "#11485d", "#0d3247", "#79ccd6"),
]


def rectangle(x, y, width, height, radius, fill, extra=""):
    return f'<rect x="{x:.3f}" y="{y:.3f}" width="{width:.3f}" height="{height:.3f}" rx="{radius}" fill="{fill}" {extra}/>'


def disk(x, y, radius, fill):
    return f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{radius:.3f}" fill="{fill}"/>'


def line(x, y, a, b, color, width):
    return f'<path d="M{x:.3f} {y:.3f}L{a:.3f} {b:.3f}" stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>'


def gradient(name, colors, vertical=False):
    axis = 'x2="0" y2="1"' if vertical else 'x2="1" y2="0"'
    stops = ''.join(f'<stop offset="{i/(len(colors)-1):.2f}" stop-color="{color}"/>' for i, color in enumerate(colors))
    return f'<linearGradient id="{name}" {axis}>{stops}</linearGradient>'


def resistor_bands(value):
    colors = ["#202330", "#813421", "#cc3021", "#e66d28", "#ffd538",
              "#14874a", "#275ba9", "#7744a7", "#898c8a", "#fff"]
    rating = value.split()[0]
    ohms = int(round(float(rating.rstrip("k")) * (1000 if rating.endswith("k") else 1)))
    digits = str(ohms)
    bands = [int(digits[0]), int(digits[1]), len(digits)-2]
    tolerance = colors[1] if "1%" in value else "#bf913d"
    return [colors[n] for n in bands] + [tolerance]


def component(part):
    x, y, w, h = part["box"]
    cx, cy = x + w / 2, y + h / 2
    pads = part["pads"]
    ref = part["ref"]
    library = part["footprint"].split(" · ")[0]
    result = [rectangle(x, y, w, h, .35, "none", 'stroke="#ddfbef" stroke-width=".09" opacity=".72"')]
    result.append(f'<text x="{cx}" y="{y-.45}" font-family="DejaVu Sans" font-weight="bold" font-size="1.25" fill="#fff" text-anchor="middle">{ref}</text>')
    if part["side"] == "back" or library == "TestPoint":
        return "".join(result)
    result.append(rectangle(x+.32, y+.55, w-.1, h-.15, .55, "#041b2460"))
    def block(x, y, w, h, color, height=.46):
        result.append(rectangle(x, y, w, h, .25, "#0a1724"))
        result.append(rectangle(x-.17, y-height, w, h, .25, color))
    if library in ("Resistor_THT", "Diode_THT"):
        a, b = [pad['at'] for pad in pads]
        angle = degrees(atan2(b[1]-a[1], b[0]-a[0]))
        result.append(f'<g transform="translate({(a[0]+b[0])/2} {(a[1]+b[1])/2}) rotate({angle})">')
        result.append(line(-3.8, 0, 3.8, 0, "#e4e7e6", .56))
        resistor = library == "Resistor_THT"
        result.append(rectangle(-3.05, -1.19, 6.1, 2.32, .78, "url(#ceramic)" if resistor else "url(#black)"))
        bands = resistor_bands(part["value"]) if resistor else ["#ced6dc"]
        for i, color in enumerate(bands):
            result.append(rectangle([-2,-1.12,-.23,1.95][i], -1.18, .42, 2.3, .06, color))
        result.append(line(-2.6,-.62,2.5,-.62,"#ffffff75",.18))
        result.append("</g>")
    elif library == "LED_THT":
        color = "#51f599" if "green" in part["value"].lower() else "#ff5144"
        result += [disk(cx,cy,1.82,"#311b24"),disk(cx,cy-.45,1.77,color), disk(cx-.15,cy-1.32,1.54,"url(#led)" if color=="#ff5144" else color),disk(cx-.58,cy-1.85,.39,"#ffffffdd")]
    elif library.startswith("Connector"):
        block(x+.3,y+.3,w-.6,h-.6,"url(#black)")
        for pad in pads:
            px, py = pad["at"]
            result.append(rectangle(px-.45,py-.49,.9,.95,.1,"#987134"))
            result.append(line(px,py-.25,px-.65,py-2.18,"#ffce66",.62))
            result.append(rectangle(px-.98,py-2.48,.64,.65,.04,"#fff3b8"))
    elif library.startswith("Terminal"):
        block(x+.35,y+.4,w-.7,h-.8,"url(#blue)",1.25)
        for pad in pads:
            px,py=pad["at"]
            result.extend([rectangle(px-4.35,py-2.75,2.5,3.25,.25,"#0d3154"),disk(px+1,py-1,1.96,"#153357"),disk(px+1,py-1,1.65,"url(#metal)"),line(px,py-2,px+2,py,"#495562",.39)])
    elif library == "Package_DIP":
        for pad in pads:
            px,py=pad["at"]
            result.append(line(px,py,cx,py,"#c7d3d6",.87))
        block(cx-3.15,y+.37,6.3,h-.74,"url(#black)")
        result.append(disk(cx-1.85,y+1,.45,"#969fa6"))
        label=escape(part["value"].split()[0])
        result.append(f'<text transform="translate({cx+.25} {cy}) rotate(90)" font-family="DejaVu Sans" font-size=".95" text-anchor="middle" fill="#e6ecf5">{label}</text>')
    elif library.startswith("Button"):
        block(cx-3.15,cy-3,6.3,6,"url(#metal)")
        result.extend([disk(cx,cy-.3,2.1,"#141e25"),disk(cx-.2,cy-1,1.76,"url(#black)")])
    elif library == "Capacitor_THT" and "CP_" in part["footprint"]:
        result.extend([disk(cx,cy,2.52,"#101d30"),rectangle(cx-2.5,cy-2.5,5,2.5,.15,"url(#black)"),disk(cx,cy-2.5,2.5,"#121e29"),disk(cx,cy-2.5,2.15,"url(#metal)"),line(cx-1.25,cy-2.5,cx+1.25,cy-2.5,"#818c93",.17)])
    elif library in ("Capacitor_THT","OptoDevice"):
        result.append(rectangle(cx-2.3,cy-1.8,4.6,2.42,.97,"url(#orange)"))
    elif library == "Potentiometer_THT":
        block(x+.4,y+.4,w-.8,h-.8,"url(#blue)")
        result.append(disk(cx,cy-.6,1.38,"url(#metal)"))
    else:
        block(x+.48,y+.32,w-.96,h-.64,"url(#black)")
    return "".join(result)


def illustration(data, index):
    w,h=data["size"]
    top, bottom, edge, trace = PALETTES[index % len(PALETTES)]
    width, height = .91*w+.53*h, .35*w+.64*h
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-3 -5 {width+6} {height+11}">',
        "<defs>", gradient("pcb",[top,bottom],True),
        gradient("metal",["#7c909f","#f1f6ff","#9cacbc","#deecff"]),
        gradient("ceramic",["#845a38","#ffe5b5","#ecbf85","#8f6037"],True),
        gradient("blue",["#3aaff9","#1874c7","#0d5993"]),
        gradient("black",["#10171d","#435060","#222a36","#0e1620"]),
        gradient("orange",["#f9ca6f","#e18128","#904016"],True),
        gradient("led",["#ffb48c","#fc302b","#bc1028"],True), "</defs>",
        f'<g transform="matrix(.91 .35 -.53 .64 {h*.53} 0)">',
        rectangle(1.4,2.55,w,h,.64,"#00000030"),rectangle(.9,1.55,w,h,.42,edge),
        rectangle(.65,1.12,w,h,.4,"#cead6a"),rectangle(.5,.88,w,h,.4,edge),
        rectangle(0,0,w,h,.4,"url(#pcb)",'stroke="#6bceb9" stroke-width=".13"'),
    ]
    for x,y,a,b,thickness,side,_ in data["tracks"]:
        parts.append(line(x,y,a,b,trace if side=="back" else "#e5b865",thickness))
    for part in data["parts"]:
        for pad in part["pads"]:
            x,y=pad["at"]
            radius=min(pad["size"])/2
            parts.append(disk(x,y,radius,"#efc578"))
            if pad["hole"][0]:
                parts.append(disk(x,y,pad["hole"][0]/2,"#092329"))
    for part in sorted(data["parts"], key=lambda p: p["box"][1]):
        parts.append(component(part))
    return "".join(parts) + "</g></svg>"


def generate(boards):
    folder=SITE/"previews"
    folder.mkdir(exist_ok=True)
    for board in boards:
        data=json.loads((SITE/"board-data"/f"{board.slug}.json").read_text())
        (folder/f"{board.slug}.svg").write_text(illustration(data,board.number-1))
