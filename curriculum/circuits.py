"""Make cross-probe targets from the vector schematic included in each kit."""
from zipfile import ZipFile
import fitz
import json
from fabrication import SITE,read_data

def render_circuit(board):
    refs={p['ref'] for p in read_data(board)['parts']}
    with ZipFile(SITE/board.kicad.lstrip('/')) as z:
        pdf=fitz.open(stream=z.read('schematic.pdf'),filetype='pdf')
    page=pdf[0]
    words=page.get_text('words')
    objects=[fitz.Rect(box) for _,box in page.get_bboxlog()]
    svg=page.get_svg_image()
    body=svg.split('>',1)[1].rsplit('</svg>',1)[0]
    # Keep all paths in the original coordinate system. Place cropped instances in two columns.
    targets={}
    windows=[]
    if board.number==1:
        box=fitz.Rect()
        for obj in objects: box|=obj
        box+=(-6,-6,6,6)
        width,height=box.width,box.height
        windows.append((0,0,width,height,box))
        for x,y,x2,y2,label,*_ in words:
            if label in refs:
                targets[label]=[max(0,x-box.x0-19),max(0,y-box.y0-6),min(44,box.x1-x+19),22]
    else:
        width,height=528,111*((len(refs)+1)//2)
        for i in range(len(refs)):
            x=144+(i%4)*259.2
            y=136.8+(i//4)*194.4
            region=fitz.Rect(x-89,y-85,x+163,y+77)
            box=fitz.Rect()
            for obj in objects:
                if region.contains(obj):box|=obj
            names={word[4] for word in words if region.contains(fitz.Point(word[0],word[1])) and word[4] in refs}
            assert len(names)==1,(board.slug,names)
            left,top=4+264*(i%2),4+111*(i//2)
            targets[names.pop()]=[left,top,255,103]
            windows.append((left,top,255,103,box+(-3,-3,3,3)))
    assert set(targets)==refs,(board.slug,refs-set(targets))
    root=f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {width} {height}"><defs><g id="sheet">{body}</g></defs>'
    for x,y,w,h,b in windows:
        root+=f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="{b.x0} {b.y0} {b.width} {b.height}"><use xlink:href="#sheet"/></svg>'
    (SITE/'circuits'/(board.slug+'.svg')).write_text(root+'</svg>')
    return {ref:[round(a/v*100,3) for a,v in zip(rect,[width,height,width,height])] for ref,rect in targets.items()}

def generate_circuits(boards):
    (SITE/'circuits').mkdir(exist_ok=True)
    (SITE/'targets.json').write_text(json.dumps({b.slug:render_circuit(b) for b in boards}))
