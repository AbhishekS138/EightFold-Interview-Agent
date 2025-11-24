// backend/server.js
// Simple Express API that proxies to the Python microservice.
// Coded by Abhishek Sahoo

import express from "express";
import cors from "cors";
import interviewRouter from "./routes/interview.js";

const app = express();
app.use(cors());
app.use(express.json());

// mount interview routes
app.use("/api/interview", interviewRouter);

const PORT = process.env.PORT || 5000;
app.listen(PORT, () => {
  console.log(`Express API listening at http://localhost:${PORT}`);
});