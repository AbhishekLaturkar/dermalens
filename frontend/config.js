// Set your deployed backend URL here (no trailing slash), e.g. "https://dermalens-api.onrender.com"
const PROD_API_URL = "https://dermalens-api-production.up.railway.app";

const isLocal = ["localhost", "127.0.0.1"].includes(window.location.hostname);
window.DERMALENS_API = isLocal ? "http://127.0.0.1:8000" : PROD_API_URL.replace(/\/+$/, "");
