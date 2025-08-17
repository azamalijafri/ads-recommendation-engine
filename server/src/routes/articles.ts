/**
 * Articles Routes
 * ---------------
 * CRUD endpoints for managing and fetching articles.
 *
 * Functions:
 * - GET /articles: List articles with pagination
 * - GET /articles/:id: Fetch single article by ID
 * - POST /articles: Create new article and publish embed event
 */

import { Router } from "express";
import { pool } from "../db";
import { publishMessage } from "../queue";

const router = Router();

/**
 * List articles with pagination
 * @desc Returns paginated list of articles ordered by creation date
 * @param {number} [limit] - Number of articles to return (default: 10, max: 50)
 * @param {number} [offset] - Pagination offset (default: 0)
 * @returns {Object} Paginated response with total count and article data
 */
router.get("/", async (req, res) => {
  const limit = parseInt(req.query.limit as string) || 10;
  const offset = parseInt(req.query.offset as string) || 0;

  const safeLimit = Math.min(Math.max(limit, 1), 50);
  const safeOffset = Math.max(offset, 0);

  try {
    const result = await pool.query(
      "SELECT * FROM articles ORDER BY created_at DESC LIMIT $1 OFFSET $2",
      [safeLimit, safeOffset]
    );
    const countResult = await pool.query("SELECT COUNT(*) FROM articles");
    const total = parseInt(countResult.rows[0].count, 10);

    res.json({
      total,
      limit: safeLimit,
      offset: safeOffset,
      data: result.rows,
    });
  } catch (err) {
    console.error("Error fetching paginated articles:", err);
    res.status(500).json({ error: "Internal Server Error" });
  }
});

/**
 * Get single article by ID
 * @desc Returns a single article by its UUID
 * @param {string} id - Article UUID
 * @returns {Object} Article data or 404 if not found
 */
router.get("/:id", async (req, res) => {
  try {
    const result = await pool.query("SELECT * FROM articles WHERE id = $1", [
      req.params.id,
    ]);
    if (!result.rows.length) return res.sendStatus(404);
    res.json(result.rows[0]);
  } catch (err) {
    console.error("Error fetching article:", err);
    res.status(500).json({ error: "Internal Server Error" });
  }
});

/**
 * Create new article
 * @desc Creates article and publishes embed event for Gen-AI indexing
 * @param {string} title - Article title
 * @param {string} content - Article content
 * @param {string[]} tags - Article tags
 * @returns {Object} Created article data
 */
router.post("/", async (req, res) => {
  const { title, content, tags } = req.body as {
    title?: string;
    content?: string;
    tags?: string[];
  };

  if (!title || !content || !Array.isArray(tags)) {
    return res
      .status(400)
      .json({ error: "title, content, and tags[] are required" });
  }

  try {
    const result = await pool.query(
      "INSERT INTO articles(title, content, tags) VALUES($1, $2, $3) RETURNING *",
      [title, content, tags]
    );
    const created = result.rows[0];

    try {
      const textPayload = `${title}\n${content}\n${(tags || []).join(",")}`;
      await publishMessage("content.embed.upsert", {
        type: "article",
        id: created.id,
        text: textPayload,
        metadata: { tags },
      });
    } catch (pubErr) {
      console.error("Failed to publish embed-upsert message:", pubErr);
    }

    res.json(created);
  } catch (err) {
    console.error("Error creating article:", err);
    res.status(500).json({ error: "Internal Server Error" });
  }
});

export default router;
