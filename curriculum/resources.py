"""Reference data for lesson pages, build packages and lab reports."""
from attribution import CREDIT, REVISION
from devices import device, DEVICES
from fabrication import read_data, holes, dimensions, layer_map
from stages import journey
import csv
import fitz
import json

TOPICS = {
 'LED circuits': [1,2,12,14,16,17,33,34,39],
 'Sensors': [7,8,14,27,29,40],
 'Analog electronics': [5,6,9,10,11,18,19,23,26,27,28,29,35,36,38,40],
 'Digital logic': [3,4,15,24,25,26,33,34,39],
 'Communication': [15,20,30,31,32],
 'Power distribution': [2,11,22,36,37],
 'Testing and calibration': [5,13,16,21,23,36,37]
}
CALCULATIONS = {
 1:"With a 2 V LED and 0.2 V transistor drop, (5 - 2 - 0.2) / 470 = 5.96 mA.",
 2:"With a 2 V forward drop, (5 - 2) / 1000 = 3 mA.",
 5:"Vout = Vin × R2 / (R1 + R2). Equal resistors give 2.5 V at 5 V input.",
 9:"Time constant = R × C = 10 ms. Cutoff = 1 / (2 × pi × R × C) = 15.9 Hz.",
 10:"100 kOhm × 100 nF = 10 ms. The ideal cutoff is 15.9 Hz.",
 16:"Assume 2 V across each LED. Compare 3 V / 330 ohms with 3 V / 1000 ohms.",
 18:"On release, R2 × C1 = 1 s. After this time the voltage falls to about 37% of its initial value.",
 19:"Unloaded gain = 3.3 / (10 + 3.3) = 0.248.",
 23:"The first ratio is 10 / 20 and the second is 10 / 30. Multiply each by the input voltage.",
 26:"Ideal frequency = 1.44 / ((R1 + 2 × R2) × C1) = 0.986 Hz. High fraction = 78 / 146.",
 28:"Closed-loop gain = 1 + R2 / R1 = 2. Check that the output stays within the available rail range.",
 35:"Use 1 / (2 × pi × R × C) on each branch. Increasing capacitance tenfold divides cutoff by ten.",
 37:"5 V / (470 + 10) ohms = 10.42 mA. The expected shunt drop is about 104 mV."
}

def guidance(part):
    ref, value, fp = part['ref'],part['value'],part['footprint']
    if 'PinHeader' in fp:
        return "Align pad 1 with the drawing. Check cable order and top solder access."
    if ref.startswith('U'):
        return "Match the notch and pin 1. Verify supply and return before inserting the IC."
    if ref.startswith('D'):
        return "Match K to the cathode. Check polarity in diode mode with power off."
    if ref.startswith('Q'):
        return "Check the package view and pin order against the datasheet. Mount on the "+part['side']+" face."
    if 'Radial' in fp:
        return "Confirm voltage rating and match the negative stripe to the negative pad."
    if ref.startswith('SW'):
        return "Identify the switched pair with a meter before soldering."
    if ref.startswith(('TP','V')):
        return "Keep the pad accessible. Check continuity to its intended net."
    if ref.startswith('RV'):
        return "Keep the adjuster accessible. Identify the wiper before installation."
    return "Check value and lead pitch before fitting. Inspect both joints with power off."

def meta(board):
    i=board.number
    data=read_data(board)
    power=next((p['value'] for p in data['parts'] if p['ref']=='J1'),"Passive")
    if i in (13,20,21): power="Unpowered continuity"
    if i in (12,15,17,18,19,20,21,22,23,24,25,26,27,33,35): level="Intermediate"
    elif i>20: level="Advanced"
    else: level="Beginner"
    return dict(slug=board.slug,title=board.name,level=level,input=power,goal=board.goal,
                topics=[name for name,ids in TOPICS.items() if i in ids],test=board.test,
                dimensions=dimensions(data),holes=sum(holes(data).values()),count=len(data['parts']),
                kit=board.kicad,layers=2 if board.two_layers else 1,number=i)

def extras(board,folder,manual):
    data=read_data(board)
    component=next(folder.rglob('COMPONENT-GUIDE.md'),next(folder.rglob('*.kicad_pcb')).parent/'COMPONENT-GUIDE.md')
    sections=[CREDIT,'# '+board.name,data['summary'],'Match the pins below with the schematic and board in KiCad 10. Confirm parts against the supplier package before fabrication.']
    for p in data['parts']:
        name=device(p['value'])
        vendor,url,_=DEVICES.get(name,('Verify stocked part','',''))
        sections.extend(['## '+p['ref']+' · '+p['value'],p['role'],p['footprint']+' · '+p['side'],guidance(p),vendor+' '+url])
        sections.append('\n'.join('- Pad '+pin['pin']+' ('+pin['name']+') → '+(pin['net'] or 'Unconnected') for pin in p['pads']))
    component.write_text('\n\n'.join(sections))
    refs=folder/'sheets'
    refs.mkdir(exist_ok=True)
    names=['Placement','Pin-map','Circuit','Top-copper','Bottom-copper','Fit-and-drill','Checklist','Assembly','Testing']
    if not board.two_layers:
        names.remove('Top-copper')
    with fitz.open(manual) as pages:
        assert len(names)==len(pages)
        for i,name in enumerate(names):
            with fitz.open() as single:
                single.insert_pdf(pages,from_page=i,to_page=i)
                single.save(refs/(name+'.pdf'),garbage=4,deflate=True)
    with (folder/'BOM.csv').open('w',newline='') as out:
        writer=csv.writer(out)
        writer.writerow(['Reference','Value','Footprint','Side','Quantity','Reference manufacturer','Reference model','Source','Installation check'])
        for p in data['parts']:
            name=device(p['value'])
            maker,url,_=DEVICES.get(name,('Verify stocked part','',''))
            writer.writerow([p['ref'],p['value'],p['footprint'],p['side'],1,maker,name,url,guidance(p)])
    (folder/'Revision.txt').write_text(CREDIT+'\n\n'+REVISION+'   Illustrated lab edition. Rechecked original routing and CAM exports.\n0.1   Initial teaching design.\n')
    (folder/'Workflow.txt').write_text(CREDIT+'\n\n'+'\n\n'.join(
       f'{i}. {title}\n{action}\nUse {tools}.\nOperator: {op}\nCheck: {goal}\nReview: {fix}'
       for i,(title,action,tools,op,goal,fix,_) in enumerate(journey(board,data),1)))
    report=next(folder.rglob('design-review.txt')).read_text()
    assert 'Found 0 Footprint errors' in report and 'Found 0 unconnected pads' in report
    (folder/'Parity.txt').write_text(CREDIT+'\nKiCad 10 PCB DRC with --schematic-parity\n'+report)
    for report_file in list(folder.rglob('*.txt'))+list(folder.rglob('*.md')):
        body=report_file.read_text()
        if CREDIT not in body:
            report_file.write_text(CREDIT+'\n\n'+body)
