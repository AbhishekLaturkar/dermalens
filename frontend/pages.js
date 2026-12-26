const sections = {
  dashboard: document.getElementById("dashboard"),
  patient: document.querySelector(".bar-card"),
  analyse: document.querySelector("main"),
  gradcam: document.getElementById("cam").parentElement,
  charts: document.getElementById("charts"),
  history: document.getElementById("history").parentElement,
  metrics: document.getElementById("metrics"),
};

const emptyCharts = document.createElement("p");
emptyCharts.className = "card wide";
emptyCharts.textContent = "No charts yet. Run an analysis first.";
sections.charts.after(emptyCharts);

function showPage() {
  const asked = location.hash.slice(1);
  const pages = ["dashboard", "analyse", "gradcam", "charts", "history", "metrics"];
  const page = pages.includes(asked) ? asked : "dashboard";

  for (const [name, element] of Object.entries(sections)) {
    const visible = name === page || (name === "patient" && ["analyse", "history"].includes(page));
    element.classList.toggle("away", !visible);
  }
  emptyCharts.classList.toggle("away", page !== "charts" || !sections.charts.hidden);
  document.querySelectorAll("nav a").forEach((link) =>
    link.classList.toggle("active", link.hash === `#${page}`));
  window.scrollTo(0, 0);
}

sections.history.addEventListener("click", (event) => {
  if (event.target.closest(".record")) location.hash = "analyse";
});

window.addEventListener("hashchange", showPage);
showPage();