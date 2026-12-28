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
  diagram.append('Pin schematic · Select a label to follow the net. ');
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
