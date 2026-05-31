/**
 * Interactions Routes
 * ------------------
 * Handles user interaction tracking and analytics.
 *
 * Functions:
 * - POST /interactions: Track user article views and dwell time
 */

import { Router } from "express";
import { publishMessage } from "../queue";
import { softAuth, AuthRequest } from "../middlewares/softAuth";

const router = Router();

const MAX_DWELL_MS = 2 * 60 * 60 * 1000; // 2h

/**
 * Track user article interaction
 * @desc Records article views and dwell time for analytics
 * @param {string} userId - User ID (from JWT or body)
 * @param {string} articleId - Article ID being viewed
 * @param {number} [ts] - Optional timestamp (defaults to current time)
 * @param {number} [dwell_ms] - Optional dwell time in milliseconds
 * @returns {Object} Status object or error
 */
router.post("/", softAuth, async (req: AuthRequest, res) => {
  try {
    const userId = req.user?.id as string | undefined;
    if (!userId) {
      return res
        .status(401)
        .json({ error: "Authentication required" });
    }
    const articleId =
      (req.body.articleId as string | undefined) ||
      (req.body.article_id as string | undefined);
    const tsRaw = req.body.ts;
    const dwellRaw = req.body.dwell_ms ?? req.body.dwellMs;

    if (!articleId) {
      return res
        .status(400)
        .json({ error: "articleId is required" });
    }

    const tsNum = Number(tsRaw);
    const ts = Number.isFinite(tsNum) ? tsNum : Math.floor(Date.now() / 1000);

    let dwell_ms_num = Number(dwellRaw);
    let dwell_ms =
      Number.isFinite(dwell_ms_num) && dwell_ms_num > 0
        ? Math.trunc(dwell_ms_num)
        : 0;
    if (dwell_ms > MAX_DWELL_MS) dwell_ms = MAX_DWELL_MS;

    await publishMessage("events.user.view", {
      userId,
      articleId,
      ts,
      dwell_ms,
    });

    return res.json({ status: "ok" });
  } catch (e) {
    console.error("Interactions route error:", e);
    return res.status(500).json({ error: "Internal Server Error" });
  }
});

export default router;
