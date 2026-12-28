const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const ctx=vm.createContext({structuredClone,DecompressionStream,TextDecoder,TextEncoder,Blob,Response});
for(const name of ['placement','studio'])vm.runInContext(fs.readFileSync('site/'+name+'.js','utf8'),ctx);
(async()=>{
for(const b of JSON.parse(fs.readFileSync('site/labs.json'))){
 const kit=fs.readFileSync('site'+b.kit),data=JSON.parse(fs.readFileSync('site/board-data/'+b.slug+'.json'));
 const buffer=kit.buffer.slice(kit.byteOffset,kit.byteOffset+kit.length);
 const html=fs.readFileSync('site/boards/'+b.slug+'.html','utf8');
 for(const item of html.split('id="entry">')[1].split('</select>')[0].matchAll(/value="([^"]+)"/g)){
   assert((await ctx.readBoardFile(buffer,item[1],true)).byteLength>0,b.slug+' '+item[1]);
 }
 const source=await ctx.readBoardFile(buffer);
 if([9,10,26].includes(b.number)){
   const folder=process.argv[2]+"/"+b.slug;fs.mkdirSync(folder,{recursive:true});
   const files=await ctx.parameterFiles(buffer,b.slug,b.number===26?{R1:"12k",R2:"72k",C1:"20uF"}:{R1:"4.7k",C1:"47nF"},new Map());
   for(const [name,body] of files)fs.writeFileSync(folder+"/"+name,body);
 }
 const moves=new Map(data.parts.map(p=>[p.ref,[.5,1,1]]));
 const draft=ctx.makeDraft(source,moves);
 assert(!draft.includes('(segment\n'));
 const base=process.argv[2]+'/'+b.slug;
 fs.writeFileSync(base+'.kicad_pcb',draft);
 fs.writeFileSync(base+'.json',JSON.stringify(data.parts.map(p=>ctx.placed(p,.5,1,1))));
}
})().catch(e=>{console.error(e);process.exitCode=1});
