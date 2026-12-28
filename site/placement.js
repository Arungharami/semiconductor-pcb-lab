// Read the PCB entry from a catalog ZIP using its central directory.
// The source archives are the site's own small, single-board KiCad packages.
async function readBoardFile(buffer, suffix=".kicad_pcb", binary=false) {
  const view = new DataView(buffer);
  const uint16 = offset => view.getUint16(offset, true);
  const uint32 = offset => view.getUint32(offset, true);
  const decoder = new TextDecoder();
  let end = buffer.byteLength - 22;
  while (end >= 0 && uint32(end) !== 0x06054b50) end--;
  if (end < 0) throw new Error("Missing archive directory");
  let position = uint32(end + 16);
  for (let index = 0; index < uint16(end + 10); index++) {
    if (uint32(position) !== 0x02014b50) throw new Error("Invalid archive entry");
    const nameLength = uint16(position + 28);
    const name = decoder.decode(buffer.slice(position + 46, position + 46 + nameLength));
    if (name.endsWith(suffix)) {
      const local = uint32(position + 42);
      const start = local + 30 + uint16(local + 26) + uint16(local + 28);
      const data = buffer.slice(start, start + uint32(position + 20));
      const method = uint16(position + 10);
      if (method === 0) return binary ? data : decoder.decode(data);
      if (method !== 8) throw new Error("Unsupported ZIP compression");
      const raw = new Blob([data]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
      return binary ? new Response(raw).arrayBuffer() : new Response(raw).text();
    }
    position += 46 + nameLength + uint16(position + 30) + uint16(position + 32);
  }
  throw new Error("Board entry missing");
}

// KiCad 10 writes each top-level footprint or segment at one tab of indentation.
// Change only the footprint anchor. Its pads and drawings are relative to that point.
function makeDraft(source, offsets) {
  const found = new Set();
  const output = source.replace(/^\t\((footprint|segment)\b[\s\S]*?^\t\)\r?$/gm, (block, type) => {
    if (type === "segment") return "";
    const ref = block.match(/\(property "Reference" "([^"]+)"/)?.[1];
    if (!offsets.has(ref)) return block;
    const [dx,dy,turns=0]=offsets.get(ref);
    // Pad angles are absolute in a KiCad board. Positions remain footprint-local.
    const angle=a=>(((Number(a||0)+90*turns+540)%360)-180);
    return block.replace(/^\t\t\(at ([-.\d]+) ([-.\d]+)(?: ([-.\d]+))?\)/m, (_, x,y,a) => {
      found.add(ref);
      return "\t\t(at " + (+x + dx).toFixed(5) + " " + (+y + dy).toFixed(5)+" "+angle(a)+")";
    }).replace(/(\(pad "[^"]+" [^\n]*\n\s*\(at [-.\d]+ [-.\d]+)(?: ([-.\d]+))?\)/g,
      (_,prefix,a)=>prefix+" "+angle(a)+")");
  });
  if (found.size !== offsets.size || /^\t\((segment|via|arc)\b/m.test(output)) {
    throw new Error("Unsupported board geometry");
  }
  return output;
}

// Only called for the supplied numbered R/C timing networks.
function replaceValues(source,values){
  for(const [ref,value] of Object.entries(values)){
    if(!/^[RC]\d+$/.test(ref)||!/^\d+(?:\.\d+)?(?:k|uF|nF)(?: nonpolar)?$/.test(value))throw Error('Unsupported value');
    const refTag='(property "Reference" "'+ref+'"';
    const start=source.indexOf(refTag);
    if(start<0||start!==source.lastIndexOf(refTag))throw Error('Ambiguous reference');
    const end=source.indexOf('(property "Value" "',start);
    if(end<start||end-start>1200)throw Error('Unexpected property order');
    source=source.slice(0,end)+source.slice(end).replace(/^\(property "Value" "[^"]*"/,'(property "Value" "'+value+'"');
  }
  return source;
}
async function parameterFiles(buffer,slug,values,moves){
  const files=[],encode=new TextEncoder();
  for(const suffix of ['.kicad_pro','.kicad_sch','.kicad_pcb','lesson.kicad_sym','sym-lib-table','fp-lib-table']){
    let body=await readBoardFile(buffer,suffix);
    if(suffix==='.kicad_pcb')body=makeDraft(body,moves);
    if(['.kicad_sch','.kicad_pcb'].includes(suffix)){
      body=replaceValues(body,values).replace(/\(rev "2.0"\)/g,'(rev "DRAFT")');
    }
    files.push([suffix.startsWith('.')?slug+suffix:suffix,encode.encode(body)]);
  }
  return files;
}
