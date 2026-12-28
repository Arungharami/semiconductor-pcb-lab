const viewer = document.querySelector("[data-pcb]");
const canvas = viewer.querySelector(".pcb-stage > canvas");
const context = canvas.getContext("2d");
const partPicker = viewer.querySelector("#pcb-part");
const netPicker = viewer.querySelector("#pcb-net");
const partTitle = viewer.querySelector("#pcb-part-title");
const partRole = viewer.querySelector("#pcb-part-role");
const footprint = viewer.querySelector("#pcb-footprint");
const pinRows = viewer.querySelector("#pcb-pins");
const traceSummary = viewer.querySelector("#pcb-trace");
const readout = viewer.querySelector("#pcb-status");
const controls = viewer.querySelector("#pcb-controls");
const layerButtons = [...viewer.querySelectorAll("[data-layer]")];
const colors = {front: "#72e7cb", back: "#f4af76", selected: "#fff5ab"};
let board, transform, sizeObserver;
let layer = "assembly";
let zoom = 1;
let selectedPart = "";
let selectedNet = "";

const offsets = new Map();
const undoStack = [];
const message = viewer.querySelector("#edit-message");
const download = viewer.querySelector("#export");
const undo = viewer.querySelector("#undo");
const reset = viewer.querySelector("#reset");
const illustration = viewer.querySelector(".board-art");
const inspector = viewer.querySelector(".pcb-inspector");
let original;
let drag;
let exporting = false;

function editStatus(note) {
  viewer.querySelector("#redo").disabled=!redoStack.length;
  undo.disabled = !undoStack.length;
  reset.disabled = !offsets.size;
  download.disabled = !offsets.size || exporting;
  message.textContent = note || (offsets.size
    ? offsets.size + (offsets.size === 1 ? " part moved" : " parts moved") + " · Routing required"
    : "Select a footprint to move it.");
}

function applyPlacement() {
  board = layer === "edit" ? structuredClone(original) : original;
  if (layer === "edit") {
    board.parts=original.parts.map(p=>placed(p,...(offsets.get(p.ref)||[0,0])));
    editStatus();
  }
  render();
}

function movePart(ref, x, y, turns=offsets.get(ref)?.[2]||0) {
  const source = original.parts.find(item => item.ref === ref);
  if (!source) return editStatus("Choose a component first.");
  const [ox,oy,w,h] = placed(source,0,0,turns).box;
  const left = ox + x;
  const top = oy + y;
  if (left < 0 || top < 0 || left+w > board.size[0] || top+h > board.size[1]) {
    return editStatus("Keep the entire footprint inside the outline.");
  }
  const collision = board.parts.find(item => {
    const [a,b,width,height] = item.box;
    return item.ref !== ref && left < a+width && left+w > a && top < b+height && top+h > b;
  });
  if (collision) return editStatus("Move away from " + collision.ref + " to avoid overlap.");
  if (x || y || turns) offsets.set(ref,[x,y,turns]);
  else offsets.delete(ref);
  applyPlacement();
}

function rememberMove(ref, previous) {
  const current = offsets.get(ref) || [0,0];
  if (previous[0] === current[0] && previous[1] === current[1] && (previous[2]||0)===(current[2]||0)) return;
  redoStack.length=0;
  undoStack.push({ref, previous});
  editStatus();
}

function canvasPoint(event) {
  const box = canvas.getBoundingClientRect();
  const [x,y] = transform.screen(0,0);
  return [(event.clientX-box.left-x)/transform.scale, (event.clientY-box.top-y)/transform.scale];
}

canvas.addEventListener("pointerdown", event => {
  if (layer !== "edit" || drag || event.button !== 0) return;
  const [x,y] = canvasPoint(event);
  const part = board.parts.find(item => {
    const [a,b,w,h] = item.box;
    return x >= a && x <= a+w && y >= b && y <= b+h;
  });
  if (!part) return;
  selectPart(part.ref);
  canvas.setPointerCapture(event.pointerId);
  drag = {ref:part.ref, id:event.pointerId, x, y, previous: offsets.get(part.ref) || [0,0]};
});

