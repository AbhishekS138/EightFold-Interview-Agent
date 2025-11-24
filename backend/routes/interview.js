// backend/routes/interview.js
// Proxy routes to the Python service (added /feedback).
// Coded by Abhishek Sahoo

import express from "express";
import axios from "axios";

const router = express.Router();
const PY_URL = process.env.PY_SERVICE || "http://127.0.0.1:8000";

router.post("/start", async (req, res) => {
  try {
    const { role, name } = req.body || {};
    const r = await axios.post(`${PY_URL}/start`, { role, name });
    res.json(r.data);
  } catch (err) {
    console.error(err?.response?.data || err.message);
    res.status(500).json({ error: err?.response?.data || err.message });
  }
});

router.post("/answer", async (req, res) => {
  try {
    const { answer } = req.body || {};
    const r = await axios.post(`${PY_URL}/answer`, { answer });
    res.json(r.data);
  } catch (err) {
    console.error(err?.response?.data || err.message);
    res.status(500).json({ error: err?.response?.data || err.message });
  }
});

router.post("/feedback", async (req, res) => {
  try {
    // fetch feedback without ending session
    const r = await axios.post(`${PY_URL}/feedback`, {});
    res.json(r.data);
  } catch (err) {
    console.error("feedback proxy error", err?.response?.data || err.message);
    res.status(500).json({ error: err?.response?.data || err.message });
  }
});

router.post("/end", async (req, res) => {
  try {
    const r = await axios.post(`${PY_URL}/end`);
    res.json(r.data);
  } catch (err) {
    console.error(err?.response?.data || err.message);
    res.status(500).json({ error: err?.response?.data || err.message });
  }
});

export default router;
