import { Router } from "express";
import { pool } from "../db";
import { publishMessage } from "../queue";

const router = Router();

// GET /articles?limit=10&offset=0
router.get("/", async (req, res) => {
  // Parse query params, with sensible defaults
  const limit = parseInt(req.query.limit as string) || 10;
  const offset = parseInt(req.query.offset as string) || 0;

  // Ensure bounds
  const safeLimit = Math.min(Math.max(limit, 1), 50); // 1..50
  const safeOffset = Math.max(offset, 0);

  try {
    const result = await pool.query(
      "SELECT * FROM articles ORDER BY created_at DESC LIMIT $1 OFFSET $2",
      [safeLimit, safeOffset]
    );

    // Optional: Get total count so the frontend can build page controls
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

// GET /articles/:id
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

// POST /articles
router.post("/", async (req, res) => {
  const { title, content, tags } = req.body;

  try {
    const result = await pool.query(
      "INSERT INTO articles(title, content, tags) VALUES($1, $2, $3) RETURNING *",
      [title, content, tags]
    );

    // Publish embed event for Gen-AI
    publishMessage("content.embed.upsert", {
      type: "article",
      id: result.rows[0].id,
      text: `${title}\n${content}\n${tags.join(",")}`,
      metadata: { tags },
    });

    res.json(result.rows[0]);
  } catch (err) {
    console.error("Error creating article:", err);
    res.status(500).json({ error: "Internal Server Error" });
  }
});

export default router;