canvas.addEventListener("pointermove", event => {
  if (!drag || drag.id !== event.pointerId) return;
  const [x,y] = canvasPoint(event);
  movePart(drag.ref, drag.previous[0]+Math.round((x-drag.x)*2)/2,
    drag.previous[1]+Math.round((y-drag.y)*2)/2);
});

canvas.addEventListener("lostpointercapture", event => {
  if (!drag || drag.id !== event.pointerId) return;
  rememberMove(drag.ref, drag.previous);
  drag = null;
});

for (const button of viewer.querySelectorAll("[data-move]")) {
  button.addEventListener("click", () => {
    const [dx,dy] = button.dataset.move.split(",").map(Number);
    const previous = offsets.get(selectedPart) || [0,0];
    movePart(selectedPart, previous[0]+dx/2, previous[1]+dy/2);
    rememberMove(selectedPart, previous);
  });
}
undo.addEventListener("click", () => {
  const last = undoStack.pop();
  if (!last) return;
  redoStack.push({ref:last.ref,previous:offsets.get(last.ref)||[0,0,0]});
  if(last.previous.some(Boolean))offsets.set(last.ref,last.previous);else offsets.delete(last.ref);
  applyPlacement();
  selectPart(last.ref);
});
reset.addEventListener("click", () => {
  redoStack.length=0;
  undoStack.length = 0;
  offsets.clear();
  applyPlacement();
});

download.addEventListener("click", async () => {
  const snapshot = new Map(offsets);
  exporting = true;
  editStatus("Preparing draft…");
  try {
    const response = await fetch(document.querySelector("#project-zip").href);
    if (!response.ok) throw new Error("Project ZIP unavailable");
    const source = await readBoardFile(await response.arrayBuffer());
    const draft = makeDraft(source, snapshot);
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([draft], {type:"application/octet-stream"}));
    link.download = viewer.dataset.pcb + "-draft.kicad_pcb";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 60000);
    editStatus("Draft prepared. Reroute it in KiCad and check clearance.");
  } catch (error) {
    console.error(error);
    editStatus("Export failed. Retry in a current browser or open the original ZIP in KiCad.");
  } finally {
    exporting = false;
    download.disabled = !offsets.size;
  }
});

// Airwires indicate electrical connections in a placement draft, without imposing a route.
function drawAirwires(screen) {
  const lastPad = new Map();
  context.save();
  context.setLineDash([4,4]);
  context.lineWidth = 1.2;
  for (const part of board.parts) {
    for (const pad of part.pads) {
      if (!pad.net) continue;
      const last = lastPad.get(pad.net);
      if (last) {
        context.strokeStyle = pad.net === selectedNet ? colors.selected : "#b8dae1a0";
        context.beginPath();
        context.moveTo(...screen(...last));
        context.lineTo(...screen(...pad.at));
        context.stroke();
      }
      lastPad.set(pad.net, pad.at);
    }
  }
  context.restore();
}

function option(value, label) {
  return new Option(label, value);
}

function useLayer(value) {
  layer = value;
  zoom = 1;
  const preview = layer === "preview";
  const editing = layer === "edit";
  const special = layer==="model"||layer==="schematic";
  viewer.querySelector("#three").hidden=layer!=="model";
  viewer.querySelector("#wiring").hidden=layer!=="schematic";
  canvas.hidden = preview||special;
  illustration.hidden = !preview;
  viewer.querySelector(".pcb-stage").classList.toggle("editing", editing);
  viewer.querySelector(".pcb-legend").hidden = preview || special || editing || layer === "drills";
  viewer.querySelector("#edit-tools").hidden = !editing;
  viewer.querySelector("[data-zoom]").parentElement.hidden = preview || special || editing;
  inspector.hidden = preview;
  viewer.querySelector(".pcb-workbench").classList.toggle("illustrating", preview);
  inspector.scrollTop = 0;
  applyPlacement();
  for (const button of layerButtons) button.setAttribute("aria-pressed", String(button.dataset.layer === layer));
  update();
}

