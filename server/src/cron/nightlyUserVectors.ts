/**
 * Nightly cron job to refresh all user vectors from recent interactions.
 * Run manually: npx ts-node src/cron/nightlyUserVectors.ts
 * Or schedule with node-cron.
 */

import { pool } from "../db";
import axios from "axios";
import { config } from "../config";

// How many days of interactions to consider
const DAYS_LOOKBACK = 7;
// Limit per user
const MAX_ARTICLES_PER_USER = 50;
// Small delay between calls to avoid overloading Gen‑AI service
const CALL_DELAY_MS = 200;

async function delay(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function refreshUserVectors() {
  console.log("🕛 Starting nightly user vector refresh...");

  // Find active users in last N days
  const users = await pool.query(
    `SELECT DISTINCT user_id
     FROM user_interactions
     WHERE created_at >= NOW() - INTERVAL '${DAYS_LOOKBACK} days'`
  );

  console.log(`Found ${users.rows.length} active users`);

  let successCount = 0;
  let failCount = 0;

  for (const { user_id } of users.rows) {
    // Fetch their last N interactions (article_id + timestamp)
    const interactions = await pool.query(
      `SELECT article_id, EXTRACT(EPOCH FROM created_at) as ts
       FROM user_interactions
       WHERE user_id = $1
       ORDER BY created_at DESC
       LIMIT $2`,
      [user_id, MAX_ARTICLES_PER_USER]
    );

    const articleIds = interactions.rows.map((r) => r.article_id);
    const timestamps = interactions.rows.map((r) => Math.floor(r.ts));

    if (articleIds.length === 0) {
      console.log(`⚪ Skipping ${user_id} — no recent interactions`);
      continue;
    }

    try {
      await axios.post(`${config.genaiUrl}/user/update`, {
        userId: user_id,
        articleIds,
        timestamps,
      });
      console.log(
        `✅ Refreshed vector for ${user_id} (${articleIds.length} articles)`
      );
      successCount++;
    } catch (err: any) {
      console.error(
        `❌ Failed to refresh ${user_id}:`,
        err?.response?.data || err.message
      );
      failCount++;
    }

    // Optional backoff delay
    await delay(CALL_DELAY_MS);
  }

  console.log(
    `🏁 Nightly refresh complete. Success: ${successCount}, Failed: ${failCount}`
  );
}

// If running manually
if (require.main === module) {
  refreshUserVectors().catch((err) => {
    console.error("Error refreshing user vectors:", err);
    process.exit(1);
  });
}

export { refreshUserVectors };
