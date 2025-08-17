/**
 * Ads Routes
 * ----------
 * Handles ad recommendation requests and serves ranked ads based on user context.
 *
 * Functions:
 * - GET /ads: Returns recommended ads for the current user/context
 */

import { Router } from "express";
import { config } from "../config";
import axios from "axios";
import { pool } from "../db";
import { softAuth, AuthRequest } from "../middlewares/softAuth";
import { redis } from "../redis";

const router = Router();

/**
 * Retrieves recommended ads for user/context
 * @desc Gets personalized ad recommendations from GenAI backend and resolves to full ad records
 * @param {string} [contextArticleId] - Optional context article ID for contextual recommendations
 * @param {number} [k] - Number of ads to return (default: 4, max: 20)
 * @returns {Promise<Array>} Array of ad records or empty array on error
 */
router.get("/", softAuth, async (req: AuthRequest, res) => {
  try {
    const { contextArticleId } = req.query as { contextArticleId?: string };
    const kNum = Number(req.query.k);
    const k = Number.isFinite(kNum) && kNum > 0 ? Math.min(20, kNum) : 4;
    const userId = req.user?.id || null;
    const cacheKey = userId
      ? `ads:rec:user:${userId}:${k}${
          contextArticleId ? `:ctx:${contextArticleId}` : ""
        }`
      : `ads:rec:anon:${k}${
          contextArticleId ? `:ctx:${contextArticleId}` : ""
        }`;
    const disableRedis = false;

    if (userId && !disableRedis) {
      const cached = await redis.get(cacheKey);
      if (cached) {
        const ids: string[] = JSON.parse(cached) || [];
        if (!ids.length) {
          return res.json([]);
        }
        const { rows } = await pool.query(
          "SELECT * FROM ads WHERE id = ANY($1::uuid[])",
          [ids]
        );
        return res.json(rows);
      }
    }

    const body: any = {
      userId,
      contextArticleId: contextArticleId || null,
      k,
    };

    const { data } = await axios.post(
      `${config.genaiUrl}/ads/recommend`,
      body,
      { timeout: 20_000 }
    );

    const ids: string[] = Array.isArray(data?.ads) ? data.ads : [];
    if (!ids.length) {
      if (userId) await redis.setex(cacheKey, 30, JSON.stringify([]));
      return res.json([]);
    }

    const { rows } = await pool.query(
      "SELECT * FROM ads WHERE id = ANY($1::uuid[])",
      [ids]
    );

    if (userId) await redis.setex(cacheKey, 30, JSON.stringify(ids));
    return res.json(rows);
  } catch (err: any) {
    console.error("GET /ads error:", err?.message || err);
    return res.json([]);
  }
});

export default router;
