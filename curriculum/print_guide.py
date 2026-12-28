"""Printable layout, copper, fit and process sheets for the board library."""
import fitz
from attribution import PROJECT,FACULTY,RESEARCH,INSTITUTION,REVISION
from resources import guidance,CALCULATIONS
from devices import device, DEVICES
from reportlab.graphics import renderPDF
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from fabrication import SITE, dimensions, holes, layer_map, fmt, pcb_handoff, instructions, read_data

INK='#122339'
MUTED='#41566c'
GREEN='#00624f'
PAPER='#eff5f7'
COPPER='#994413'
WHITE='#ffffff'
FONT='Helvetica'
BOLD='Helvetica-Bold'


def text(c,x,y,content,size=10,color=INK,font=FONT,center=False):
    c.setFillColor(HexColor(color))
    c.setFont(font,size)
    (c.drawCentredString if center else c.drawString)(x,y,content)


def block(c,x,y,content,width=522,size=11,leading=15,color=INK):
    for line in simpleSplit(content,FONT,size,width):
        text(c,x,y,line,size,color)
        y-=leading
    return y


def panel(c,x,y,w,h,fill=PAPER):
    c.setFillColor(HexColor(fill))
    c.roundRect(x,y,w,h,7,stroke=0,fill=1)


def draw_board(c,data,area,view,actual=False):
    left,base,width,height=area
    w,h=data['size']
    scale=mm if actual else min((width-34)/w,(height-36)/h)
    mirror=view=='back'
    def position(x,y):
        return (left+width/2+(x-w/2)*scale*(-1 if mirror else 1),base+height/2+(h/2-y)*scale)
    bx,by=position(w if mirror else 0,h)
    c.setFillColor(HexColor(WHITE))
    c.setStrokeColor(HexColor(INK))
    c.setLineWidth(0.65)
    c.rect(bx,by,w*scale,h*scale,stroke=1,fill=1)
    c.setLineCap(1)
    if view in ('back','front'):
        for x,y,a,b,thickness,side,net in data['tracks']:
            if side!=view:
                continue
            c.setStrokeColor(HexColor(COPPER if mirror else GREEN))
            c.setLineWidth(thickness*scale)
            c.line(*position(x,y),*position(a,b))
    for part in data['parts']:
        x,y,pw,ph=part['box']
        if view in ('assembly','fit'):
            c.setLineWidth(.55)
            c.setStrokeColor(HexColor(GREEN if part['side']=='front' else COPPER))
            c.setDash([2,2] if part['side']=='back' else [])
            c.rect(*position(x,y+ph),pw*scale,ph*scale,stroke=1,fill=0)
            c.setDash([])
        if view == 'assembly':
            cx,cy=position(x+pw/2,y)
            text(c,cx,cy+3,part['ref'],min(10,scale*1.45),INK,BOLD,True)
        for pad in part['pads']:
            if view in ('back','front') and view not in pad['layers']:
                continue
            c.saveState()
            c.translate(*position(*pad['at']))
            c.rotate(pad['angle']*(-1 if mirror else 1))
            pwid,phei=[i*scale/2 for i in pad['size']]
            color=INK if view in ('assembly','fit') else (COPPER if mirror else GREEN)
            c.setFillColor(HexColor(color))
            if pad['shape']=='rect':
                c.rect(-pwid,-phei,pwid*2,phei*2,stroke=0,fill=1)
            else:
                c.ellipse(-pwid,-phei,pwid,phei,stroke=0,fill=1)
            if view=='assembly':
                c.rotate(-pad['angle'])
                size=min(8.2,pwid*1.38,phei*1.55)
                text(c,0,-size*.34,pad['pin'],size,WHITE,BOLD,True)
            elif pad['hole'][0]:
                c.setFillColor(HexColor(WHITE))
                c.circle(0,0,pad['hole'][0]*scale/2,fill=1,stroke=0)
            c.restoreState()


