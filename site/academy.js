"use strict";
function saveLabFile(name,bytes) {
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([bytes]));
  a.download=name;
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
// Store-only ZIP for collections of already compressed PDF and ZIP files.
function collection(items) {
  const body=[], directory=[], encode=new TextEncoder();
  const u16=x=>[x&255,x>>>8&255], u32=x=>[...u16(x),...u16(x>>>16)];
  let offset=0, size=0;
  for(const [path,buffer] of items){
    const name=encode.encode(path), data=new Uint8Array(buffer);
    let crc=-1;
    for(const b of data){
      crc^=b;
      for(let j=0;j<8;j++) crc=crc>>>1^(crc&1?0xedb88320:0);
    }
    const header=[20,0,0,8,0,0,0,0,33,0,...u32(~crc),...u32(data.length),...u32(data.length),...u16(name.length),0,0];
    const entry=new Uint8Array([80,75,3,4,...header,...name]);
    const info=new Uint8Array([80,75,1,2,20,0,...header,...Array(10).fill(0),...u32(offset),...name]);
    body.push(entry,data); directory.push(info);
    offset+=entry.length+data.length; size+=info.length;
  }
  return new Blob([...body,...directory,new Uint8Array([80,75,5,6,0,0,0,0,...u16(items.length),...u16(items.length),...u32(size),...u32(offset),0,0])]);
}
function labRead(key,fallback){
  try { return JSON.parse(localStorage.getItem(key))??fallback; } catch {return fallback;}
}
(async()=>{
  const $=s=>document.querySelector(s);
  document.documentElement.classList.toggle('night',labRead('pcb:theme',false));
  $('#theme').onclick=()=>{
    const dark=document.documentElement.classList.toggle('night');
    try{localStorage.setItem('pcb:theme',JSON.stringify(dark));}catch{}
  };
  const menu=$('.menu');
  document.addEventListener('click',e=>{if(!menu.contains(e.target)||e.target.closest('a'))menu.open=false;});
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&menu.open){menu.open=false;menu.querySelector('summary').focus();}});
  if($('#partFilter')) $('#partFilter').oninput=e=>{
    for(const row of document.querySelectorAll('#components details')) row.hidden=!row.textContent.toLowerCase().includes(e.target.value.toLowerCase());
  };
  if($('#changeBoard')){
    $('#changeBoard').value=$('[data-pcb]').dataset.pcb;
    $('#changeBoard').onchange=e=>location.assign('/boards/'+e.target.value+'.html'+(location.hash||'#studio'));
  }
  if($('#pickKit')) $('#pickKit').onchange=e=>$('#goKit').href='/boards/'+e.target.value+'.html#files';
  const get=async url=>{
    const r=await fetch(url);
    if(!r.ok) throw Error(url);
    return r.arrayBuffer();
  };
  if($('[data-kit]')) $('[data-kit]').onclick=async e=>{
    const name=$('#entry').value, status=$('.delivery');
    status.textContent='Opening project…';
    try{
      const file=await readBoardFile(await get(e.target.dataset.kit),name,true);
      saveLabFile(name.startsWith('.')?$('[data-pcb]').dataset.pcb+name:name.split('/').pop(),file);
      status.textContent='Prepared '+name;
    }catch{status.textContent='Use the complete ZIP to extract this file. Individual downloads require a browser with raw deflate support.';}
  };
  if(!$('.compare,#entries,[data-bulk]'))return;
  const labs=await (await fetch('/labs.json')).json();
  for(const button of document.querySelectorAll('[data-bulk]')) button.onclick=async()=>{
    const type=Number(button.dataset.bulk), items=[], status=$('.delivery');
    const list=labs.filter(b=>type===2?b.layers===1:type===3?b.layers===2:true);
    const buttons=document.querySelectorAll('[data-bulk]');
    buttons.forEach(b=>b.disabled=true);
    try{
      if(type===4){
        const rubric=new DOMParser().parseFromString(await (await fetch('/learn.html')).text(),'text/html');
        items.push(['Assessment.txt',new TextEncoder().encode([rubric.querySelector('footer').textContent,rubric.querySelector('#rubric+p').textContent,...[...rubric.querySelectorAll('ol li')].map(l=>l.textContent)].join('\n'))]);
      }
      for(const [i,b] of list.entries()){
        status.textContent='Preparing '+(i+1)+' / '+list.length+' · '+b.title;
        const data=await get(type===1?'/downloads/boards/'+b.slug+'.pdf':b.kit);
        if(type===4){
          for(const file of ['sheets/Checklist.pdf','sheets/Testing.pdf','Workflow.txt','Parity.txt'])
            items.push([b.slug+'/'+file,await readBoardFile(data,file,true)]);
        }else items.push([b.slug+(type===1?'.pdf':'.zip'),data]);
      }
      saveLabFile(['designs','manuals','single-sided','double-sided','instructor'][type]+'.zip',collection(items));
      status.textContent='Archive ready · '+items.length+' files';
    }catch{status.textContent='Collection failed. Retry on a stable connection or use individual kits.';}
    finally{buttons.forEach(b=>b.disabled=false);}
  };
  document.querySelectorAll('.compare').forEach((sel,i)=>{
    sel.selectedIndex=i;
    sel.onchange=()=>{
      const b=labs.find(x=>x.slug===sel.value);
      const node=sel.nextElementSibling;
      node.replaceChildren();
      const image=new Image();
      image.src='/previews/'+b.slug+'.svg';image.alt=b.title;node.append(image);
      for(const line of [b.goal,b.level+' · '+b.layers+' copper layer(s)',b.dimensions+' · '+b.holes+' holes · '+b.count+' parts',b.input,b.test]){
        const p=document.createElement('p');p.textContent=line;node.append(p);
      }
      const a=document.createElement('a');a.href='/boards/'+b.slug+'.html';a.textContent='Open '+b.title+' →';node.append(a);
    };
    sel.onchange();
  });
  if(!$('#entries'))return;
  const keys=labs.flatMap(b=>['notes','steps','drafts','quiz'].map(t=>'pcb:'+t+':'+b.slug));
  const progress=()=>{
    $('#entries').replaceChildren();
    let complete=0;
    for(const b of labs){
      const n=labRead('pcb:steps:'+b.slug,[]).filter(Boolean).length;
      if(n===16)complete++;
      const row=document.createElement('a');
      row.href='/boards/'+b.slug+'.html#report';
      row.textContent=b.title+' · '+n+'/16 stages · '+labRead('pcb:drafts:'+b.slug,[]).length+' revisions · '+labRead('pcb:quiz:'+b.slug,0)+'/2 questions';
      $('#entries').append(row);
    }
    $('#entries').prepend(complete+' of 40 project checklists complete');
  };
  progress();
  $('#backup').onclick=()=>saveLabFile('pcb-progress.json',JSON.stringify({version:2,records:Object.fromEntries(keys.map(k=>[k,labRead(k,null)]).filter(x=>x[1]!==null))}));
  $('#restore').onchange=async e=>{
    try{
      const file=e.target.files[0];
      if(file.size>4e6)throw Error();
      const data=JSON.parse(await file.text());
      if(data.version!==2||!data.records)throw Error();
      const pairs=Object.entries(data.records);
      for(const [k,v] of pairs){
        if(!keys.includes(k))throw Error();
        const kind=k.split(':')[1];
        if(kind==='steps'&&(!Array.isArray(v)||v.length!==16||v.some(x=>typeof x!=='boolean')))throw Error();
        if(kind==='notes'&&(!v||typeof v!=='object'||Object.values(v).some(x=>typeof x!=='string')))throw Error();
        if(kind==='quiz'&&![0,1,2].includes(v))throw Error();
        if(kind==='drafts'&&(!Array.isArray(v)||v.some(a=>!Array.isArray(a)||a.some(p=>!Array.isArray(p)||typeof p[0]!=='string'||!Array.isArray(p[1])||![2,3].includes(p[1].length)||!p[1].every(Number.isFinite)))))throw Error();
      }
      if(!confirm('Replace matching project records from this backup?'))return;
      for(const [k,v] of pairs)localStorage.setItem(k,JSON.stringify(v));
      progress();$('#restoreStatus').textContent='Imported '+pairs.length+' records.';
    }catch{$('#restoreStatus').textContent='Cannot import this backup. Check the version and available storage.';}
  };
})().catch(console.error);
