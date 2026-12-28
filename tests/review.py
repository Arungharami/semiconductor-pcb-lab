"""Engineering review ledger. Distances are in mm, lengths sum segments on both layers."""
import sys
from math import hypot
from itertools import combinations
from pathlib import Path
sys.path.insert(0,'curriculum')
from build import BOARDS
from fabrication import read_data,pcb_handoff
from attribution import CREDIT
rows=['# Board review ledger',CREDIT.replace('\n','  \n'),
      'Distances and lengths are in millimeters. Ring is the minimum nominal radial margin from pad width and hole size. Verify the actual part and tool tolerances before use. Supply spacing is pad center distance to the closest capacitor on the positive rail. Check the routed return separately.','| Design | Sides | Parts | Holes | Ring | Trace sum | Supply spacing | Inspect before build |','|---|---:|---:|---:|---:|---:|---:|---|']
for b in BOARDS:
    d=read_data(b)
    parts=d['parts']
    holes=[p for part in parts for p in part['pads'] if p['hole'][0]]
    tracks=d['tracks']
    assert len(set((tuple(sorted([(x,y),(a,c)])),s,n) for x,y,a,c,w,s,n in tracks))==len(tracks)
    assert all((x,y)!=(a,c) for x,y,a,c,*_ in tracks)
    assert {net for net,_ in b.nets}=={pad['net'] for part in parts for pad in part['pads'] if pad['net']}
    for p,q in combinations(tracks,2):
        if p[4:]!=q[4:]: continue
        for i,j in [(0,1),(1,0)]:
            if p[i]==p[i+2]==q[i]==q[i+2]:
                assert min(max(p[j],p[j+2]),max(q[j],q[j+2]))<=max(min(p[j],p[j+2]),min(q[j],q[j+2])),(b.slug,p,q)
    assert {t[5] for t in tracks}==({'back','front'} if b.two_layers else {'back'})
    ring=min((min(p['size'])-max(p['hole']))/2 for p in holes)
    assert ring>0
    total=sum(hypot(a-x,c-y) for x,y,a,c,*_ in tracks)
    bypass='—'
    for ic in parts:
        if not ic['ref'].startswith('U'):continue
        pin=next(p for p in ic['pads'] if p['net']=='5V' and p['name'] in ('VCC','VDD'))
        x,y=pin['at']
        dist,ref=min((hypot(x-pad['at'][0],y-pad['at'][1]),part['ref']) for part in parts if part['ref'].startswith('C') for pad in part['pads'] if pad['net']=='5V')
        bypass=f'{ref} to U1.{pin["pin"]} · {dist:.3f}'
    handoff=' Verify top access on '+pcb_handoff(d)+'.' if b.two_layers else ''
    rows.append(f'| {b.name} | {1+int(b.two_layers)} | {len(parts)} | {len(holes)} | {ring:.2f} | {total:.2f} | {bypass} | {b.layout}{handoff} |')
Path('docs/engineering-review.md').write_text('\n\n'.join(rows[:3])+'\n\n'+'\n'.join(rows[3:])+'\n')
