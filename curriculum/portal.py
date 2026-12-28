"""Static, progressively enhanced teaching and manufacturing views."""
from html import escape as e
from attribution import PROJECT, FACULTY, RESEARCH, INSTITUTION
from resources import meta, guidance, CALCULATIONS, TOPICS
from devices import device, DEVICES
from fabrication import read_data
from stages import journey

START="/boards/2n3904-transistor-switch.html"
CREDITS=f'<strong>{e(PROJECT)}</strong><br>{FACULTY}<br>{RESEARCH}<br>{INSTITUTION}'
NAV=[('Home','/'),('Learning path','/learn.html'),('PCB library','/#designs'),('Design studio',START+'#studio'),('Virtual electronics bench',START+'#bench'),('Component library','/components.html'),('Manufacturing lab',START+'#fabricate'),('Downloads','/downloads.html'),('My lab progress','/progress.html'),('About and research','/about.html')]
def navigation():
    menu=''.join(f'<a href="{href}">{name}</a>' for name,href in NAV)
    return f'''<a class="skip" href="#main">Skip to content</a><header class="top"><div class="wrap nav">
<a class="brand" href="/"><i class="chip" aria-hidden="true"></i>{PROJECT}</a>
<nav aria-label="Main"><a href="/#designs">PCB library</a><a href="{START}#fabricate">S64 workflow</a><a href="/progress.html">My progress</a></nav>
<div class="actions"><button id="theme" aria-label="Toggle dark theme">◐</button><details class="menu"><summary>Menu ☰</summary><div>{menu}</div></details></div>
</div></header>'''

def headline(b):
    return f'''<section class="hero"><div class="intro-copy"><p class="kicker">PCB studio &nbsp; / &nbsp; 01 of 40</p>
<h1>Build a transistor switch.</h1><p>Explore the circuit, switch on the LED and follow the board from KiCad to a supervised ProtoMat S64 session.</p>
<div class="actions"><a class="button" href="{START}">Start My First PCB →</a><a class="ghost" href="#designs">Explore all 40 designs</a></div>
<p class="quick"><a href="{START}#studio">Open design studio</a> · <a href="{START}#fabricate">Learn the S64 workflow</a> · <a href="{b.kicad}" download>Download starter kit</a></p>
</div><div id="demo">{scene(b)}<div class="actions"><select id="demoPart" aria-label="Inspect a part"></select><select id="demoNet" aria-label="Highlight net"></select><a href="{START}#bench">Try the circuit ↗</a></div><p id="demoRole" aria-live="polite"></p></div></section>
<div class="paths"><a href="/?level=Beginner#designs">01 &nbsp; Beginner <small>Polarity, assembly and continuity</small></a><a href="/?level=Intermediate#designs">02 &nbsp; Intermediate <small>Timing, measurement and two layers</small></a><a href="/?level=Advanced#designs">03 &nbsp; Advanced <small>Logic, interfaces and research</small></a></div>'''

def scene(b):
    return f'''<div class="scene" data-scene="{b.slug}"><div class="viewport"><img src="/previews/{b.slug}.svg" alt="Illustration of {e(b.name)}"><canvas hidden aria-label="Illustrative 3D assembly. Drag to orbit, shift-drag to pan, or use controls."></canvas><div class="labels"></div></div>
<div class="actions camera"><button data-cam="iso">Reset</button><button data-cam="top">Top</button><button data-cam="bottom">Bottom</button><button data-cam="orbit">Orbit</button><button data-cam="in" aria-label="Zoom in">+</button><button data-cam="out" aria-label="Zoom out">−</button><button data-cam="explode" aria-pressed="false">Explode</button><button data-cam="full">Fullscreen</button></div>
<details><summary>Layers, labels and assembly</summary><div class="actions">
<select aria-label="Copper" class="metal"><option>All copper</option><option>Bottom only</option>{'<option>Front only</option>' if b.two_layers else ''}<option>Hide copper</option></select>
<label><input type="checkbox" class="only"> Isolate</label><label><input type="checkbox" class="text" checked> Labels</label>
<label><input type="checkbox" class="mask"> Finished look</label>
<label>Board opacity <input type="range" min="0" max="100" value="64" class="opacity"></label>
<label>Parts installed <input type="range" min="0" max="{len(read_data(b)['parts'])}" value="{len(read_data(b)['parts'])}" class="sequence"></label></div></details>
<small>Illustrative bodies · Translucent board reveals copper · Drag to orbit, Shift + drag to pan.</small></div>'''

def options(boards):
    return ''.join(f'<option value="{b.slug}">{e(b.name)}</option>' for b in boards)