function visiblePad(pad) {
  if (layer === "drills") return pad.hole[0] > 0;
  return layer === "overlay" || layer === "assembly" || layer === "edit" || pad.layers.includes(layer);
}

function eligible(part) {
  return part.pads.some(visiblePad);
}

function selectPart(ref, net = "") {
  selectedPart = ref;
  partPicker.value = ref;
  selectedNet = net;
  netPicker.value = net;
  update();
}

function update() {
  const part = board.parts.find(item => item.ref === selectedPart);
  crossProbe(part);
  partTitle.textContent = part ? `${part.ref} · ${part.value}` : "Select a component";
  partRole.textContent = part?.ref.startsWith('U') ? board.summary : part?.role ?? "Choose a part by reference or click its footprint on the board.";
  footprint.textContent = part ? `${part.footprint} · ${part.side === "front" ? "Front placement" : "Back placement"}` : "";
  pinRows.replaceChildren();
  viewer.querySelector("#pcb-pin-table").hidden = !part;

  let explanation=viewer.querySelector('#pin-use');
  if(!explanation){
    explanation=document.createElement('div');
    explanation.id='pin-use';
    viewer.querySelector('#pcb-pin-table').after(explanation);
  }
  explanation.textContent='';
  const byPin = new Map(part?.pads.map(pad => [pad.pin, pad]));
  for (const pad of byPin.values()) {
    const row = pinRows.insertRow();
    const number = row.insertCell();
    number.textContent = pad.name && pad.name !== pad.pin ? `${pad.pin} · ${pad.name}` : pad.pin;
    const connection = row.insertCell();
    const note=document.createElement('div');
    note.textContent=pad.pin+' · '+pinPurpose(part,pad);
    if(!selectedNet||selectedNet===pad.net)explanation.append(note);

    if (layer === "drills") number.textContent += pad.hole[0] ? " · Ø" + pad.hole[0] + " mm" : " · SMD";
    if (pad.net) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "pcb-net-link";
      button.textContent = pad.net;
      button.setAttribute("aria-label", `Trace ${pad.net} from pad ${pad.pin}`);
      button.setAttribute("aria-pressed", String(selectedNet === pad.net));
      button.addEventListener("click", () => {
        selectPart(part.ref, selectedNet === pad.net ? "" : pad.net);
        [...pinRows.querySelectorAll("button")].find(item => item.getAttribute("aria-label") === button.getAttribute("aria-label"))?.focus();
      });
      connection.append(button);
    } else {
      connection.textContent = "Unconnected";
    }
  }

  const endpoints = selectedNet ? board.parts.flatMap(item =>
    [...new Set(item.pads.filter(pad => pad.net === selectedNet).map(pad => `${item.ref}.${pad.pin}`))]
  ) : [];
  traceSummary.textContent = selectedNet
    ? `${selectedNet} connects ${endpoints.join(", ")}.`
    : "Choose a net to highlight every connected pad and trace.";
  render();
}

