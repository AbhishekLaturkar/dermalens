let recordId = null;

const baseShowResult = showResult;
showResult = function (data) {
  baseShowResult(data);
  recordId = data.id;
  $("reportHead").textContent =
    `DermaLens report | Patient: ${$("patient").selectedOptions[0].text} | ${data.created || new Date().toLocaleString()}`;
  loadNote(data.id).catch(showError);
};

async function loadNote(id) {
  $("noteForm").reset();
  $("noteStatus").textContent = "";
  const saved = await api(`/records/${id}/notes`);
  if (id !== recordId) return;
  $("verdict").value = saved.verdict;
  $("note").value = saved.note;
}

$("noteForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api(`/records/${recordId}/notes`, { method: "POST", body: new FormData(event.target) });
    $("noteStatus").textContent = "Saved";
  } catch (error) {
    $("noteStatus").textContent = error.message;
  }
});

$("print").addEventListener("click", () => window.print());

async function loadMetrics() {
  if (location.hash !== "#metrics") return;
  try {
    const results = await api("/metrics");
    $("metricsBody").replaceChildren(...Object.entries(results).map(([name, m]) => {
      const box = make("div");
      const codes = Object.keys(m.classes);
      const table = (rows) => {
        const t = make("table");
        for (const row of rows) {
          const tr = t.insertRow();
          row.forEach((value) => { tr.insertCell().textContent = value; });
        }
        return t;
      };
      const pct = (v) => `${(v * 100).toFixed(0)}%`;
      box.append(
        make("h3", { textContent: name }),
        make("p", { textContent: `${m.samples} test samples | accuracy ${pct(m.accuracy)} | balanced accuracy ${pct(m.balanced_accuracy)}` }),
        table([["Class", "Precision", "Recall", "Samples"],
          ...codes.map((c) => [c, pct(m.classes[c].precision), pct(m.classes[c].recall), m.classes[c].support])]),
        make("p", { textContent: "Confusion matrix (rows = actual, columns = predicted)" }),
        table([["", ...codes], ...m.matrix.map((row, i) => [codes[i], ...row])]),
      );
      return box;
    }));
  } catch (error) {
    $("metricsBody").textContent = error.message;
  }
}

window.addEventListener("hashchange", loadMetrics);
loadMetrics();