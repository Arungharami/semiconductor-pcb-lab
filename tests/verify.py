"""Check the static release independently of the build directory."""
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import urlsplit
from zipfile import ZipFile
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import fitz
from reportlab.lib.units import mm
sys.path.insert(0,'curriculum')
from build import BOARDS,SITE
from fabrication import read_data,holes,layer_map,verify_exports
from attribution import PROJECT,FACULTY,RESEARCH

class Links(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for key,url in attrs:
            if key not in ('src','href') or url.startswith(('https:', '#')): continue
            local=urlsplit(url).path.strip('/')
            if local: assert (SITE/local).exists(),url

checks=Counter()
for f in SITE.rglob('*.html'):
    text=f.read_text()
    Links().feed(text)
    assert text.index(FACULTY)<text.index(RESEARCH)
    checks['pages']+=1
for board in BOARDS:
    data=read_data(board)
    target=SITE/board.kicad.lstrip('/')
    html=(SITE/'boards'/f'{board.slug}.html').read_text()
    assert html.count('data-open=')==17+len(layer_map(board))
    assert 'data-layer="drills"' in html and ('data-layer="front"' in html)==board.two_layers
    with ZipFile(target) as z:
        assert not z.testzip()
        paths=z.namelist()
        assert all(f in paths for f in ['START-HERE.txt','Build-guide.pdf','schematic.pdf'])
        for ext in ['.kicad_pcb','.kicad_sch','.kicad_pro']:
            assert sum(p.endswith(ext) for p in paths)==1
        assert z.read('Build-guide.pdf')==(SITE/'downloads/boards'/f'{board.slug}.pdf').read_bytes()
        docs=z.read(next(p for p in paths if p.endswith('/design-review.txt'))).decode()
        for check in ['Found 0 DRC violations','Found 0 Footprint errors','Found 0 unconnected pads']: assert check in docs
        erc=z.read(next(p for p in paths if p.endswith('/erc.txt'))).decode()
        assert '; error' not in erc
        warnings=erc.count('; warning')
        assert warnings==(2 if board.number in (13,21) else 0),(board.slug,warnings)
        checks['ERC warnings']+=warnings
        with TemporaryDirectory() as tmp:
            for n,role in layer_map(board):
                assert n in html
                z.extract('cam/'+n,tmp)
            verify_exports(board,data,Path(tmp)/'cam')
        with fitz.open(stream=z.read('Build-guide.pdf'),filetype='pdf') as pdf:
            assert len(pdf)==(9 if board.two_layers else 8)
            for index,page in enumerate(pdf):
                assert page.get_text().strip()
                assert page.get_pixmap(matrix=fitz.Matrix(.65,.65)).width>0
                if index!=2:
                    assert all(18<word[0]<word[2]<590 and 0<word[1]<word[3]<790 for word in page.get_text('words')),(board.slug,index)
            assert any(abs(x['rect'].width-20*mm)<0.01 for x in pdf[-4].get_drawings())
            assert any(abs(x['rect'].width-data['size'][0]*mm)<0.01 and abs(x['rect'].height-data['size'][1]*mm)<0.01 for x in pdf[-4].get_drawings())
            checks['manual pages']+=len(pdf)
        checks['holes']+=sum(holes(data).values())
        checks['kits']+=1
        checks['CAM files']+=len(layer_map(board))
print(checks)
