// frontend/src/api.js
// Minimal API client talking to Express backend (proxied to Python service).
// Coded by Abhishek Sahoo

const BASE = import.meta.env.VITE_BACKEND_URL || "http://localhost:5000/api/interview";

export async function startInterview(role = "software_engineer", name = "") {
  const res = await fetch(`${BASE}/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ role, name }),
  });
  if (!res.ok) throw new Error("startInterview failed");
  return res.json();
}

export async function sendAnswer(answer) {
  const res = await fetch(`${BASE}/answer`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ answer }),
  });
  if (!res.ok) throw new Error("sendAnswer failed");
  return res.json();
}

export async function getFeedback() {
  const res = await fetch(`${BASE}/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({}),
  });
  if (!res.ok) throw new Error("getFeedback failed");
  return res.json();
}

export async function endInterview() {
  const res = await fetch(`${BASE}/end`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("endInterview failed");
  return res.json();
}