function render() {
  if (!board) return;
  if(layer==="model"||layer==="schematic"){
    readout.textContent=layer==="model"?"Assembly illustration · Dimensions from the original board":"KiCad schematic · Equal net names are electrically connected.";
    return;
  }
  if (layer === "preview") {
    readout.textContent = "Original placement · Illustrative components and traces";
    return;
  }
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  if (!width || !height) return;

  const ratio = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  context.clearRect(0, 0, width, height);

  const [w, h] = board.size;
  const scale = Math.min((width - 44) / w, (height - 46) / h) * zoom;
  const part = board.parts.find(item => item.ref === selectedPart);
  const center = part && zoom > 1
    ? [part.box[0] + part.box[2] / 2, part.box[1] + part.box[3] / 2] : [w / 2, h / 2];
  const inverse = layer === "back" ? -1 : 1;
  const screen = (x, y) => [width / 2 + (x - center[0]) * scale * inverse, height / 2 + (y - center[1]) * scale];
  transform = {screen, scale};

  const [x, y] = screen(inverse > 0 ? 0 : w, 0);
  context.fillStyle = "#15373b";
  context.strokeStyle = "#5d9292";
  context.lineWidth = 1;
  context.fillRect(x, y, w * scale, h * scale);
  context.strokeRect(x, y, w * scale, h * scale);

  const visibleTrack = ([,,,,,side]) => layer === "overlay" || layer === "assembly" || side === layer;
  const paintTrack = ([x1,y1,x2,y2,thickness,side,net]) => {
    context.strokeStyle = selectedNet && net === selectedNet ? colors.selected : colors[side];
    context.globalAlpha = selectedNet ? (net === selectedNet ? 1 : 0.22) : (layer === "assembly" && side === "back" ? 0.75 : 1);
    context.lineWidth = Math.max(thickness * scale, 1.2);
    context.lineCap = "round";
    context.beginPath();
    context.moveTo(...screen(x1,y1));
    context.lineTo(...screen(x2,y2));
    context.stroke();
  };
  const tracks = layer === "edit" ? [] : board.tracks.filter(visibleTrack);
  if(layer==="edit" && document.querySelector("#air").checked)drawAirwires(screen);
  if(layer==="edit" && document.querySelector("#ghost").checked){
    context.save();context.setLineDash([3,4]);context.strokeStyle="#ffb44f";
    for(const p of original.parts){
      const [a,b,c,d]=p.box;
      context.strokeRect(...screen(a,b),c*scale,d*scale);
    }
    context.restore();
  }
  for (const track of tracks.filter(track => !selectedNet || track[6] !== selectedNet)) paintTrack(track);
  if (selectedNet) for (const track of tracks.filter(track => track[6] === selectedNet)) paintTrack(track);
  context.globalAlpha = 1;

  for (const component of board.parts.filter(eligible)) {
    const isSelected = component.ref === selectedPart;
    const [px, py, pw, ph] = component.box;
    const [sx, sy] = screen(inverse > 0 ? px : px + pw, py);
    if (layer === "assembly" || layer === "edit" || isSelected) {
      context.fillStyle = isSelected ? "#fff5ab32" : "#c3eaf314";
      context.strokeStyle = isSelected ? colors.selected : "#72989d";
      context.lineWidth = isSelected ? 2 : 1;
      context.fillRect(sx, sy, pw * scale, ph * scale);
      context.strokeRect(sx, sy, pw * scale, ph * scale);
    }
    for (const pad of component.pads) {
      if (!visiblePad(pad)) continue;
      context.save();
      context.translate(...screen(...pad.at));
      context.rotate(-pad.angle * Math.PI / 180 * inverse);
      if (layer === "drills") {
        context.beginPath();
        context.arc(0, 0, pad.hole[0] * scale / 2, 0, 2 * Math.PI);
        context.fillStyle = isSelected || (selectedNet && pad.net === selectedNet) ? colors.selected : "#bbefe4";
        context.fill();
        context.restore();
        continue;
      }
      const [rx, ry] = pad.size.map(value => Math.max(value * scale / 2, 1.5));
      context.fillStyle = selectedNet && selectedNet === pad.net ? colors.selected : !pad.net ? "#ff7b97" : "#e6cca2";
      context.globalAlpha = selectedNet && selectedNet !== pad.net ? 0.36 : 1;
      context.beginPath();
      if (pad.shape === "ellipse") context.ellipse(0, 0, rx, ry, 0, 0, 2 * Math.PI);
      else context.rect(-rx, -ry, 2 * rx, 2 * ry);
      context.fill();
      if (pad.hole[0] > 0) {
        context.fillStyle = "#071718";
        context.beginPath();
        context.ellipse(0, 0, ...pad.hole.map(value => value * scale / 2), 0, 0, 2 * Math.PI);
        context.fill();
      }
      context.restore();
    }
    context.font = `${isSelected ? "bold " : ""}12px system-ui`;
    context.fillStyle = isSelected ? colors.selected : "#edf9f9";
    context.textAlign = "center";
    context.textBaseline = "bottom";
    context.fillText(component.ref, sx + pw * scale / 2, sy - 3);
  }
  if (layer === "drills") {
    const count = board.parts.flatMap(part => part.pads).filter(visiblePad).length;
    readout.textContent = count + " holes · Front view · Select a part for hole diameters";
    return;
  }
  if (layer === "edit") {
    readout.textContent = "Placement draft · Dashed lines show connections · 0.5 mm steps";
    return;
  }
  if(layer==="overlay"){
    const unconnected=board.parts.flatMap(p=>p.pads.filter(pin=>!pin.net||pin.net.startsWith("unconnected-")).map(pin=>p.ref+"."+pin.pin));
    readout.textContent=w+" × "+h+" mm · Top registration view. Dark gaps indicate isolation. Toolpaths require CircuitPro. Unconnected pads · "+(unconnected.join(", ")||"none");
    return;
  }
  readout.textContent = `${w} × ${h} mm · ${layer === "back" ? "Mirrored underside view" : layer === "front" ? "Front copper" : "Front view with routed copper"} · ${Math.round(zoom * 100)}%`;
}

