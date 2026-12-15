const viewer = document.querySelector("[data-pcb]");
const canvas = viewer.querySelector("canvas");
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

function option(value, label) {
  return new Option(label, value);
}

function useLayer(value) {
  layer = value;
  for (const button of layerButtons) button.setAttribute("aria-pressed", String(button.dataset.layer === layer));
  render();
}

function eligible(part) {
  return layer === "assembly" || part.pads.some(pad => pad.layers.includes(layer));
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
  partTitle.textContent = part ? `${part.ref} · ${part.value}` : "Select a component";
  partRole.textContent = part?.role ?? "Choose a part by reference or click its footprint on the board.";
  footprint.textContent = part ? `${part.footprint} · ${part.side === "front" ? "Front placement" : "Back placement"}` : "";
  pinRows.replaceChildren();
  viewer.querySelector("#pcb-pin-table").hidden = !part;

  const byPin = new Map(part?.pads.map(pad => [pad.pin, pad]));
  for (const pad of byPin.values()) {
    const row = pinRows.insertRow();
    const number = row.insertCell();
    number.textContent = pad.name && pad.name !== pad.pin ? `${pad.pin} · ${pad.name}` : pad.pin;
    const connection = row.insertCell();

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

  const visibleTrack = ([,,,,,side]) => layer === "assembly" || side === layer;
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
  const tracks = board.tracks.filter(visibleTrack);
  for (const track of tracks.filter(track => !selectedNet || track[6] !== selectedNet)) paintTrack(track);
  if (selectedNet) for (const track of tracks.filter(track => track[6] === selectedNet)) paintTrack(track);
  context.globalAlpha = 1;

  for (const component of board.parts.filter(eligible)) {
    const isSelected = component.ref === selectedPart;
    const [px, py, pw, ph] = component.box;
    const [sx, sy] = screen(inverse > 0 ? px : px + pw, py);
    if (layer === "assembly" || isSelected) {
      context.fillStyle = isSelected ? "#fff5ab32" : "#c3eaf314";
      context.strokeStyle = isSelected ? colors.selected : "#72989d";
      context.lineWidth = isSelected ? 2 : 1;
      context.fillRect(sx, sy, pw * scale, ph * scale);
      context.strokeRect(sx, sy, pw * scale, ph * scale);
    }
    for (const pad of component.pads) {
      if (layer !== "assembly" && !pad.layers.includes(layer)) continue;
      context.save();
      context.translate(...screen(...pad.at));
      context.rotate(-pad.angle * Math.PI / 180 * inverse);
      const [rx, ry] = pad.size.map(value => Math.max(value * scale / 2, 1.5));
      context.fillStyle = selectedNet && selectedNet === pad.net ? colors.selected : "#e6cca2";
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
  readout.textContent = `${w.toFixed(1)} × ${h.toFixed(1)} mm · ${layer === "back" ? "Mirrored underside view" : layer === "front" ? "Front copper" : "Front view with both copper layers"} · ${Math.round(zoom * 100)}%`;
}

function activateAt(event) {
  const rect = canvas.getBoundingClientRect();
  const x = event.clientX - rect.left;
  const y = event.clientY - rect.top;
  const {screen, scale} = transform;
  const parts = board.parts.filter(eligible);
  for (const part of parts) {
    for (const pad of part.pads) {
      if (layer !== "assembly" && !pad.layers.includes(layer)) continue;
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
  board = await response.json();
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
  selectPart("");
}

loadBoard().catch(error => {
  console.error(error);
  readout.textContent = "The interactive viewer could not load. The parts list, connection schedule and KiCad download are still available on this page.";
});
