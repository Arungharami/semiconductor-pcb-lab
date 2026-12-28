"""Use KiCad 10's native board reader to check the JS transforms."""
import json, pathlib, sys, pcbnew as pcb
sys.path.insert(0,'curriculum')
from build_viewers import layout_data
count=0
for f in pathlib.Path(sys.argv[1]).glob('*.kicad_pcb'):
 b=pcb.LoadBoard(str(f))
 assert len(b.GetTracks())==0
 expected=json.loads(f.with_suffix('.json').read_text())
 source=json.loads((pathlib.Path('site/board-data')/f.with_suffix('.json').name).read_text())
 for fp in b.GetFootprints():
  ref=fp.GetReference()
  group=next(p for p in expected if p['ref']==ref)
  old=next(p for p in source['parts'] if p['ref']==ref)
  origin=[pcb.ToMM(x)-a-d for x,a,d in zip(fp.GetPosition(),old['anchor'],(.5,1))]
  for pad in fp.Pads():
   if not pad.GetNumber():continue
   pos=[pcb.ToMM(x)-a for x,a in zip(pad.GetPosition(),origin)]
   assert any(p['pin']==pad.GetNumber() and max(abs(x-y) for x,y in zip(pos,p['at']))<.001 and abs((p['angle']-pad.GetOrientationDegrees()+180)%360-180)<.01 for p in group['pads']),(f,ref,pos)
 count+=1
print(count,'drafts')
assert count==40
