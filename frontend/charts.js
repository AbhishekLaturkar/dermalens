const COLORS = { ACK: "#f59e0b", BCC: "#ef4444", MEL: "#7c3aed",
  NEV: "#10b981", SCC: "#ec4899", SEK: "#3b82f6" };
const NAMES = { ACK: "Actinic keratosis", BCC: "Basal cell carcinoma", MEL: "Melanoma",
  NEV: "Mole (nevus)", SCC: "Squamous cell carcinoma", SEK: "Seborrheic keratosis" };

function showCharts(data) {
  $("charts").hidden = false;

  const entries = Object.entries(data.probabilities || {}).sort((a, b) => b[1] - a[1]);
  $("pieBox").hidden = !entries.length;
  const total = entries.reduce((sum, [, p]) => sum + p, 0) || 1;
  let start = 0;
  const slices = entries.map(([code, p]) => {
    const end = start + (p / total) * 100;
    const slice = `${COLORS[code]} ${start}% ${end}%`;
    start = end;
    return slice;
  });
  $("pie").style.background = `conic-gradient(${slices.join(", ")})`;
  $("pieNote").textContent = data.heatmap ? "Photo and patient details combined" : "Patient details only";
  $("legend").replaceChildren(...entries.map(([code, p]) => {
    const item = document.createElement("p");
    const dot = document.createElement("i");
    dot.style.background = COLORS[code];
    item.append(dot, `${NAMES[code]}: ${(p * 100).toFixed(1)}%`);
    return item;
  }));

  $("photoFlow").classList.toggle("off", !data.heatmap);
  $("flowEnd").textContent = `${data.risk.level} risk`;
}