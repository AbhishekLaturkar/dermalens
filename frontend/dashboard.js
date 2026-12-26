document.body.classList.add("app");
document.querySelector("nav").prepend(make("a", { href: "#dashboard", textContent: "Dashboard" }));

const dashboard = make("section", { id: "dashboard", className: "wide" });
document.querySelector("footer").before(dashboard);

const tips = [
  "Use sunscreen of SPF 30 or more, even on cloudy days.",
  "Reapply sunscreen about every two hours when outdoors.",
  "Check your skin once a month in good light.",
  "Wear a hat and full sleeves in strong sun.",
  "Photograph a mole to notice changes later.",
  "A sore that does not heal should be seen by a doctor.",
  "Do not forget the ears, scalp and feet when checking skin.",
];

const box = (tag, className, ...children) => {
  const element = make(tag, { className });
  element.append(...children);
  return element;
};
const text = (tag, value, className = "") => make(tag, { textContent: value, className });
const panel = (title, ...children) => box("div", "card panel", text("h2", title), ...children);

function banner() {
  const button = make("button", { type: "button", textContent: "Analyse new patient" });
  button.addEventListener("click", () => {
    location.hash = "analyse";
    setTimeout(() => document.querySelector("#newPatient input").focus(), 100);
  });
  const today = new Date().toLocaleDateString("en-IN",
    { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  return box("div", "welcome",
    box("div", "", text("h2", "Welcome to DermaLens"), text("p", today)), button);
}

function riskPie(s) {
  const { High, Medium, Low } = s.levels;
  const total = High + Medium + Low;
  const high = total ? (High / total) * 100 : 0;
  const medium = total ? high + (Medium / total) * 100 : 0;
  const pie = make("div", { className: "donut" });
  pie.style.background = total
    ? `conic-gradient(#dc2626 0 ${high}%, #f59e0b ${high}% ${medium}%, #22c55e ${medium}% 100%)`
    : "#e5efe8";
  pie.append(text("span", total));
  const legend = box("div", "keys", text("p", `High: ${High}`, "High"),
    text("p", `Medium: ${Medium}`, "Medium"), text("p", `Low: ${Low}`, "Low"));
  return panel("Risk levels", box("div", "donut-row", pie, legend));
}

function needsReview(s) {
  const result = panel(`High risk, waiting for review (${s.pending_total})`);
  if (!s.pending.length) result.append(text("p", "Nothing is waiting."));
  for (const item of s.pending) {
    const row = box("button", "record", text("span", item.name),
      text("span", item.condition), text("strong", "High", "High"));
    row.type = "button";
    row.addEventListener("click", () => {
      $("patient").value = item.patient_id;
      $("patient").dispatchEvent(new Event("change"));
      location.hash = "history";
    });
    result.append(row);
  }
  return result;
}

function progress(s) {
  const percent = s.checks ? Math.round((s.reviewed / s.checks) * 100) : 0;
  const fill = make("div");
  fill.style.width = `${percent}%`;
  return panel("Doctor review progress", box("div", "progress", fill),
    text("p", `${s.reviewed} reviewed, ${s.checks - s.reviewed} pending (${percent}%)`));
}

function perDay(s) {
  const max = Math.max(1, ...Object.values(s.per_day));
  const columns = Object.entries(s.per_day).map(([day, count]) => {
    const bar = make("i");
    bar.style.height = `${(count / max) * 110}px`;
    const label = new Date(`${day}T00:00`).toLocaleDateString("en-IN", { weekday: "short" });
    return box("div", "column", text("b", count), bar, text("small", label));
  });
  return panel("Checks in the last 7 days", box("div", "columns", ...columns));
}

function conditionChart(s) {
  const entries = Object.entries(s.conditions).sort((a, b) => b[1] - a[1]);
  const result = panel("Closest matches so far");
  if (!entries.length) result.append(text("p", "No checks yet."));
  for (const [name, count] of entries) {
    const fill = make("i");
    fill.style.width = `${(count / entries[0][1]) * 100}%`;
    result.append(box("div", "hbar", text("span", name), box("div", "", fill), text("b", count)));
  }
  return result;
}

function accuracy(s) {
  const result = panel("Model balanced accuracy");
  for (const [name, value] of Object.entries(s.accuracy)) {
    result.append(box("div", "score", text("strong", `${Math.round(value * 100)}%`), text("span", name)));
  }
  result.append(text("p", "Results can be wrong. A dermatologist should confirm them."));
  return result;
}

function recentChecks(s) {
  const result = panel("Recent checks");
  if (!s.recent.length) result.append(text("p", "No checks yet."));
  for (const item of s.recent) {
    result.append(box("div", "record", text("span", item.name),
      text("span", item.created), text("strong", item.level, item.level)));
  }
  return result;
}

async function loadDashboard() {
  if (location.hash && location.hash !== "#dashboard") return;
  try {
    const s = await api("/stats");
    const cards = [["Patients", s.patients], ["Total checks", s.checks],
      ["High risk checks", s.levels.High], ["Doctor reviewed", s.reviewed]]
      .map(([label, value]) => box("div", "card stat", text("strong", value), text("span", label)));
    const tip = box("div", "tip", text("h2", "Skin care tip of the day"),
      text("p", tips[new Date().getDay()]));

    dashboard.replaceChildren(banner(), box("div", "stats", ...cards),
      box("div", "dash", riskPie(s), needsReview(s), perDay(s), conditionChart(s),
        progress(s), accuracy(s)),
      tip, recentChecks(s));
  } catch (error) {
    dashboard.textContent = error.message;
  }
}

window.addEventListener("hashchange", loadDashboard);
loadDashboard();