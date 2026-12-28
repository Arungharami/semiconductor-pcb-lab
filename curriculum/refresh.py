"""Refresh source packages and remove exact duplicate traces before building CAM."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
from subprocess import run
from build_kicad import ROOT,boards,parts_for,schematic
from attribution import PROJECT, FACULTY, RESEARCH, REVISION


def tidy_pcb(body):
    """Split axis-aligned runs at all collinear endpoints and emit each span once."""
    from collections import defaultdict
    from decimal import Decimal
    from uuid import uuid5,NAMESPACE_URL
    segments=re.compile(r'^\t\(segment\n.*?^\t\)\n',re.M|re.S)
    cuts=defaultdict(set)
    seen=set()
    def parse(track):
        a,b=[tuple(map(Decimal,p.split())) for p in re.findall(r'\((?:start|end) ([^)]*)\)',track)]
        kind=tuple(re.findall(r'\((?:width|layer|net) ([^)]*)\)',track))
        axis=0 if a[1]==b[1] else 1 if a[0]==b[0] else None
        return a,b,kind,axis
    for match in segments.finditer(body):
        a,b,kind,axis=parse(match.group())
        if axis is not None:
            cuts[kind,axis,a[1-axis]].update([a[axis],b[axis]])
    def clean(match):
        track=match.group()
        a,b,kind,axis=parse(track)
        if max(abs(x-y) for x,y in zip(a,b))<Decimal('0.000002'):
            return ''
        points=[a,b]
        if axis is not None:
            lo,hi=sorted([a[axis],b[axis]])
            line=cuts[kind,axis,a[1-axis]]
            points=[(v,a[1]) if axis==0 else (a[0],v) for v in sorted(line,reverse=a[axis]>b[axis]) if lo<=v<=hi]
        pieces=[]
        for start,end in zip(points,points[1:]):
            key=kind,*sorted([start,end])
            if key in seen: continue
            seen.add(key)
            piece=track
            if (start,end)!=(a,b):
                for label,point in [('start',start),('end',end)]:
                    piece=re.sub(r'\('+label+r' [^)]*\)','('+label+' '+' '.join(format(v,'f') for v in point)+')',piece)
                uid=str(uuid5(NAMESPACE_URL,piece))
                piece=re.sub(r'\(uuid "[^"]*"\)','(uuid "'+uid+'")',piece)
            pieces.append(piece)
        return ''.join(pieces)
    return segments.sub(clean,body)


def refresh(number,slug,row):
    root=ROOT/'site/downloads'
    package=root/('transistor-switch-kit.zip' if number==1 else f'kicad/{slug}-kicad.zip')
    with TemporaryDirectory() as tmp:
        with ZipFile(package) as archive:
            archive.extractall(tmp)
        path=next(Path(tmp).rglob('*.kicad_pcb'))
        sch=path.with_suffix('.kicad_sch')
        if number!=1:
            source,lib=schematic(slug,row[0],parts_for(row))
            (path.parent/'lesson.kicad_sym').write_text(lib)
        else:
            source=sch.read_text()
        caption=f'(title_block (title "{row[0]}") (rev "{REVISION}") (company "{PROJECT}") (comment 1 "{FACULTY}") (comment 2 "{RESEARCH}"))'
        source=re.sub(r'\(title_block\s+\(title "[^"]*"\)\s+\(rev "[^"]*"\)(?:\s+\((?:company|comment \d) "[^"]*"\))*\s*\)',lambda _:caption,source)
        sch.write_text(source)
        layout=tidy_pcb(path.read_text())
        if '(title_block' not in layout:
            layout=layout.replace('(paper "A4")','(paper "A4")\n\t'+caption)
        path.write_text(layout)
        run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o','connectivity.xml',sch.name],cwd=path.parent,check=True)
        stage=package.with_suffix('.tmp')
        with ZipFile(stage,'w',ZIP_DEFLATED) as updated:
            for file in sorted(Path(tmp).rglob('*')):
                if file.is_file() and file.suffix not in ('.kicad_prl','.lck'):
                    updated.write(file,file.relative_to(tmp))
        stage.replace(package)


if __name__=='__main__':
    for record in boards():
        refresh(*record)
