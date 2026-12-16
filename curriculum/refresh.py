"""Refresh source packages and remove exact duplicate traces before building CAM."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
from subprocess import run
from build_kicad import ROOT,boards,parts_for,schematic
from attribution import PROJECT, FACULTY, RESEARCH, REVISION


def tidy_pcb(body):
    seen=set()
    def keep(match):
        track=match.group()
        start,end=re.findall(r'\((?:start|end) ([^)]*)\)',track)
        layer=re.search(r'\(layer "([^"]+)"',track)[1]
        net=re.search(r'\(net "([^"]+)"',track)[1]
        key=layer,net,*sorted((start,end))
        if start==end or key in seen:
            return ''
        seen.add(key)
        return track
    return re.sub(r'^\t\(segment\n.*?^\t\)\n',keep,body,flags=re.S|re.M)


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
