import express from "express";
import cors from "cors";
import { config } from "./config";
import { initQueue } from "./queue";
import authRoutes from "./routes/auth";
import articlesRoutes from "./routes/articles";
import adsRoutes from "./routes/ads";
import interactionsRoutes from "./routes/interactions";

const app = express();
app.use(cors());
app.use(express.json());

// Routes
app.use("/auth", authRoutes);
app.use("/articles", articlesRoutes);
app.use("/ads", adsRoutes);
app.use("/interactions", interactionsRoutes);

(async () => {
  await initQueue();
  app.listen(config.port, () => {
    console.log(`🚀 Server running on http://localhost:${config.port}`);
  });
})();
