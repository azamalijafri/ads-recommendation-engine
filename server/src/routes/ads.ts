// routes/ads.ts
import { Router } from "express";
import { config } from "../config";
import axios from "axios";
import { pool } from "../db";
import { softAuth, AuthRequest } from "../middlewares/softAuth";
import { redis } from "../redis"; // optional if you want cache

const router = Router();

router.get("/", softAuth, async (req: AuthRequest, res) => {
  try {
    const { contextArticleId } = req.query as { contextArticleId?: string };
    const kNum = Number(req.query.k);
    const k = Number.isFinite(kNum) && kNum > 0 ? Math.min(20, kNum) : 4;

    const userId = req.user?.id || null;
    // Optional cache
    const cacheKey = userId
      ? `ads:rec:user:${userId}:${k}`
      : `ads:rec:anon:${k}`;

    // Optional read cache
    // if (userId) {
    //   const cached = await redis.get(cacheKey);
    //   if (cached) {
    //     const ids: string[] = JSON.parse(cached) || [];
    //     if (!ids.length) return res.json([]);
    //     const { rows } = await pool.query(
    //       "SELECT * FROM ads WHERE id = ANY($1::uuid[])",
    //       [ids]
    //     );
    //     return res.json(rows);
    //   }
    // }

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
      // Optional write cache empty
      if (userId) await redis.setex(cacheKey, 90, JSON.stringify([]));
      return res.json([]);
    }

    const { rows } = await pool.query(
      "SELECT * FROM ads WHERE id = ANY($1::uuid[])",
      [ids]
    );

    // Optional write cache
    if (userId) await redis.setex(cacheKey, 90, JSON.stringify(ids));

    return res.json(rows);
  } catch (err: any) {
    console.error("GET /ads error:", err?.message || err);
    return res.json([]);
  }
});

export default router;
