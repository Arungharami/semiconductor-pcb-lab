const redoStack=[];
let syncScene;
function placed(source,x,y,turns=0){
  const item=structuredClone(source);
  const [ox,oy]=item.anchor;
  const rotate=([px,py])=>{
    let u=px-ox,v=py-oy;
    for(let i=0;i<turns;i++) [u,v]=[v,-u];
    return [ox+x+u,oy+y+v];
  };
  const [a,b,w,h]=item.box;
  const [l,t]=rotate([a,b]),[r,f]=rotate([a+w,b+h]);
  item.box=[Math.min(l,r),Math.min(t,f),Math.abs(l-r),Math.abs(t-f)];
  for(const pad of item.pads){pad.at=rotate(pad.at);pad.angle+=90*turns;}
  return item;
}
function crossProbe(part){
  for(const node of document.querySelectorAll('[data-guide]'))node.hidden=node.dataset.guide!==selectedPart;
  for(const node of document.querySelectorAll('[data-row],[data-netrow]')){
    const {row,netrow}=node.dataset;
    node.classList.toggle('hot',row===selectedPart||netrow===selectedNet||Boolean(netrow&&part?.pads.some(p=>p.net===netrow)));
  }
  for(const el of document.querySelectorAll('[data-ref],[data-signal]')){
    const {ref,signal}=el.dataset;
    el.setAttribute('aria-pressed',String(signal?signal===selectedNet:ref===selectedPart));
    if(el.parentElement.classList.contains("circuit-art"))el.classList.toggle("connected",Boolean(selectedNet&&board.parts.find(p=>p.ref===ref)?.pads.some(p=>p.net===selectedNet)));
  }
  if(layer==='model'){
    syncScene??=mountBoard(viewer.querySelector('.scene'),original,ref=>selectPart(ref));
    syncScene(selectedPart,selectedNet);
  }
}
function initStudio(nets){
  const $=s=>document.querySelector(s);
  const key='pcb:drafts:'+viewer.dataset.pcb;
  const real=labRead(key,[]);
  const button=(root,label,ref,signal)=>{
    const el=document.createElement('button');el.textContent=label;
    if(ref)el.dataset.ref=ref;
    if(signal)el.dataset.signal=signal;
    root.append(el);return el;
  };
  const tree=$('#tree');
  const groups={J:'Connections',U:'Integrated circuits',Q:'Switching',C:'Capacitors',R:'Resistance',D:'Diodes and indicators'};
  for(const kind of new Set(board.parts.map(p=>p.ref[0]))){
    const h=document.createElement('strong');h.textContent=groups[kind]||kind;tree.append(h);
    for(const p of board.parts.filter(p=>p.ref[0]===kind))button(tree,p.ref+' · '+p.value,p.ref);
  }
  tree.append('Nets');
  for(const net of nets)button(tree,net,'',net);
  $('#findPart').oninput=e=>{
    for(const b of tree.querySelectorAll('button'))b.hidden=!b.textContent.toLowerCase().includes(e.target.value.toLowerCase());
  };
  const diagram=$('#wiring');
  diagram.append('KiCad schematic · Select a label to follow the net. ');
  const pdf=button(diagram,'KiCad schematic PDF ↓');
  pdf.onclick=()=>{$('#entry').value='schematic.pdf';$('[data-kit]').click();};
  for(const p of board.parts){
    const card=document.createElement('div');card.className='symbol';
    button(card,p.ref+' · '+p.value,p.ref);
    for(const pad of p.pads){
      const label=pad.pin+' '+(pad.name===pad.pin?'':pad.name)+' ── '+(pad.net||'NC');
      button(card,label,p.ref,pad.net);
    }
    diagram.append(card);
  }
  electricalDrawing(diagram).catch(console.error);
  fabricationMap(board);
  document.addEventListener('click',e=>{
    const b=e.target.closest('button');
    if(!b)return;
    const {ref,signal,open}=b.dataset;
    if(ref||signal)selectPart(ref||selectedPart,signal||'');
    if(open)useLayer(open);
    if(open||b.closest('#bom'))viewer.scrollIntoView();
  });
  $('#turn').onclick=()=>{
    if(!selectedPart)return editStatus('Choose a footprint first.');
    const prev=offsets.get(selectedPart)||[0,0,0];
    movePart(selectedPart,prev[0],prev[1],((prev[2]||0)+1)%4);
    rememberMove(selectedPart,prev);
  };
  $('#redo').onclick=()=>{
    const last=redoStack.pop(); if(!last)return;
    undoStack.push({ref:last.ref,previous:offsets.get(last.ref)||[0,0,0]});
    if(last.previous.some(Boolean))offsets.set(last.ref,last.previous);else offsets.delete(last.ref);
    applyPlacement();selectPart(last.ref);
  };
  $('#air').onchange=$('#ghost').onchange=render;
  const list=$('#revs');
  const show=()=>list.replaceChildren(new Option('Open saved revision',''),...real.map((r,i)=>new Option('Rev '+(i+1)+' · '+r.length+' changes',String(i))));
  show();
  $('#saveRev').onclick=()=>{
    if(!offsets.size)return editStatus('Make a change first.');
    real.push([...offsets]);
    try{localStorage.setItem(key,JSON.stringify(real));show();editStatus('Saved revision '+real.length+' locally.');}
    catch{real.pop();editStatus('Browser storage unavailable. Download a draft instead.');}
  };
  list.onchange=()=>{
    if(list.value==='')return;
    const saved=real[+list.value];
    if(!saved.every(([ref,[x,y,t=0]])=>original.parts.some(p=>p.ref===ref)&&Math.abs(x)<board.size[0]&&Math.abs(y)<board.size[1]&&[0,1,2,3].includes(t)))return editStatus('Incompatible project backup.');
    offsets.clear();undoStack.length=redoStack.length=0;
    for(const [ref,v] of saved)offsets.set(ref,v);
    applyPlacement();list.value='';
  };
  canvas.tabIndex=0;
  canvas.onkeydown=e=>{
    if(layer!=='edit')return;
    const i=['ArrowLeft','ArrowUp','ArrowDown','ArrowRight'].indexOf(e.key);
    if(i>=0){e.preventDefault();viewer.querySelectorAll('[data-move]')[i].click();}
  };
  const ruler=document.createElement('details');
  ruler.innerHTML='<summary>Measure pad spacing</summary><select aria-label="Start pad"></select><select aria-label="End pad"></select><output></output>';
  const [a,b]=ruler.querySelectorAll('select');
  for(const p of board.parts)for(const pin of p.pads)for(const menu of [a,b])menu.add(new Option(p.ref+'.'+pin.pin));
  b.selectedIndex=1;
  ruler.ontoggle=a.onchange=b.onchange=()=>{
    const pins=board.parts.flatMap(p=>p.pads);
    const [x,y]=pins[a.selectedIndex].at,[u,v]=pins[b.selectedIndex].at;
    ruler.querySelector('output').textContent=Math.hypot(x-u,y-v).toFixed(2)+' mm center to center';
  };
  inspector.append(ruler);
  viewer.addEventListener('click',()=>{if(ruler.open)ruler.ontoggle();});
  canvas.addEventListener('lostpointercapture',()=>{if(ruler.open)ruler.ontoggle();});
}

