/* Analytical teaching models. Never write predictions into a physical reading. */
function initBench(data){
  const $=s=>document.querySelector(s);
  const slug=viewer.dataset.pcb, number=+$('#bench').dataset.number;
  const model=$('#model'), meter=$('#meter');
  const field=(title,id,v,min,max,step=1)=>'<label>'+title+' <input id="'+id+'" type="number" min="'+min+'" max="'+max+'" step="'+step+'" value="'+v+'"></label>';
  const toggle=(id,title)=>'<label><input type="checkbox" id="'+id+'"> '+title+'</label>';
  const get=id=>+$('#'+id).value;
  const pins=data.parts.flatMap(p=>p.pads.map(pin=>({id:p.ref+'.'+pin.pin,net:pin.net,ref:p.ref})));
  const models=[1,2,5,9,10,26,39];
  const rc=number===9||number===10;
  let controls='',nodes={},freq,duty;
  if(number===1)controls=toggle('shunt','Close J2 enable shunt')+'<button data-ref="Q1" data-signal="BASE">Base</button><button data-ref="Q1" data-signal="COL">Collector</button><button data-ref="Q1" data-signal="GND">Emitter</button>';
  if([2,5].includes(number))controls=field('DC supply · V','supply',5,0,5,.1)+field('Current limit · mA','limit',10,.1,20,.1);
  if(rc)controls=field('R1 · kΩ','res',number===9?10:100,.1,1000,.1)+field('C1 · nF','cap',number===9?1000:100,1,10000)+field('Sine generator · Hz','hz',16,.1,100000,.1);
  if(number===26)controls=field('R1 · kΩ','ra',10,1,1000)+field('R2 · kΩ','rb',68,1,1000)+field('C1 · µF','cap',10,.1,1000,.1);
  if(number===39)controls=toggle('inputA','A high')+toggle('inputB','B high');
  model.innerHTML='<h3>'+(models.includes(number)?'Calculated response · idealized':'Guided measurement')+'</h3><div class="actions">'+controls+'</div><output id="response" aria-live="polite"></output><div id="waves"></div>';
  meter.innerHTML='<h3>Multimeter and probes</h3><div class="actions"><label>Red probe <select id="red"></select></label><label>Black probe <select id="black"></select></label><label>Mode <select id="mode"><option>Continuity</option><option>Resistance</option><option>DC voltage</option><option>Frequency</option><option>Duty cycle</option><option>Logic state</option></select></label><button id="follow">Trace red probe ↑</button></div><output id="reading" aria-live="polite"></output><p>Continuity checks compare intended copper nets on a bare, unpowered PCB. A fabricated board still needs an independent meter check.</p>';
  for(const s of [$('#red'),$('#black')])for(const p of pins)s.add(new Option(p.id+' · '+(p.net||'NC'),p.id));
  const find=net=>pins.find(p=>p.net===net)?.id;
  $('#black').value=find('GND')||pins[1].id;
  $('#red').value=find('OUT')||find('COL')||find('Y')||find('REF')||pins[0].id;
  $('#follow').onclick=()=>{const p=pins[$('#red').selectedIndex];selectPart(p.ref,p.net);useLayer('assembly');viewer.scrollIntoView();};
  function read(){
    const a=pins[$('#red').selectedIndex].net,b=pins[$('#black').selectedIndex].net,mode=$('#mode').value;
    let result='Guided only · Use the test instructions above. This pair has no numeric model in this mode.';
    if(mode==='Continuity'&&a&&b)result=a===b?'Same net · expect continuity.':'Different copper nets · expect isolation before assembly.';
    if(mode==='Resistance'&&a&&b){
      if(a===b)result='Ideal copper · 0 Ω. Physical resistance includes contacts and leads.';
      else {
        const r=data.parts.find(p=>/^R\d/.test(p.ref)&&p.pads.some(q=>q.net===a)&&p.pads.some(q=>q.net===b));
        if(r)result='Isolated '+r.ref+' nominal · '+r.value+' Ω. Other in-circuit paths may change a reading.';
      }
    }
    if(mode==='DC voltage'&&Number.isFinite(nodes[a])&&Number.isFinite(nodes[b]))result='Calculated · '+(nodes[a]-nodes[b]).toFixed(3)+' V';
    if(b==='GND'&&(a==='OUT'||(rc&&a==='IN'))&&freq&&mode==='Frequency')result='Calculated · '+freq.toPrecision(4)+' Hz';
    if(b==='GND'&&a==='OUT'&&duty&&mode==='Duty cycle')result='Calculated · '+(100*duty).toFixed(2)+'%';
    if(mode==='Logic state'&&number===39&&['A','B','Y'].includes(a)&&b==='GND')result='Ideal state · '+(nodes[a]?'HIGH':'LOW');
    $('#reading').textContent=result;
  }
  meter.onchange=read;
  function plot(label,functions){
    const caption=document.createElement('p');caption.textContent=label;$('#waves').append(caption);
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox','0 0 540 144');svg.setAttribute('aria-label',label);svg.setAttribute('role','img');
    functions.forEach((fn,i)=>{
      const points=Array.from({length:521},(_,j)=>[10+j,132-120*fn(j/520)].join(',')).join(' ');
      const line=document.createElementNS(svg.namespaceURI,'polyline');
      line.setAttribute('points',points);line.setAttribute('stroke',['#f7b569','#5bead1','#e1aaff'][i]);
      line.setAttribute('fill','none');line.setAttribute('stroke-width','2.4');svg.append(line);
    });$('#waves').append(svg);
  }
  function calculate(){
    nodes={GND:0};freq=duty=null;$('#waves').replaceChildren();
    const response=$('#response');
    if([...model.querySelectorAll('input[type=number]')].some(i=>!i.value||!i.validity.valid)){
      response.textContent='Enter values within the indicated limits.';read();return;
    }
    let answer='Use the probe selectors to predict bare-board continuity. Record the expected behavior above, then compare it with a supervised test.';
    let on;
    if(number===1){
      on=$('#shunt').checked;
      nodes={GND:0,VCC:5,BASE:on?.7:0,ENABLE:on?5:0};
      if(on)Object.assign(nodes,{COL:.2,LED_A:2.2});
      answer=on?'LED on · Q1 in assumed saturation. R2 supplies about 0.91 mA to the base network. R1 limits LED current to (5 − 2 − 0.2) / 470 = 5.96 mA.':'LED off · Q1 in cutoff. R3 pulls the base to ground. LED current ≈ 0 mA. Collector voltage depends on leakage.';
    }
    if(number===2||number===5){
      const led=number===2,R=led?1000:20000,V=get('supply'),drop=led?2:0;
      const current=Math.min(get('limit')/1000,Math.max(0,(V-drop)/R)),v=Math.min(V,current*R+drop);
      nodes['5V']=v;
      if(led){nodes.LED=Math.min(2,v);on=current>0;}else nodes.REF=v/2;
      answer='Ideal supply · '+v.toFixed(2)+' V delivered, '+(current*1000).toFixed(3)+' mA. '+(led?'Assume a fixed 2 V LED drop.':'Unloaded REF = '+(v/2).toFixed(3)+' V.');
    }
    if(rc){
      const tau=get('res')*get('cap')*1e-6,fc=1/(2*Math.PI*tau),high=number===10;
      freq=get('hz');
      const gain=x=>(high?x:1)/Math.hypot(1,x),g=gain(freq/fc),phase=(high?Math.PI/2:0)-Math.atan(freq/fc);
      answer='τ = '+(1000*tau).toPrecision(4)+' ms · cutoff '+fc.toPrecision(4)+' Hz · amplitude ratio '+g.toFixed(4)+' · phase '+(phase*180/Math.PI).toFixed(1)+'°. Ideal source, unloaded output.';
      plot('Scope · two cycles, normalized AC. Orange input, teal output.',[x=>.5+.45*Math.sin(4*Math.PI*x),x=>.5+.45*g*Math.sin(4*Math.PI*x+phase)]);
      plot('Magnitude · 0 to 1. Frequency increases from 0.01 × cutoff to 100 × cutoff on a log scale.',[x=>gain(10**(4*x-2))]);
    }
    if(number===26){
      const a=get('ra'),b=get('rb'),c=get('cap');
      freq=1000/(Math.LN2*(a+2*b)*c);duty=(a+b)/(a+2*b);nodes['5V']=5;
      answer='Ideal astable · '+freq.toPrecision(4)+' Hz · '+(duty*100).toFixed(2)+'% high. C1 charges through R1 and R2 and discharges through R2 between ⅓ and ⅔ of supply.';
      plot('Two periods · orange logic state, teal C1 voltage as a fraction of supply.',[x=>x*2%1<duty?1:0,x=>{const t=x*2%1;return t<duty?1-2/3*2**(-t/duty):2/3*2**(-(t-duty)/(1-duty));}]);
    }
    if(number===39){
      const a=$('#inputA').checked,b=$('#inputB').checked;on=a&&b;
      nodes={GND:0,'5V':5,A:a?5:0,B:b?5:0,Y:on?5:0};
      answer='Ideal AND · Y = '+Number(on)+'. Truth table AB → Y    00 → 0    01 → 0    10 → 0    11 → 1.';
      plot('Logic analyzer · example sweep through 00, 01, 10, 11. Orange A, teal B, violet Y.',[x=>.7+.24*(x>=.5),x=>.38+.24*(Math.min(3,Math.floor(x*4))%2),x=>.06+.24*(x>=.75)]);
    }
    response.textContent=answer;
    if(on!==undefined)response.className=on?'led on':'led';
    read();
  }
  model.oninput=calculate;calculate();
  if(rc||number===26)parameterExport(number,model);
  const exercise=document.createElement('details');
  exercise.innerHTML='<summary>Virtual breadboard · separate LED exercise</summary><p>Connect 5 V through 1 kΩ to row A and ground to row B. Pick a row for each LED lead. Assume a 2 V forward drop.</p><div class="actions"><label>Anode <select><option>A</option><option>B</option></select></label><label>Cathode <select><option>A</option><option>B</option></select></label><output></output></div>';
  const [plus,minus]=exercise.querySelectorAll('select');
  exercise.onchange=()=>exercise.querySelector('output').textContent=plus.value===minus.value?'Both leads share a row · zero voltage.':plus.value==='A'?'Forward biased · 3 mA calculated.':'Reverse polarity · correct orientation before applying power.';
  exercise.onchange();meter.append(exercise);
  const form=$('#notes'),notesKey='pcb:notes:'+slug,quizKey='pcb:quiz:'+slug;
  const saved=labRead(notesKey,{});
  for(const field of form.querySelectorAll('textarea'))field.value=saved[field.name]||'';
  form.oninput=()=>{
    try{localStorage.setItem(notesKey,JSON.stringify(Object.fromEntries(new FormData(form))));form.querySelector('span').textContent='Saved locally.';}
    catch{form.querySelector('span').textContent='Storage unavailable. Export to keep your work.';}
  };
  const target=data.parts.find(p=>p.ref[0]!=='J')||data.parts[0];
  const quiz=$('#quiz');
  quiz.innerHTML='<h3>Check your understanding</h3><p></p><select aria-label="Identify the component"><option value="">Choose a reference</option></select> <select aria-label="Troubleshoot a short"><option value="">Unexpected short before power-up?</option><option>Increase supply voltage</option><option>Keep power off and inspect for bridges</option></select> <button>Check answers</button><output></output>';
  quiz.querySelector('p').textContent='Find a component with value '+target.value+'. Then choose the safest response to a short.';
  const [ref,action]=quiz.querySelectorAll('select');
  for(const p of data.parts)ref.add(new Option(p.ref));
  quiz.querySelector('button').onclick=()=>{
    const right=data.parts.some(p=>p.ref===ref.value&&p.value===target.value);
    const points=Number(right)+Number(action.selectedIndex===2);
    quiz.querySelector('output').textContent=points+'/2 · '+(right?'Correct component. ':'Review the bill of materials. ')+(action.selectedIndex===2?'Correct fault response.':'Disconnect power before inspecting.');
    try{localStorage.setItem(quizKey,JSON.stringify(points));}catch{}
  };
  $('#record').onclick=()=>{
    const lines=[document.querySelector('footer').innerText,document.querySelector('h1').textContent+' · Rev 2.0',new Date().toISOString(),'Student checklist · self-reported',...[...document.querySelectorAll('[data-checklist] li')].map(row=>(row.querySelector('input').checked?'[x] ':'[ ] ')+row.querySelector('strong').textContent),'Exercise score '+labRead(quizKey,0)+'/2',...Array.from(new FormData(form),([k,v])=>k+'\n'+(v||'Pending'))];
    saveLabFile(slug+'-lab-report.txt',lines.join('\n\n'));
  };
}

