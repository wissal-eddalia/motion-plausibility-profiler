// Motion profile: one dot per observation in time order, height = implied speed (log scale).
function drawProfile(svg, pts, color, onPick, selected) {
  const W = 1000, H = 220, x = i => 60 + i * (W - 80) / Math.max(1, pts.length - 1);
  const y = v => v == null ? 205 : 175 - Math.log10(1 + Math.min(v, 1000)) / 3 * 160;
  let s = [0, 25, 200, 1000].map(v => `<line x1="50" x2="${W}" y1="${y(v)}" y2="${y(v)}" stroke="currentColor" opacity=".25" stroke-dasharray="${v == 25 || v == 200 ? "6 4" : ""}"/><text x="2" y="${y(v) + 4}">${v} km/h</text>`).join("") + `<text x="2" y="209">unknown</text>`;
  pts.forEach((d, i) => s += `<circle data-i="${i}" cx="${x(i)}" cy="${y(d.speed_kmh)}" r="${d === selected ? 10 : 6}" fill="${color(d)}" stroke="currentColor" stroke-width="${d === selected ? 3 : 0}" tabindex="0"><title>${i + 1}. ${d.t}</title></circle>`);
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.innerHTML = s;
  svg.onclick = e => e.target.dataset.i != null && onPick(pts[e.target.dataset.i]);
  svg.onkeydown = e => e.key == "Enter" && svg.onclick(e);
}
function baseMap() {
  const m = L.map("map").setView([46.6, 2.5], 5);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {attribution: "© OpenStreetMap contributors"}).addTo(m);
  return m;
}