async function electricalDrawing(root){
  const slug=viewer.dataset.pcb;
  const response=await fetch('/targets.json');
  if(!response.ok)return;
  const areas=(await response.json())[slug];
  const scroll=document.createElement('div');
  scroll.id='drawing-scroll';
  const zoomButton=document.createElement('button');
  zoomButton.textContent='Enlarge drawing';
  zoomButton.onclick=()=>zoomButton.textContent=scroll.classList.toggle('large')?'Fit drawing':'Enlarge drawing';
  const art=document.createElement('div');
  art.className='circuit-art';
  const img=new Image();
  img.fetchPriority='low';img.alt='Electrical schematic exported from KiCad. Select parts by reference below.';
  img.src='/circuits/'+slug+'.svg';art.append(img);
  await img.decode();
  art.style.setProperty("--ratio",String(img.naturalWidth/img.naturalHeight));
  for(const [ref,[x,y,w,h]] of Object.entries(areas)){
    const b=document.createElement('button');b.dataset.ref=ref;
    b.setAttribute('aria-label','Inspect schematic symbol '+ref);
    Object.assign(b.style,{left:x+'%',top:y+'%',width:w+'%',height:h+'%'});
    art.append(b);
  }
  scroll.append(art);
  root.insertBefore(zoomButton,root.querySelector('.symbol'));
  root.insertBefore(scroll,root.querySelector('.symbol'));
  crossProbe(board.parts.find(p=>p.ref===selectedPart));
}
function fabricationMap(data){
  const panel=document.querySelector('.fab-grid .panel');
  const map=document.createElement('div');map.id='cam-map';
  panel.querySelector('.fab-size').after(map);
  const [w,h]=data.size;
  function show(mode){
    const flip=mode==='back', drill=mode==='drills';
    const side=s=>s===mode||mode==='overlay';
    let svg='<svg role="img" aria-label="Copper and hole alignment preview" viewBox="-1 -1 '+(w+2)+' '+(h+2)+'"><g transform="'+(flip?'translate('+w+' 0) scale(-1 1)':'translate(0 0)')+'"><rect width="'+w+'" height="'+h+'" fill="#122c39" stroke="#8eb4c4" stroke-width=".16"/>';
    for(const [x,y,a,b,t,s] of data.tracks)if(side(s)){
      svg+='<path d="M'+x+' '+y+' L'+a+' '+b+'" stroke="'+(s==='back'?'#f4af76':'#72e7cb')+'" stroke-width="'+t+'" stroke-linecap="round"/>';
    }
    for(const part of data.parts)for(const pad of part.pads){
      const [x,y]=pad.at;
      const circle=(r,c)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'"/>';
      if(!drill&&pad.layers.some(side))svg+=circle(Math.min(...pad.size)/2,pad.net?'#f9d29a':'#ff7b97');
      if(pad.hole[0])svg+=circle(pad.hole[0]/2,drill?'#87e3d8':'#04101d');
    }
    map.innerHTML=svg+'</g></svg><small>'+({back:'Mirrored bottom face',front:'Front copper',drills:'Drill centers from above',overlay:'Top view · teal front / copper bottom'})[mode]+' · Illustrative</small>';
  }
  show('overlay');
  for(const b of panel.querySelectorAll('[data-open]')){
    b.addEventListener('click',e=>{
      e.stopPropagation();
      show(b.dataset.open);
      for(const option of panel.querySelectorAll('[data-open]'))option.setAttribute('aria-pressed',String(b===option));
    });
  }
  const full=document.createElement('button');full.textContent='Inspect in studio ↑';full.dataset.open='overlay';
  panel.append(full);
}

