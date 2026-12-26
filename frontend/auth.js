const $ = (id) => document.getElementById(id);
let registering = false;

$("toggle").addEventListener("click", (event) => {
  event.preventDefault();
  registering = !registering;
  $("title").textContent = $("go").textContent = registering ? "Create account" : "Log in";
  $("toggle").textContent = registering ? "Already have an account? Log in" : "New here? Create an account";
  $("error").textContent = "";
});

const API = window.DERMALENS_API ?? "http://127.0.0.1:8000";

$("auth").addEventListener("submit", async (event) => {
  event.preventDefault();
  $("error").textContent = "";
  try {
    const response = await fetch(`${API}/${registering ? "register" : "login"}`,
      { method: "POST", body: new FormData(event.target) });
    const isJson = (response.headers.get("content-type") || "").includes("application/json");
    const data = isJson ? await response.json() : null;
    if (!response.ok) {
      throw new Error(
        data && typeof data.detail === "string" ? data.detail : `Request failed (${response.status})`
      );
    }
    sessionStorage.setItem("token", data.token);
    location.href = "index.html";
  } catch (error) {
    $("error").textContent = error instanceof TypeError
      ? "Cannot reach the server. Is the backend running?" : error.message;
  }
});