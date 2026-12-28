"""Manufacturer design references. A device family alone does not identify a stocked part."""
DEVICES = {
    "NE555": ("Texas Instruments","https://www.ti.com/lit/ds/symlink/ne555.pdf","GND TRIG OUT RESET CTRL THRES DISCH VCC"),
    "SN74HC14": ("Texas Instruments","https://www.ti.com/lit/ds/symlink/sn74hc14.pdf","1A 1Y 2A 2Y 3A 3Y GND 4Y 4A 5Y 5A 6Y 6A VCC"),
    "SN74HC08": ("Texas Instruments","https://www.ti.com/lit/ds/symlink/sn74hc08.pdf","1A 1B 1Y 2A 2B 2Y GND 3Y 3A 3B 4Y 4A 4B VCC"),
    "LM393": ("Texas Instruments","https://www.ti.com/lit/ds/symlink/lm393.pdf","OUT1 IN1- IN1+ GND IN2+ IN2- OUT2 VCC"),
    "MCP6002": ("Microchip","https://www.microchip.com/en-us/product/MCP6002","OUTA INA- INA+ VSS INB+ INB- OUTB VDD"),
    "AO3400A": ("Alpha & Omega Semiconductor","https://www.aosmd.com/sites/default/files/res/datasheets/AO3400A.pdf","G S D"),
    "2N3904": ("onsemi","https://www.onsemi.com/download/data-sheet/pdf/2n3904-d.pdf","E B C"),
    "1N5819": ("onsemi","https://www.onsemi.com/pdf/datasheet/1n5817-d.pdf","K A"),
    "BAT85": ("Nexperia","https://assets.nexperia.com/documents/data-sheet/BAT85.pdf","K A")
}

def device(value):
    return next((name for name in DEVICES if name in value),"")

def symbol_graphics(part, half):
    kind = part.ref.rstrip("0123456789")
    stroke = '(stroke (width 0.28) (type default)) (fill (type none))'
    def line(*points):
        coords = " ".join(f"(xy {x} {y})" for x,y in points)
        return f"(polyline (pts {coords}) {stroke})"
    if kind=="R":
        return line((0,-1.27),(1.6,-1.27),(2.4,0),(3.6,-2.54),(4.8,0),
                    (6,-2.54),(7.2,0),(8,-1.27),(9,-1.27),(9,1.27),(0,1.27))
    if kind=="C":
        graphic=line((0,1.27),(5,1.27),(5,.6))+line((0,-1.27),(5,-1.27),(5,-.6))
        if part.pins.get('1')=='+':
            graphic+=line((8,2.2),(10,2.2))+line((9,1.2),(9,3.2))
        return graphic+line((2,.6),(8,.6))+line((2,-.6),(8,-.6))
    if kind=="D":
        graphic=line((0,1.27),(5,1.27),(5,.9))+line((0,-1.27),(5,-1.27),(5,-.9))
        graphic+=line((3,.9),(7,.9))+line((3,-.9),(7,-.9),(5,.9),(3,-.9))
        if "LED" in part.value:
            for x in (7,9):
                graphic+=line((x,0),(x+1.4,1.4),(x+.7,1.4))+line((x+1.4,1.4),(x+1.4,.7))
        return graphic
    if kind=="SW" and len(part.pins)==2:
        return line((0,1.27),(5,1.27))+line((0,-1.27),(5,-1.27),(6.8,1.27))
    return f'(rectangle (start 0 {half}) (end 20.32 {-half}) (stroke (width 0.254) (type default)) (fill (type background)))'