def filters():
    return '<div class="actions"><select id="level" aria-label="Level"><option value="">All levels</option><option>Beginner</option><option>Intermediate</option><option>Advanced</option></select><select id="topic" aria-label="Topic"><option value="">All topics</option>'+''.join(f'<option>{t}</option>' for t in TOPICS)+'</select><a href="/compare.html">Compare boards ⇄</a><a href="/learn.html">Learning path</a></div>'

def tasks(b,d):
    return ''.join(f'''<li><label><input type="checkbox"><strong>{i:02} &nbsp; {e(title)}</strong></label>
<details {'open' if i==1 else ''}><summary>Instructions and checks</summary><p>{e(action)}</p><p><b>What you need</b> · {e(need)}</p><p><b>Operator</b> · {e(operator)}</p><p><b>Complete when</b> · {e(goal)}</p><p><b>If something goes wrong</b> · {e(recovery)}</p>
<button data-open="{view}">Inspect {view} ↑</button> <a href="{'#report' if i==16 else '#bench' if i in (2,14,15) else '#files'}">{'Lab record' if i==16 else 'Open bench' if i in (2,14,15) else 'Get files'}</a></details></li>''' for i,(title,action,need,operator,goal,recovery,view) in enumerate(journey(b,d),1))

def chip_info(p):
    key=device(p['value'])
    link='Check the stocked part against its supplier drawing.'
    if key:
        brand,url,_=DEVICES[key]
        link=f'<a target="_blank" rel="noopener" href="{url}">{brand} · {key} datasheet ↗</a> · Confirm the ordering suffix.'
    return f'<p>{e(guidance(p))}</p><p>{link}</p>'

def resources(b):
    entries=['.kicad_pro','.kicad_sch','.kicad_pcb']+(['.kicad_sym'] if b.number!=1 else [])+['sym-lib-table','fp-lib-table','schematic.pdf','sheets/Pin-map.pdf','sheets/Placement.pdf','sheets/Bottom-copper.pdf','sheets/Fit-and-drill.pdf','BOM.csv','cam/B_Cu.gbl','cam/Edge_Cuts.gm1','cam/Holes.drl','START-HERE.txt','Workflow.txt','/erc.txt','/drc.txt','/design-review.txt','Parity.txt','sheets/Assembly.pdf','sheets/Checklist.pdf','sheets/Testing.pdf','COMPONENT-GUIDE.md','Revision.txt']
    if b.two_layers: entries+=['cam/F_Cu.gtl','sheets/Top-copper.pdf']
    items=''.join(f'<option value="{name}">{name.lstrip("/")}</option>' for name in entries)
    return f'''<section id="files" class="panel"><p class="kicker">Original routed design · Rev 2.0</p><h2>Design files</h2><div class="actions">
<a class="button" href="{b.kicad}" download>Complete kit ↓</a><a class="ghost" href="/downloads/boards/{b.slug}.pdf" download>Lab manual ↓</a><select aria-label="Individual file" id="entry">{items}</select><button data-kit="{b.kicad}">Get selected file ↓</button></div>
<p role="status" class="delivery"></p><p>Open the complete kit to edit in KiCad 10. Symbols and footprints are embedded in the schematic and PCB. Check the footprint column in BOM.csv. Fit-and-drill includes the drill map and actual-size drawing.</p></section>'''

def bench(b):
    d=read_data(b)
    rows=''.join(f'''<tr data-row="{p['ref']}"><td><button data-ref="{p['ref']}">{p['ref']}</button></td><td>{e(p['value'])}</td><td>{e(p['role'])}{chip_info(p)}</td></tr>''' for p in d['parts'])
    return f'''<section id="bench" class="panel" data-number="{b.number}"><p class="kicker">Virtual electronics bench</p><h2>How it works</h2>
<div class="columns"><div><h3>Input and signal path</h3><p>{e(meta(b)['input'])} · {e(d['summary'])}</p><p>{e(CALCULATIONS.get(b.number,''))}</p></div>
<div><h3>Expected result</h3><p>{e(b.test)}</p><p>Unexpected output? Disconnect power, check pin 1 and polarity, then trace the selected net for opens and solder bridges.</p></div></div>
<div id="model"></div><div id="meter"></div><a href="#report">Record your observations ↓</a></section>
<details class="panel" id="bom"><summary>Components and bill of materials · {len(d['parts'])} parts</summary><table><thead><tr><th>Ref</th><th>Value</th><th>Function and installation</th></tr></thead><tbody>{rows}</tbody></table></details>'''

