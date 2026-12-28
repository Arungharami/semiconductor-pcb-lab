const levelInput=document.querySelector("#level"), topicInput=document.querySelector("#topic");
const search = document.querySelector("#board-search");
const count = document.querySelector("#result-count");
const cards = [...document.querySelectorAll("[data-board]")];
const filters = [...document.querySelectorAll("[data-filter]")];
const empty = document.querySelector("#empty");
const params = new URLSearchParams(location.search);
let track = filters.find(button => button.dataset.filter === params.get("layers"))?.dataset.filter || "all";
search.value = params.get("q") || "";
levelInput.value=params.get("level")||""; topicInput.value=params.get("topic")||"";
for(const el of [levelInput,topicInput]) el.onchange=updateResults;

function updateResults() {
  const words = search.value.toLowerCase().trim().split(/\s+/);
  let visible = 0;
  for (const filter of filters) {
    filter.setAttribute("aria-pressed", String(filter.dataset.filter === track));
  }
  for (const card of cards) {
    const matchesTrack = track === "all" || card.dataset.track === track;
    card.hidden = (levelInput.value && card.dataset.level!==levelInput.value) || (topicInput.value && !card.dataset.topics.split(",").includes(topicInput.value)) || !matchesTrack || !words.every(word => card.dataset.board.includes(word));
    if (!card.hidden) visible++;
  }
  count.textContent = visible + (visible === 1 ? " design" : " designs");
  empty.hidden = visible > 0;
  const url = new URL(location.href);
  for(const input of [levelInput,topicInput]) input.value?url.searchParams.set(input.id,input.value):url.searchParams.delete(input.id);
  if (track === "all") url.searchParams.delete("layers");
  else url.searchParams.set("layers", track);
  if (search.value) url.searchParams.set("q", search.value);
  else url.searchParams.delete("q");
  if (url.href !== location.href) history.replaceState(null, "", url);
}

for (const filter of filters) {
  filter.addEventListener("click", () => {
    track = filter.dataset.filter;
    updateResults();
  });
}
empty.querySelector("button").addEventListener("click", () => {
  track = "all";
  levelInput.value=topicInput.value="";
  search.value = "";
  updateResults();
  search.focus();
});
search.addEventListener("input", updateResults);
updateResults();
