// Send the form to /predict and show results
const $ = (id) => document.getElementById(id);
const make = (tag, props = {}) => Object.assign(document.createElement(tag), props);
const API = window.DERMALENS_API ?? "http://127.0.0.1:8000";
if (!sessionStorage.getItem("token")) location.replace("login.html");

function signOut() {
  sessionStorage.removeItem("token");
  location.replace("login.html");
}

async function api(path, options = {}) {
  const response = await fetch(API + path, {
    ...options,
    headers: { Authorization: `Bearer ${sessionStorage.getItem("token")}` },
  });
  if (response.status === 401) {
    signOut();
    throw new Error("Please log in again");
  }
  const isJson = (response.headers.get("content-type") || "").includes("application/json");
  const data = isJson ? await response.json() : null;
  if (!response.ok) {
    throw new Error(
      data && typeof data.detail === "string" ? data.detail : `Request failed (${response.status})`
    );
  }
  return data;
}

const showError = (error) => {
  $("error").textContent = error instanceof TypeError
    ? "Cannot reach the server. Is the backend running?" : error.message;
};

const regions = ["ABDOMEN", "ARM", "BACK", "CHEST", "EAR", "FACE", "FOOT",
  "FOREARM", "HAND", "LIP", "NECK", "NOSE", "SCALP", "THIGH"];
$("region").add(new Option("Select area", ""));
regions.forEach((r) => $("region").add(new Option(r[0] + r.slice(1).toLowerCase(), r)));

const symptoms = { itch: "Itches", grew: "Has grown", hurt: "Hurts",
  changed: "Has changed", bleed: "Has bled", elevation: "Is raised" };
for (const [key, text] of Object.entries(symptoms)) {
  const label = make("label");
  label.append(make("input", { type: "checkbox", name: key, value: "1" }),
    make("span", { textContent: text }));
  $("symptoms").append(label);
}

$("photo").addEventListener("change", () => {
  const file = $("photo").files[0];
  $("preview").hidden = !file;
  if (file) $("preview").src = URL.createObjectURL(file);
  $("dropText").textContent = file ? file.name : "Click to choose a photo";
});

function showResult(data) {
  $("banner").className = data.risk.level;
  $("risk").textContent = `${data.risk.level} risk`;
  $("advice").textContent = data.risk.advice;
  $("name").textContent = data.condition.name;
  $("why").textContent = data.condition.why;

  const top = data.reasons.slice(0, 5);
  const max = Math.max(...top.map(([, v]) => Math.abs(v))) || 1;
  $("reasons").replaceChildren(...top.map(([factor, value]) => {
    const item = make("li");
    const track = make("span", { className: "track" });
    const bar = make("span", { className: value > 0 ? "bar up" : "bar down" });
    bar.style.width = `${(Math.abs(value) / max) * 100}%`;
    track.append(bar);
    item.append(symptoms[factor] || factor[0].toUpperCase() + factor.slice(1), track,
      make("span", { textContent: (value > 0 ? "+" : "") + value.toFixed(2) }));
    return item;
  }));

  showCam(data);
  showCharts(data);
  $("empty").hidden = true;
  $("result").hidden = false;
}

function showCam(data) {
  $("cam").hidden = !data.photo;
  $("heatFigure").hidden = !data.heatmap;
  if (data.photo) $("original").src = data.photo;
  if (data.heatmap) {
    $("heatmap").src = data.heatmap;
    $("caption").textContent = `Heatmap for ${data.heatmap_for}: red areas mattered most`;
  }
  $("camNote").textContent = data.heatmap ? ""
    : data.photo ? "No heatmap yet. Train the photo model and restart the backend."
    : "No photo was added for this check.";
}

function clearResult() {
  $("result").hidden = true;
  $("empty").hidden = false;
  $("cam").hidden = true;
  $("charts").hidden = true;
  $("camNote").textContent = "Analyse a photo to see the heatmap.";
}

async function loadHistory() {
  const id = $("patient").value;
  if (!id) {
    $("history").textContent = "Add a patient to start.";
    return;
  }
  const records = await api(`/patients/${id}/history`);
  if ($("patient").value !== id) return;
  $("history").textContent = records.length ? "" : "No checks saved yet.";
  for (const record of records) {
    const row = make("button", { type: "button", className: "record" });
    row.append(make("span", { textContent: record.created }),
      make("span", { textContent: record.condition.name }),
      make("strong", { className: record.risk.level, textContent: record.risk.level }));
    row.addEventListener("click", () => {
      showResult(record);
      $("result").scrollIntoView({ behavior: "smooth" });
    });
    $("history").append(row);
  }
}

async function loadPatients(selected) {
  const patients = await api("/patients");
  $("patient").replaceChildren(...patients.map((p) => new Option(p.name, p.id)));
  if (selected) $("patient").value = selected;
  await loadHistory();
}

$("logout").addEventListener("click", async () => {
  try { await api("/logout", { method: "POST" }); } finally { signOut(); }
});

$("patient").addEventListener("change", () => {
  clearResult();
  $("form").reset();
  $("preview").hidden = true;
  $("dropText").textContent = "Click to choose a photo";
  loadHistory().catch(showError);
});

$("newPatient").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  try {
    const patient = await api("/patients", { method: "POST", body: new FormData(form) });
    form.reset();
    clearResult();
    await loadPatients(patient.id);
  } catch (error) {
    showError(error);
  }
});

$("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  $("error").textContent = "";
  if (!$("patient").value) {
    $("error").textContent = "Add a patient first.";
    return;
  }
  const body = new FormData(event.target);
  body.append("patient_id", $("patient").value);
  if (!body.get("photo").size) body.delete("photo");

  clearResult();
  $("submit").disabled = $("patient").disabled = true;
  $("submit").textContent = "Analysing...";
  try {
    showResult(await api("/predict", { method: "POST", body }));
    await loadHistory();
  } catch (error) {
    showError(error);
  } finally {
    $("submit").disabled = $("patient").disabled = false;
    $("submit").textContent = "Analyse skin";
  }
});

loadPatients().catch(showError);