function pinPurpose(part,pad){
  const label=pad.name;
  const roles={
    GND:'Return and voltage reference.',VSS:'Negative supply or return.',VCC:'Positive supply. Confirm polarity and bypass connections.',VDD:'Positive supply. Check the bypass capacitor.',
    TRIG:'The timer sets its output when this input falls below the lower threshold.',
    THRES:'The upper threshold ends the charging interval.',CTRL:'Sets the internal threshold reference. C2 filters this pin.',
    DISCH:'Internal transistor pulls the discharge node low during the off interval.',
    RESET:'Active low. Keep high for normal timing.',OUT:'Driven output. Observe with a high-impedance probe.',
    K:'Cathode. Match the marked end or LED flat side.',A:'Anode. Check forward polarity.',
    B:'Base. Input current controls conduction.',C:'Collector. Carries the switched load current.',E:'Emitter. Returns current to the reference.',
    S:'Source. Verify the transistor terminal order.',D:'Drain. Connects to the switched load.',G:'Gate. Voltage relative to the source controls conduction.'
  };
  if(!pad.net)return 'Unused pin. Keep this pad isolated as drawn.';
  if(/^U/.test(part.ref)){
    if(roles[label])return roles[label];
    if(/^IN/.test(label))return (label.endsWith('-')?'Inverting':'Non-inverting')+' input. Check the signal against the allowed input range.';
    if(/^OUT|^\dY/.test(label))return 'Signal output. Compare against the expected input state.';
    if(/^\d[AB]/.test(label))return 'Logic input. Confirm a defined high or low voltage.';
  }
  if(/^Q/.test(part.ref)&&roles[label])return roles[label];
  if(/^D/.test(part.ref)&&['A','K'].includes(label))return roles[label];
  if(/^C/.test(part.ref)&&['+','-'].includes(label))return label==='+'?'Positive capacitor terminal.':'Negative capacitor terminal.';
  if(pad.net==='GND')return roles.GND;
  if(/^J/.test(part.ref))return 'External connection. Check cable order against the numbered contact.';
  return 'Follow '+pad.net+' to the other highlighted pads. Check continuity to the same net with power removed.';
}
