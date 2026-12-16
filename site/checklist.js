const checklist = document.querySelector("[data-checklist]");
const boxes = [...checklist.querySelectorAll("input")];
const key = "s64-review-v1:" + checklist.dataset.checklist;
const storageHint = checklist.querySelector(".save-state");

function refreshChecklist() {
  const state = boxes.map(box => box.checked);
  const complete = state.filter(Boolean).length;
  checklist.querySelector("progress").value = complete;
  checklist.querySelector("output").textContent = complete + " / " + boxes.length;
  checklist.querySelector(".clear-checks").disabled = !complete;
  try {
    localStorage.setItem(key, JSON.stringify(state));
    storageHint.textContent = "Saved in this browser for this board.";
  } catch {
    storageHint.textContent = "Progress lasts until you leave this page.";
  }
}

try {
  const previous = JSON.parse(localStorage.getItem(key));
  if (Array.isArray(previous)) boxes.forEach((box,i) => box.checked = previous[i] === true);
} catch {
  // Browser storage is optional.
}
checklist.addEventListener("change", refreshChecklist);
checklist.querySelector(".clear-checks").addEventListener("click", () => {
  boxes.forEach(box => box.checked = false);
  refreshChecklist();
});
refreshChecklist();
