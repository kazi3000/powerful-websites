let sites = [];
let activeCategory = "All";
const grid = document.getElementById("grid");
const filtersEl = document.getElementById("filters");
const countEl = document.getElementById("count");
const emptyEl = document.getElementById("empty");
const searchEl = document.getElementById("search");

function host(url) {
  try { return new URL(url).hostname.replace(/^www\./, ""); } catch { return url; }
}

function renderFilters() {
  const counts = {};
  sites.forEach(s => { counts[s.category] = (counts[s.category] || 0) + 1; });
  const cats = ["All", ...new Set(sites.map(s => s.category))];
  filtersEl.innerHTML = "";
  cats.forEach(cat => {
    const n = cat === "All" ? sites.length : counts[cat];
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = `${cat} (${n})`;
    b.className = cat === activeCategory ? "active" : "";
    b.onclick = () => { activeCategory = cat; renderFilters(); render(); };
    filtersEl.appendChild(b);
  });
}

function render() {
  const q = searchEl.value.trim().toLowerCase();
  const list = sites.filter(s =>
    (activeCategory === "All" || s.category === activeCategory) &&
    (!q || [s.name, s.description, s.category, host(s.url)].join(" ").toLowerCase().includes(q))
  );
  grid.innerHTML = "";
  list.forEach(s => {
    const card = document.createElement("article");
    card.className = "card";
    card.innerHTML = `<span class="badge"></span><h2></h2><p></p><a target="_blank" rel="noopener"></a>`;
    card.querySelector(".badge").textContent = s.category;
    card.querySelector("h2").textContent = s.part ? `#${s.part} ${s.name}` : s.name;
    card.querySelector("p").textContent = s.description;
    const a = card.querySelector("a");
    a.href = s.url; a.textContent = `Visit ${host(s.url)} →`;
    grid.appendChild(card);
  });
  countEl.textContent = `${list.length} of ${sites.length} sites`;
  emptyEl.hidden = list.length !== 0;
}

document.getElementById("random").onclick = () => {
  if (!sites.length) return;
  const s = sites[Math.floor(Math.random() * sites.length)];
  window.open(s.url, "_blank", "noopener");
};
searchEl.addEventListener("input", render);

fetch("sites.json").then(r => r.json()).then(data => {
  sites = data;
  renderFilters();
  render();
});