function activateAt(event) {
  if (layer === "edit") return;
  const rect = canvas.getBoundingClientRect();
  const x = event.clientX - rect.left;
  const y = event.clientY - rect.top;
  const {screen, scale} = transform;
  const parts = board.parts.filter(eligible);
  for (const part of parts) {
    for (const pad of part.pads) {
      if (!visiblePad(pad)) continue;
      const [px, py] = screen(...pad.at);
      if (Math.hypot(px - x, py - y) <= Math.max(6, Math.max(...pad.size) * scale / 2)) {
        selectPart(part.ref, pad.net);
        return;
      }
    }
  }
  const part = parts.find(item => {
    const [px, py, pw, ph] = item.box;
    const a = screen(px, py);
    const b = screen(px + pw, py + ph);
    return x >= Math.min(a[0], b[0]) && x <= Math.max(a[0], b[0]) && y >= a[1] && y <= b[1];
  });
  if (part) selectPart(part.ref);
}

async function loadBoard() {
  const response = await fetch(`/board-data/${viewer.dataset.pcb}.json`);
  if (!response.ok) throw new Error(`Board data request returned ${response.status}`);
  original = await response.json();
  board = original;
  viewer.querySelector("#pcb-behavior").textContent = board.summary;
  const nets = [...new Set(board.parts.flatMap(part => part.pads.map(pad => pad.net)).filter(Boolean))].sort();
  partPicker.replaceChildren(option("", "Choose a component"), ...board.parts.map(part => option(part.ref, `${part.ref} · ${part.value}`)));
  netPicker.replaceChildren(option("", "Show all connections"), ...nets.map(net => option(net, net)));
  controls.hidden = false;
  canvas.addEventListener("click", activateAt);
  partPicker.addEventListener("change", () => selectPart(partPicker.value));
  netPicker.addEventListener("change", () => {
    selectedNet = netPicker.value;
    update();
  });
  for (const button of layerButtons) button.addEventListener("click", () => useLayer(button.dataset.layer));
  for (const button of viewer.querySelectorAll("[data-zoom]")) button.addEventListener("click", () => {
    zoom = button.dataset.zoom === "fit" ? 1 : Math.min(3, Math.max(1, zoom + Number(button.dataset.zoom)));
    render();
  });
  sizeObserver = new ResizeObserver(render);
  sizeObserver.observe(canvas);
  initStudio(nets);
  const request=new URLSearchParams(location.search).get("part");
  selectPart(board.parts.find(p=>p.ref===request)?.ref||board.parts[0].ref);
  initBench(original);
}

loadBoard().catch(error => {
  console.error(error);
  readout.textContent = "The interactive viewer could not load. The parts list, connection schedule and KiCad download are still available on this page.";
});
