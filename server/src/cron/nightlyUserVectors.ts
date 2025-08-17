/**
 * Nightly User Vector Refresh
 * ---------------------------
 * Updates user profile vectors based on recent interactions.
 *
 * Functions:
 * - refreshUserVectors: Main function that processes all active users
 * - delay: Helper function for request throttling
 */

import { pool } from "../db";
import axios from "axios";
import { config } from "../config";

// Configuration constants
const DAYS_LOOKBACK = 7;
const MAX_ARTICLES_PER_USER = 50;
const CALL_DELAY_MS = 200;
const MIN_QUALIFIED_DWELL_MS = 0;

type Item = {
  id: string; // article id (uuid)
  ts: number; // interaction start time (epoch seconds)
  dwell_ms: number; // dwell time in ms
};

/**
 * Adds delay between requests
 * @desc Helper function for request throttling
 * @param {number} ms - Milliseconds to wait
 * @returns {Promise} Resolves after specified delay
 */
async function delay(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Updates user profile vectors
 * @desc Processes active users and updates their vectors in GenAI backend
 * @returns {Promise<void>} Resolves when all users are processed
 */
export async function refreshUserVectors() {
  console.log("Starting nightly user vector refresh...");

  // Find active users
  const users = await pool.query(
    `SELECT DISTINCT user_id
       FROM user_interactions
      WHERE created_at >= NOW() - INTERVAL '${DAYS_LOOKBACK} days'`
  );

  console.log(`Found ${users.rows.length} active users`);

  let successCount = 0;
  let failCount = 0;

  // Process each user
  for (const { user_id } of users.rows) {
    const interactions = await pool.query(
      `SELECT article_id,
              EXTRACT(EPOCH FROM created_at) AS ts,
              dwell_ms
         FROM user_interactions
        WHERE user_id = $1
        ORDER BY created_at DESC
        LIMIT $2`,
      [user_id, MAX_ARTICLES_PER_USER]
    );

    const items: Item[] = (interactions.rows || [])
      .map((r: { article_id: string; ts: number; dwell_ms: number }) => ({
        id: r.article_id,
        ts: Math.floor(r.ts),
        dwell_ms: Math.max(0, Math.trunc(r.dwell_ms ?? 0)),
      }))
      .filter((it) => it.dwell_ms >= MIN_QUALIFIED_DWELL_MS);

    if (items.length === 0) {
      console.log(`Skipping ${user_id} — no qualified interactions`);
      continue;
    }

    try {
      await axios.post(`${config.genaiUrl}/user/update`, {
        userId: user_id,
        items,
      });
      console.log(`Refreshed vector for ${user_id} (${items.length} items)`);
      successCount++;
    } catch (err: any) {
      console.error(
        `Failed to refresh ${user_id}:`,
        err?.response?.data || err.message
      );
      failCount++;
    }

    await delay(CALL_DELAY_MS);
  }

  console.log(
    `Nightly refresh complete. Success: ${successCount}, Failed: ${failCount}`
  );
}

// Manual execution handler
if (require.main === module) {
  refreshUserVectors().catch((err) => {
    console.error("Error refreshing user vectors:", err);
    process.exit(1);
  });
}
