/**
 * HTTP Server Bootstrap
 *
 * Sets up Express application with routes and middleware.
 *
 * Functions:
 * - Server initialization with Express and middleware
 * - Route mounting for application features
 * - Queue initialization before server start
 *
 * Environment:
 * - Uses config from ./config
 * - Requires queue initialization from ./queue
 *
 * Routes:
 * - /auth: Authentication routes
 * - /articles: Article management
 * - /ads: Ad management
 * - /interactions: User interaction tracking
 */

import express from "express";
import cors from "cors";
import { config } from "./config";
import { initQueue } from "./queue";
import authRoutes from "./routes/auth";
import articlesRoutes from "./routes/articles";
import adsRoutes from "./routes/ads";
import interactionsRoutes from "./routes/interactions";

// Initialize Express application
const app = express();

// Apply middleware
app.use(cors());
app.use(express.json());

// Mount routes
app.use("/auth", authRoutes);
app.use("/articles", articlesRoutes);
app.use("/ads", adsRoutes);
app.use("/interactions", interactionsRoutes);

/**
 * Start the server after initializing dependencies
 */
(async () => {
  try {
    await initQueue();

    app.listen(config.port, () => {
      console.log(`Server running on http://localhost:${config.port}`);
    });
  } catch (err) {
    console.error("Server startup failed:", err);
    process.exit(1);
  }
})();
