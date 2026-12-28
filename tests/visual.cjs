const { chromium }=require('playwright');
const fs=require('node:fs'),assert=require('node:assert/strict');
const base=process.env.SITE||'http://127.0.0.1:8070';
const old=process.env.BEFORE||'http://127.0.0.1:8071';
const out=process.env.SHOTS||'screenshots';
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({executablePath:fs.existsSync('/usr/bin/google-chrome')?'/usr/bin/google-chrome':undefined,args:['--enable-unsafe-swiftshader']});
 try{
 const tab=await browser.newPage({viewport:{width:1440,height:900}});
 tab.setDefaultTimeout(7000);
 const errors=[];
 const shot=name=>tab.screenshot({path:out+'/'+name+'.png'});
 const open=async path=>{
   const response=await tab.goto(base+path,{waitUntil:'load'});
   assert(response.ok(),path);
   if(path.startsWith('/boards/'))await tab.waitForSelector('#reading');
   const width=await tab.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);
   if(width[0]>width[1]+1)errors.push('overflow '+path+' '+width);
 };
 if(process.env.BEFORE!=='skip'){await tab.goto(old);await shot('before');}
 tab.on('pageerror',e=>{console.error(e);errors.push(e.message);});
 tab.on('console',m=>{if(m.type()==='error')errors.push(m.text()+' '+m.location().url);});
 tab.on('response',r=>{if(r.status()>=400)errors.push(r.url());});
 const boards=JSON.parse(fs.readFileSync('site/labs.json'));
 const url=b=>'/boards/'+b.slug+'.html';
 for(const [width,height] of [[360,800],[390,844],[768,1024],[1366,768],[1440,900],[1920,1080]]){
   await tab.setViewportSize({width,height});
   await open('/');await tab.waitForSelector('#demoPart option',{state:'attached'});
   await shot('home-'+width);
   await tab.click('#theme');
   await tab.fill('#board-search','NE555');assert.equal(await tab.locator('.card:visible').count(),1);
   await open(url(boards[0])+'#studio');await shot('studio-'+width);
   await tab.click('[data-layer=model]');
   if(width===1440){await shot('model');await tab.click('[data-layer=schematic]');await tab.waitForSelector('.circuit-art img');await shot('schematic');}
   await tab.click('[data-layer=edit]');
   await tab.focus('.pcb-stage>canvas');await tab.keyboard.press('ArrowLeft');
   await tab.click('#theme');
   console.log('Viewport',width,'errors',errors.slice(0,3));
 }
 await tab.setViewportSize({width:1440,height:900});
 for(const f of ['about','compare','learn','components','downloads','progress','workflow','transistor-switch'])await open('/'+f+'.html');
 for(const b of boards){
   await open(url(b));
   await tab.waitForSelector('.circuit-art img',{state:'attached'});
   await tab.evaluate(async()=>{
     const img=document.querySelector('.circuit-art img');
     await img.decode();
     const cv=document.createElement('canvas');cv.width=512;cv.height=400;
     const ctx=cv.getContext('2d');
     ctx.drawImage(img,0,0,512,400);
     const pixels=ctx.getImageData(0,0,512,400).data;
     let ink=0;for(let i=3;i<pixels.length;i+=4)if(pixels[i]>0)ink++;
     if(ink<300)throw Error('Empty circuit '+location.pathname+' '+ink);
     if(document.querySelectorAll('.circuit-art button').length!==document.querySelectorAll('#bom tbody tr').length)throw Error('Missing schematic target');

     for(const btn of document.querySelectorAll('[data-layer]')) btn.click();
     for(const btn of document.querySelectorAll('[data-open]')) btn.click();
     for(const btn of document.querySelectorAll('#tree button')) btn.click();
     document.querySelector('[data-layer=assembly]').click();
     for(const url of [document.querySelector('#project-zip').href,document.querySelector('a[href$=".pdf"]').href]){
       const response=await fetch(url);
       const bytes=new Uint8Array(await response.arrayBuffer());
       if(!response.ok||bytes.length<1000||![37,80].includes(bytes[0]))throw Error('Invalid file '+url);
     }
   });
   if([1,2,5,9,10,26,39].includes(b.number)){
      await tab.locator('#model input').first().evaluate(el=>{if(el.type==='checkbox')el.click();else el.stepUp();el.dispatchEvent(new Event('input',{bubbles:true}));});
      assert(!/NaN|undefined/.test(await tab.innerText('#response')));
   }
   if([9,10,26].includes(b.number)){
     const [draft]=await Promise.all([tab.waitForEvent('download'),tab.click('#model button')]);assert.equal(await draft.failure(),null);
   }
   if(b.number===26){await tab.goto(base+url(b)+'#bench');await shot('timer');await tab.click('[data-layer=schematic]');await tab.locator('#studio').evaluate(el=>el.scrollIntoView());await shot('timer-circuit');}
 }
 await open(url(boards[0]));
 await tab.click('[data-layer=edit]');await tab.selectOption('#pcb-part','R1');
 for(const move of await tab.locator('[data-move]').all()){
   await move.click();if(await tab.isEnabled('#undo'))break;
 }
 await tab.click('#undo');await tab.click('#redo');await tab.click('#saveRev');
 await tab.reload();await tab.click('[data-layer=edit]');await tab.selectOption('#revs','0');
 assert(await tab.isEnabled('#export'));
 for(const btn of ['#export','[data-kit]','#record']){
   const [file]=await Promise.all([tab.waitForEvent('download'),tab.click(btn)]);assert.equal(await file.failure(),null);
 }
 await tab.click('[data-checklist] li:first-child input');await tab.fill('textarea:first-of-type >> nth=0','review pending');await tab.reload();await tab.waitForSelector('#reading');
 assert.equal(await tab.inputValue('textarea:first-of-type >> nth=0'),'review pending');
 assert(await tab.isChecked('[data-checklist] li:first-child input'));
 await tab.goto(base+url(boards[25])+'#fabricate');await shot('manufacturing');
 await open('/downloads.html');
 for(const button of await tab.locator('[data-bulk]').all()){
   const [file]=await Promise.all([tab.waitForEvent('download',{timeout:90000}),button.click()]);assert.equal(await file.failure(),null);
 }
 console.log('Tested 40 projects and all collections. Errors',errors.slice(0,12));assert.equal(errors.length,0);
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