def insert_schematic(path, schematic, board, data):
    """Reuse the original KiCad vector drawing at a legible scale on the pin-map page."""
    with fitz.open(schematic) as drawing, fitz.open(path) as pdf:
        page=pdf[2]
        if board.number==1:
            bounds=fitz.Rect()
            for kind, box in drawing[0].get_bboxlog():
                bounds |= fitz.Rect(box)
            page.show_pdf_page(fitz.Rect(50,160,562,650),drawing,0,clip=bounds+(-5,-5,5,5))
        else:
            # The pin-block schematic generator places four independent blocks per row.
            # Reflow them into two columns while keeping each symbol with all its labels.
            objects=[fitz.Rect(box) for kind,box in drawing[0].get_bboxlog()]
            for i in range(len(data['parts'])):
                x=144+(i%4)*259.2
                y=136.8+(i//4)*194.4
                region=fitz.Rect(x-89,y-85,x+163,y+77)
                bounds=fitz.Rect()
                for obj in objects:
                    if region.contains(obj):
                        bounds |= obj
                assert not bounds.is_empty, (board.slug,i)
                corner=fitz.Point(46+264*(i%2),147+111*(i//2))
                clip=bounds+(-3,-3,3,3)
                target=fitz.Rect(corner.x,corner.y,corner.x+255,corner.y+103)
                page.show_pdf_page(target,drawing,0,clip=clip)
        binary=pdf.tobytes(garbage=4,deflate=True)
    path.write_bytes(binary)


def guide(board,folder):
    data=read_data(board)
    path=SITE/'downloads/boards'/f'{board.slug}.pdf'
    c=Canvas(str(path),pagesize=(612,792),pageCompression=1,invariant=1)
    c.setTitle(board.name+' | PCB build guide')
    c.setAuthor(FACULTY+' / '+RESEARCH)
    pages=9 if board.two_layers else 8
    def header(title,caption):
        text(c,42,753,PROJECT+'   /   '+board.layer_label+'   /   Rev '+REVISION,9,GREEN,BOLD)
        text(c,42,713,title,min(25,526/stringWidth(title,BOLD,1)),INK,BOLD)
        block(c,42,688,caption,528,11,14,MUTED)
        c.setStrokeColor(HexColor('#c5d5dc'))
        c.setLineWidth(.6)
        c.line(42,43,570,43)
        text(c,42,26,FACULTY,7.5,MUTED)
        text(c,42,14,RESEARCH,7.5,MUTED)
        text(c,516,25,f'{c.getPageNumber()}   /   {pages}',9,GREEN,BOLD)
    header(board.name,board.goal)
    panel(c,42,279,528,368)
    draw_board(c,data,(42,279,528,368),'assembly')
    text(c,42,256,'PLACEMENT   /   FRONT VIEW',10,GREEN,BOLD)
    text(c,324,256,dimensions(data)+f"    /    {sum(holes(data).values())} holes",10,INK,BOLD)
    block(c,42,235,'Numbers identify pads. Boxes show approximate footprint extents. A dashed box marks a part mounted on the back. Use the fit sheet for scale.',size=10,color=MUTED)
    text(c,42,184,'How the circuit works',15,INK,BOLD)
    block(c,42,163,data['summary'],444,10.5,13)
    qr=QrCodeWidget('https://semiconductor-pcb-design.vercel.app/boards/'+board.slug+'.html',barWidth=70,barHeight=70)
    diagram=Drawing(70,70)
    diagram.add(qr)
    renderPDF.draw(diagram,c,500,51)
    text(c,42,97,'Download KiCad + CAM files',11,GREEN,BOLD)
    c.linkURL('https://semiconductor-pcb-design.vercel.app'+board.kicad,(42,93,204,112))
    text(c,42,73,'Original routed design   /   Supervised CAM review and physical testing pending',9,MUTED)
    c.showPage()
    header('Components and connections','Use these pad numbers in KiCad. The same net name joins points electrically. NC marks an intentionally unused pin.')
    y=633
    for part in data['parts']:
        name=part['ref']+'    '+part['value']
        panel(c,42,y-5,528,19)
        text(c,50,y,name,10,INK,BOLD)
        pins={p['pin']:p for p in part['pads']}
        labels=[]
        for number in sorted(pins,key=int):
            pad=pins[number]
            label=pad['name'] if pad['name']!=number else ''
            labels.append(number+(' ('+label+')' if label else '')+' = '+(pad['net'] or 'NC'))
        y=block(c,50,y-20,'    /    '.join(labels),508,9,11,GREEN)
        y=block(c,50,y-2,part['role'],508,9,11,MUTED)-14
    assert y>=35,(board.slug,'parts overflow',y)
    c.showPage()
    header('Schematic and pin labels','Follow each labeled connection to the same name on another symbol. Pin numbers correspond to the placement sheet. Zoom in to inspect small labels.')
    text(c,42,64,'KiCad 10  /  Original electrical connections  /  See schematic.pdf in the build kit for the full sheet.',9,MUTED)
    c.showPage()
    for side in (['front','back'] if board.two_layers else ['back']):
        back=side=='back'
        filename='B_Cu.gbl' if back else 'F_Cu.gtl'
        header('Bottom copper' if back else 'Top copper',
               'Underside view. Turn the board left to right to compare this mirrored drawing with the physical bottom face.' if back else 'Component-side view. Compare the top copper with the original board orientation in KiCad.')
        panel(c,42,202,528,445)
        draw_board(c,data,(42,202,528,445),side)
        text(c,42,177,'cam/'+filename,13,GREEN,BOLD)
        block(c,42,155,'Visual inspection only. Import the original Gerber with the drill and outline files at their shared origin. Let CircuitPro handle orientation once.',size=10)
        if back:
            block(c,42,107,'Compare the pad pattern and trace paths. Eased pad corners and footprint markings are simplified here. Verify exact geometry in the Gerber overlay.',size=10,color=MUTED)
        else:
            pads=pcb_handoff(data)
            block(c,42,108,'Review top-face solder access at '+(pads or 'the indicated contacts')+'. Check actual layer transitions in KiCad before machining unplated stock.',size=10,leading=12,color=MUTED)
        c.showPage()
    header('Fit and drill check','Print this page at 100% or Actual size. Measure the scale bar first. Place the real parts on the print to check spacing, pin order and lead size.')
    panel(c,42,350,528,298)
    draw_board(c,data,(42,365,528,282),'fit',True)
    c.setLineWidth(.7)
    c.setStrokeColor(HexColor(INK))
    c.line(66,372,66+20*mm,372)
    for x in (66,66+20*mm):
        c.line(x,368,x,376)
    text(c,132,369,'20 mm reference',9,INK,BOLD)
    text(c,42,323,'Front view   /   '+dimensions(data),13,INK,BOLD)
    text(c,42,298,'Hole diameter',10,GREEN,BOLD)
    text(c,175,298,'Count',10,GREEN,BOLD)
    text(c,247,298,'Component references',10,GREEN,BOLD)
    y=278
    for diameter,count in sorted(holes(data).items()):
        refs=[part['ref'] for part in data['parts'] if any(p['hole'][0]==diameter for p in part['pads'])]
        text(c,42,y,fmt(diameter)+' mm')
        text(c,175,y,str(count))
        text(c,247,y,', '.join(refs))
        y-=19
    text(c,42,183,'CircuitPro PM import map',14,INK,BOLD)
    for i,(name,role) in enumerate(layer_map(board)):
        text(c,42,160-i*18,'cam/'+name,10,GREEN,BOLD)
        text(c,207,160-i*18,role,10)
    block(c,42,80,'Confirm metric units and the physical plating process with your operator. KiCad through-hole pads can carry plated attributes. Drilling alone leaves an unplated hole.',size=9,leading=12,color=MUTED)
    c.showPage()
    header('From files to finished board','LPKF ProtoMat S64   /   CircuitPro PM   /   Complete these checks with your trained lab operator.')
    y=640
    for number,(label,body) in enumerate(instructions(board,data),1):
        c.setStrokeColor(HexColor(GREEN))
        c.rect(42,y-1,10,10,stroke=1,fill=0)
        text(c,62,y,f'{number}. {label}',11,INK,BOLD)
        y=block(c,62,y-15,body,503,10,12.5,MUTED)-17
    assert y>88,(board.slug,'checklist overflow',y)
    text(c,42,95,'Operator / date  ________________________     Board revision  _______________',10)
    text(c,42,68,'Measured result  _________________________________________________________',10)
    c.showPage()
    header('Assembly and inspection','Prerequisites: identify polarity, read pad numbers and use a meter with power removed. Start with the lowest parts. Confirm top-face access before fitting tall connectors.')
    y=634
    order=sorted(data['parts'],key=lambda p:(not p['ref'].startswith(('TP','V','R')),p['ref'].startswith('J')))
    for part in order:
        text(c,42,y,part['ref']+'   '+part['value'],10,GREEN,BOLD)
        y=block(c,42,y-14,guidance(part),528,9.5,12)-16
    text(c,42,y-6,'Reference material',12,INK,BOLD)
    y-=26
    for name,url in [('KiCad 10 PCB Editor','https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html'),
                     ('LPKF ProtoMat S64','https://www.lpkfusa.com/products-technologies/pcb-prototyping-equipment/products/lpkf-protomat-s64')]+[(model,DEVICES[model][1]) for model in sorted(set(device(p['value']) for p in order)-{''})]:
        text(c,42,y,name+'   /   Open reference',9,GREEN,BOLD)
        c.linkURL(url,(42,y-3,260,y+10))
        y-=16
    assert y>40
    c.showPage()
    header('Testing worksheet','Record your own observations. Include units and instrument settings. Unperformed checks remain pending.')
    text(c,42,630,'Predicted behavior',14,GREEN,BOLD)
    y=block(c,42,610,board.test)
    block(c,42,y-8,CALCULATIONS.get(board.number,'For numerical readings calculate absolute error = |observed - predicted|. For switch or logic states compare each expected state with the observation.'))
    for i,label in enumerate(['Test point and reference','Instrument, range and stimulus','Expected reading or state','Measured value and units','Difference and possible cause','Troubleshooting and repeat test','Instructor review and date']):
        base=486-i*57
        text(c,42,base,label,10,INK,BOLD)
        c.line(42,base-29,568,base-29)
    block(c,42,78,INSTITUTION,528,8,11,MUTED)
    c.showPage()
    c.save()
    insert_schematic(path,folder/'schematic.pdf',board,data)
    return path