function parameterExport(number,root){
  const exportButton=document.createElement('button');
  exportButton.textContent='Download KiCad project with these values ↓';
  const status=document.createElement('p');status.setAttribute('role','status');
  status.textContent='Includes current placement edits. This draft requires footprint review, routing and new rule checks. Original manufacturing files stay separate.';
  root.append(exportButton,status);
  exportButton.onclick=async()=>{
    if(![...root.querySelectorAll('input')].every(el=>el.value&&el.reportValidity())){status.textContent='Check each input before exporting.';return;}
    const value=id=>String(Number(document.getElementById(id).value));
    const values=number===26?{R1:value('ra')+'k',R2:value('rb')+'k',C1:value('cap')+'uF'}:
      {R1:value('res')+'k',C1:value('cap')+'nF'+(number===9?' nonpolar':'')};
    const slug=viewer.dataset.pcb,snapshot=new Map(offsets);
    exportButton.disabled=true;
    try{
      const r=await fetch(document.querySelector('#project-zip').href);
      if(!r.ok)throw Error();
      const files=await parameterFiles(await r.arrayBuffer(),slug,values,snapshot);
      const text=[document.querySelector('footer').innerText,'UNROUTED STUDENT DRAFT',slug,JSON.stringify(values),'Open the .kicad_pro in KiCad 10. Check the new ratings, package fit and schematic. Reroute traces and check ERC, DRC and schematic parity. Generate fresh Gerbers and Excellon for operator review. Do not reuse original CAM.'].join('\n\n');
      files.push(['READ-FIRST.txt',new TextEncoder().encode(text)]);
      saveLabFile(slug+'-unrouted-draft.zip',collection(files));
      status.textContent='Unrouted draft prepared. Read READ-FIRST.txt before editing in KiCad.';
    }catch{status.textContent='Cannot prepare this draft. Use the original kit and edit component values in KiCad.';}
    finally{exportButton.disabled=false;}
  };
}
