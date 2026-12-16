"""Generate and verify KiCad 10 manufacturing outputs for supervised CAM review."""
from collections import Counter
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
import json
import subprocess
import re

SITE = Path(__file__).resolve().parents[1] / 'site'


def fmt(value):
    return f'{value:.4f}'.rstrip('0').rstrip('.')


def holes(data):
    return Counter(pad['hole'][0] for part in data['parts'] for pad in part['pads'] if pad['hole'][0])


def drill_summary(data):
    return '  /  '.join(f'{fmt(diameter)} mm × {count}' for diameter, count in sorted(holes(data).items()))


def dimensions(data):
    return ' × '.join(map(fmt, data['size'])) + ' mm'


def layer_map(board):
    layers = [('B_Cu.gbl', 'Bottom copper')]
    if board.two_layers:
        layers.insert(0, ('F_Cu.gtl', 'Top copper'))
    return [*layers, ('Edge_Cuts.gm1', 'Board outline'), ('Holes.drl', 'Drill data')]


def pcb_handoff(data):
    # Find THT pads where the traces land on the component face.
    contacts = []
    for part in data['parts']:
        for pad in part['pads']:
            if not pad['hole'][0]:
                continue
            x, y = pad['at']
            for a,b,c,d,width,side,net in data['tracks']:
                if side != 'front' or net != pad['net']:
                    continue
                dx,dy=c-a,d-b
                t=max(0,min(1,((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy or 1)))
                if abs(a+t*dx-x) < pad['size'][0]/2 and abs(b+t*dy-y) < pad['size'][1]/2:
                    contacts.append(f"{part['ref']}.{pad['pin']}")
                    break
    return ', '.join(dict.fromkeys(contacts))


def read_data(board):
    return json.loads((SITE / 'board-data' / f'{board.slug}.json').read_text())


def verify_exports(board, data, folder):
    profile = (folder / 'Edge_Cuts.gm1').read_text()
    vertices = [(int(x)/1e6, -int(y)/1e6) for x,y in re.findall(r'X(-?\d+)Y(-?\d+)D0[12]\*', profile)]
    assert len(vertices) == 5 and vertices[0] == vertices[-1], board.slug
    x0,y0 = min(x for x,y in vertices),min(y for x,y in vertices)
    width,height=data['size']
    assert {(round(x-x0,4),round(y-y0,4)) for x,y in vertices} == {(0,0),(0,height),(width,height),(width,0)}
    expected = Counter((round(x+x0,3),round(y+y0,3),pad['hole'][0])
                       for part in data['parts'] for pad in part['pads'] if pad['hole'][0]
                       for x,y in [pad['at']])
    drill = (folder / 'Holes.drl').read_text()
    assert 'METRIC' in drill and 'M30' in drill
    tools = dict(re.findall(r'^(T\d+)C([\d.]+)',drill,re.M))
    actual = Counter()
    for line in drill.splitlines():
        if line in tools:
            diameter=float(tools[line])
        elif line.startswith('X'):
            x,y = line[1:].split('Y')
            actual[float(x),-float(y),diameter]+=1
    assert actual == expected, (board.slug, actual-expected,expected-actual)
    for name,side in [('B_Cu.gbl','back'),('F_Cu.gtl','front')]:
        if side == 'front' and not board.two_layers:
            continue
        copper = (folder / name).read_text()
        assert '%MOMM*%' in copper and 'M02*' in copper
        # Compare every routed straight segment (KiCad may reverse endpoints).
        def point(x,y):
            return round(x,5),round(y,5)
        def pair(p,q):
            return tuple(sorted([p,q]))
        planned = {pair(point(x+x0,y+y0),point(a+x0,b+y0)) for x,y,a,b,w,layer,net in data['tracks'] if layer==side}
        drawn=set()
        for x,y,command in re.findall(r'^X(-?\d+)Y(-?\d+)D0([123])\*',copper,re.M):
            pos=point(int(x)/1e6,-int(y)/1e6)
            if command=='1':
                drawn.add(pair(previous,pos))
            previous=pos
        assert planned <= drawn, (board.slug, name, planned-drawn)


def prepare_project(source, board):
    body=source.read_text()
    if board.number==1:
        libraries=sorted(set(re.findall(r'\(footprint "([^:]+):',body)))
        entries=[f'(lib (name "{name}") (type "KiCad") (uri "${{KICAD10_FOOTPRINT_DIR}}/{name}.pretty") (options "") (descr ""))' for name in libraries]
        (source.parent/'fp-lib-table').write_text('(fp_lib_table (version 7)\n'+'\n'.join(entries)+'\n)\n')
        symbols=("Device","Transistor_BJT","Connector","Jumper")
        entries=[f'(lib (name "{name}") (type "KiCad") (uri "${{KICAD10_SYMBOL_DIR}}/{name}.kicad_sym") (options "") (descr ""))' for name in symbols]
        (source.parent/'sym-lib-table').write_text('(sym_lib_table (version 7)\n'+'\n'.join(entries)+'\n)\n')
        return
    body=re.sub(r'(\(property "Reference" "[^"]+"[^\n]*\n(?:\t{3}[^\n]+\n){2})\t{3}\(hide yes\)\n',r'\1',body)
    body=body.replace('(attr exclude_from_pos_files exclude_from_bom)','(attr exclude_from_pos_files)')
    # Carry the schematic's explicitly unused IC outputs through to PCB parity.
    netlist = (source.parent / 'connectivity.xml').read_text()
    for unused,pin in re.findall(r'name="(unconnected-\(U1-[^-()]*-?Pad(\d+)\))"',netlist):
        def pin_net(match):
            pad=match.group()
            if '(net "' in pad:
                return pad
            return pad.replace('(uuid "', f'(net "{unused}")\n\t\t\t(uuid "')
        body=re.sub(r'\t\t\(pad "'+pin+r'" thru_hole [^\n]*\n(?:\t{3}[^\n]*\n)*\t\t\)', pin_net, body)
    if board.slug=='potentiometer-reference':
        body=body.replace('(gr_rect\n\t\t(start 0 0)', '(gr_rect\n\t\t(start -2 0)')
        path=SITE/'board-data'/f'{board.slug}.json'
        data=read_data(board)
        if data['size'][0]==41.91:
            data['size'][0]=43.91
            for part in data['parts']:
                part['box'][0]=round(part['box'][0]+2,4)
                for pad in part['pads']:
                    pad['at'][0]=round(pad['at'][0]+2,4)
            for track in data['tracks']:
                for i in (0,2):
                    track[i]=round(track[i]+2,4)
            path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
    source.write_text(body)


def export(board, workspace):
    folder=workspace / board.slug
    folder.mkdir(parents=True,exist_ok=True)
    package=SITE / board.kicad.lstrip('/')
    with ZipFile(package) as archive:
        for item in archive.namelist():
            if item.startswith('sheets/') or item.endswith('/') or '/cam/' in item or item.startswith('cam/') or Path(item).name in ('Build-guide.pdf','START-HERE.txt','drill-report.txt','schematic.pdf'):
                continue
            archive.extract(item,folder)
    source,=folder.rglob('*.kicad_pcb')
    schematic=source.with_suffix('.kicad_sch')
    prepare_project(source,board)
    def run(*args):
        result=subprocess.run(['kicad-cli',*args],cwd=source.parent,capture_output=True,text=True)
        if result.returncode:
            raise RuntimeError((board.slug,args,result.stdout,result.stderr))
    reports=folder/'docs' if board.number==1 else source.parent
    run('sch','erc','-o',str(reports/'erc.txt'),schematic.name)
    run('sch','erc','--severity-error','--exit-code-violations','-o',str(reports/'erc-errors.txt'),schematic.name)
    run('pcb','drc','--schematic-parity','--exit-code-violations','--severity-error','-o',str(reports/'drc.txt'),source.name)
    run('pcb','drc','--schematic-parity','-o',str(reports/'design-review.txt'),source.name)
    run('sch','export','pdf','--exclude-drawing-sheet','--exclude-pdf-property-popups','--no-background-color','-o',str(folder/'schematic.pdf'),schematic.name)
    cam=folder/'cam'
    cam.mkdir(exist_ok=True)
    layers='F.Cu,B.Cu,Edge.Cuts' if board.two_layers else 'B.Cu,Edge.Cuts'
    run('pcb','export','gerbers','--no-x2','--no-netlist','--disable-aperture-macros','--layers',layers,'-o',str(cam)+'/',source.name)
    run('pcb','export','drill','--excellon-units','mm','--excellon-zeros-format','decimal','-o',str(cam)+'/',source.name)
    for path in cam.iterdir():
        if path.suffix=='.drl':
            path.rename(cam/'Holes.drl')
        elif path.suffix=='.gbrjob':
            path.unlink()
        else:
            path.rename(cam/path.name.removeprefix(source.stem+'-'))
    assert sorted(p.name for p in cam.iterdir())==sorted(name for name,_ in layer_map(board))
    verify_exports(board,read_data(board),cam)
    return board.slug


def export_all(boards, workspace):
    with ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(lambda board: export(board,workspace),boards):
            print('Verified',result,flush=True)


def instructions(board,data):
    two=board.two_layers
    project='hardware/transistor-switch.kicad_pro' if board.number==1 else f'{board.slug}/{board.slug}.kicad_pro'
    side_check = (
        'Register both faces on scrap with the lab fixture or fiducials. Follow the software flip prompt. '
        'Check hole-to-pad alignment again on the second face before cutting.'
        if two else 'Use bottom copper only. Identify pin 1 and check the bottom face against the mirrored drawing before cutting.'
    )
    joins = (
        'Check top-side solder access before installing headers or sockets. For unplated stock, connect both faces where needed with accessible soldered leads or approved stitches. Verify each transition with a meter.'
        if two else 'Fit through-hole parts from the blank face and solder on the copper face. Check any surface-mount parts against the placement map.'
    )
    if board.number in (13,20,21):
        test='Leave the board unpowered. '+board.test
    else:
        test='Use the specified input and a current-limited source where power is required. '+board.test
    return [
        ('Open the original project',f'Extract the entire ZIP. Open {project} in KiCad 10. Check the schematic, part values, pin 1 and polarity.'),
        ('Check fit and clearance','Print the fit sheet at actual size. Confirm the ruler, holes and actual leads. If you edit the board, rerun ERC and DRC and export fresh CAM files from that revision.'),
        ('Import into CircuitPro PM',f'With the operator, start the {board.layer_label.lower()} job for your stock. Use File > Import on the files inside cam/. Match the layer table and verify {dimensions(data)} and {sum(holes(data).values())} holes.'),
        ('Review the machining preview','Check origin, metric scale, drill overlay, clearance paths and edge retention. Leave the CAM files in their supplied orientation. The operator sets tools and material parameters with the installed S64 procedure.'),
        ('Prove the setup on scrap','Confirm the enclosure, extraction, backing and hold-down with the operator. Test isolation and hole fit. '+side_check),
        ('Machine and inspect','Have the trained operator run the approved phases, keeping the outline release last. Inspect for bridges, broken traces and burrs before assembly.'),
        ('Assemble with power off',joins+' Check for unintended shorts before connecting a source.'),
        ('Record the result',test)
    ]


def write_package(board, folder, pdf):
    data=read_data(board)
    lines=[board.name,board.layer_label+' / '+dimensions(data), 'Drills: '+drill_summary(data),
           '', 'Use the original board with this CAM set. Supervised S64 review and physical testing are pending.',
           'Use Build-guide.pdf for layout views and schematic.pdf for the electrical design.',
           'Only the cam folder contains CircuitPro import files.', '']
    lines += [f'cam/{name}  ->  {role}' for name,role in layer_map(board)]
    lines += ['', 'The metric drill export uses KiCad through-hole pad conventions. Confirm the plating process with the operator. Drilling alone leaves a nonconductive hole.']
    if board.two_layers:
        lines += ['Front trace contacts on through-hole pads to inspect: '+(pcb_handoff(data) or 'See the top copper map.')]
    for i,(name,description) in enumerate(instructions(board,data),1):
        lines.extend(['',f'{i}. {name}',description])
    (folder/'START-HERE.txt').write_text('\n'.join(lines)+'\n')
    if board.number==1:
        (folder/'README.md').write_text('# Transistor switch\n\nOpen START-HERE.txt for the current file list and lab workflow.\n')
    from resources import extras
    extras(board,folder,pdf)
    target=SITE/board.kicad.lstrip('/')
    stage=target.with_suffix('.zip.tmp')
    with ZipFile(stage,'w',ZIP_DEFLATED) as z:
        z.write(folder/'START-HERE.txt','START-HERE.txt')
        z.write(pdf,'Build-guide.pdf')
        for file in sorted(folder.rglob('*')):
            if file.is_file() and file.name != 'START-HERE.txt' and file.suffix not in {'.kicad_prl','.lck','.bak'}:
                z.write(file,file.relative_to(folder))
    stage.replace(target)