def report(b):
    return f'''<section class="panel" id="report"><p class="kicker">My lab progress</p><h2>Lab record</h2><div id="quiz"></div>
<form id="notes"><div class="columns">{''.join(f'<label>{name}<textarea name="{name}" rows="3" maxlength="5000"></textarea></label>' for name in ['Prediction and assumptions','Probe points, mode and units','Calculated results','Physical readings or pending','Faults, rework and observations','Instructor feedback'])}</div><button type="button" id="record">Export lab report ↓</button> <span role="status"></span></form>
<p>Saved on this device. Avoid personal details. <a href="/progress.html">Back up your work</a> · <a href="/learn.html#rubric">Assessment criteria</a></p></section>'''

def extra_pages(boards):
    components={}
    for b in boards:
        for p in read_data(b)['parts']:
            components.setdefault((p['value'],p['footprint']),(p,b))
    catalogue=''.join(f'<details><summary>{e(value)} · {e(fp)}</summary><p>{e(p["role"])}</p>{chip_info(p)}<a href="/boards/{b.slug}.html?part={p["ref"]}#studio">{e(b.name)} · {p["ref"]} ↗</a></details>' for (value,fp),(p,b) in sorted(components.items()))
    terms=dict(PCB='A printed circuit board supports parts and connects their pins with copper.',Schematic='An electrical drawing of parts and connections.',Footprint='The pads and physical space for a part.',Pad='Copper where a lead or contact connects.',Trace='A copper path between pads.',Via='A conductive connection between layers. A bare drilled hole needs an interconnect.',Gerber='Artwork for one manufacturing layer.',Excellon='Hole positions and drill sizes.',CAM='Computer-aided manufacturing turns design data into a job.',DRC='Design rule check for PCB geometry and routing.',ERC='Electrical rules check for the schematic.',Fiducial='A reference mark for alignment.',Continuity='An unbroken conductive path.',Polarity='The required direction of a connection.')
    glossary=''.join(f'<p><b>{k}</b> · {v}</p>' for k,v in terms.items())
    return {
      'learn':('Learning path',f'''<p>Start with an unpowered continuity exercise. Ask an instructor to review any physical setup before applying power.</p>
<div class="columns"><section class="panel"><h2>Beginner</h2><p>Identify pads, check LED polarity and explain the return path. Practice with an unpowered board first.</p><a href="{START}#bench">Explore a transistor switch</a></section>
<section class="panel"><h2>Intermediate</h2><p>Predict a filter cutoff, compare waveforms and check two-sided registration.</p><a href="/boards/555-pulse-generator.html#bench">Vary the 555 timing network</a></section>
<section class="panel"><h2>Advanced</h2><p>Compare logic states and investigate how shorter supply paths affect an IC layout. Plan a controlled comparison.</p><a href="/boards/led-logic-and-indicator.html#bench">Check an AND gate</a></section></div>
<h2 id="rubric">Instructor rubric</h2><p>Score each criterion from 0 to 2. Award 0 for missing evidence, 1 for a partial explanation and 2 for a reproducible demonstration. Record the evidence in the lab report.</p><ol><li>Explain signal path and identify polarity.</li><li>Verify package, routing and design checks.</li><li>Map CAM files and explain the supervised trial.</li><li>Predict and document readings with units and uncertainty.</li><li>Diagnose a discrepancy and propose a retest.</li></ol><h2>Glossary</h2>{glossary}'''),
      'components':('Component library',f'<input id="partFilter" type="search" aria-label="Find component" placeholder="Search value or footprint"><div id="components">{catalogue}</div>'),
      'about':('About and research',f'<p>{CREDITS}</p><p>This educational research project explores how students move from electrical intent to inspection of an assembled prototype. Compare a prediction with a supervised measurement and document discrepancies. The site does not certify equipment settings or laboratory approval.</p><a href="/workflow.html">Read the fabrication guide</a>'),
      'compare':('Compare boards','<div class="columns">'+''.join(f'<div><select class="compare" aria-label="Board {i}">{options(boards)}</select><section></section></div>' for i in (1,2))+'</div>'),
      'progress':('My lab progress','<p>Progress and revisions stay in this browser. A completed checklist records your own work. It does not change engineering verification status.</p><div class="actions"><button id="backup">Export progress ↓</button><label>Import backup <input type="file" accept=".json" id="restore"></label></div><p id="restoreStatus" role="status"></p><div id="entries"></div>'),
      'downloads':('Download center',f'''<p>Choose a project for individual files or create an archive in this browser.</p><div class="actions"><select id="pickKit" aria-label="Project">{options(boards)}</select><a id="goKit" href="{START}#files">Open files →</a></div>
<h2>Collections</h2><div class="actions">{''.join(f'<button data-bulk="{i}">{t} ↓</button>' for i,t in enumerate(['40 design kits','40 manuals','20 single-sided kits','20 double-sided kits','Instructor worksheets and rubric']))}</div><p role="status" class="delivery"></p>''')}
