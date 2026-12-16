// Read the PCB entry from a catalog ZIP using its central directory.
// The source archives are the site's own small, single-board KiCad packages.
async function readBoardFile(buffer) {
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
    if (name.endsWith(".kicad_pcb")) {
      const local = uint32(position + 42);
      const start = local + 30 + uint16(local + 26) + uint16(local + 28);
      const data = buffer.slice(start, start + uint32(position + 20));
      const method = uint16(position + 10);
      if (method === 0) return decoder.decode(data);
      if (method !== 8) throw new Error("Unsupported ZIP compression");
      const raw = new Blob([data]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
      return new Response(raw).text();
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
    const [dx, dy] = offsets.get(ref);
    return block.replace(/^\t\t\(at ([-.\d]+) ([-.\d]+)/m, (_, x, y) => {
      found.add(ref);
      return "\t\t(at " + (+x + dx).toFixed(5) + " " + (+y + dy).toFixed(5);
    });
  });
  if (found.size !== offsets.size || /^\t\((segment|via|arc)\b/m.test(output)) {
    throw new Error("Unsupported board geometry");
  }
  return output;
}
