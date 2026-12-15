const search = document.querySelector("#board-search");
const track = document.querySelector("#board-track");
const count = document.querySelector("#result-count");
const cards = [...document.querySelectorAll("[data-board]")];

function updateResults() {
  const words = search.value.toLowerCase().trim().split(/\s+/);
  let visible = 0;

  for (const card of cards) {
    const matchesTrack = track.value === "all" || card.dataset.track === track.value;
    const matchesSearch = words.every((word) => card.dataset.board.includes(word));
    card.hidden = !(matchesTrack && matchesSearch);
    visible += Number(!card.hidden);
  }

  count.textContent = visible ? `${visible} of ${cards.length} designs` : "No designs match. Try a different search or layer filter.";
}

search.addEventListener("input", updateResults);
track.addEventListener("change", updateResults);
updateResults();
