import { Router } from "express";
import { publishMessage } from "../queue";
import { authMiddleware, AuthRequest } from "../middlewares/authMiddleware";

const router = Router();

// Protect this route with authMiddleware
router.post("/", authMiddleware, async (req: AuthRequest, res) => {
  try {
    const userIdFromJwt = req.user?.id;
    const userId = userIdFromJwt ?? req.body.userId;
    const { articleId, ts } = req.body;

    if (!userId || !articleId) {
      return res
        .status(400)
        .json({ error: "userId and articleId are required" });
    }

    await publishMessage("events.user.view", {
      userId,
      articleId,
      ts: typeof ts === "number" ? ts : Math.floor(Date.now() / 1000),
    });

    res.json({ status: "ok" });
  } catch (e) {
    console.error("Interactions route error:", e);
    res.status(500).json({ error: "Internal Server Error" });
  }
});

export default router;
