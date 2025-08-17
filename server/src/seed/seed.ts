/**
 * Seed Script
 * -----------
 * Populates database with initial content (articles + ads) and publishes embed-upsert messages
 * for Gen-AI pipeline indexing.
 *
 * Functions:
 * - seed(): Main execution function that orchestrates the seeding process
 */

import { pool } from "../db";
import { initQueue, publishMessage } from "../queue";
import { articles } from "./articlesData";
import { ads } from "./adsData";

/**
 * Orchestrates the database seeding process
 * @desc Initializes messaging system, inserts articles/ads into DB, and publishes embed messages
 * @returns {Promise<void>} Resolves when seeding completes, rejects on fatal errors
 */
async function seed() {
  console.log("Starting seed operation...");
  await initQueue();

  // Article processing
  for (const art of articles) {
    const res = await pool.query(
      "INSERT INTO articles (title, content, tags) VALUES ($1, $2, $3) RETURNING id, title, content, tags",
      [art.title, art.content, art.tags]
    );
    const row = res.rows[0];
    const text = `${row.title}\n${row.content}\n${(row.tags || []).join(",")}`;

    try {
      await publishMessage("content.embed.upsert", {
        type: "article",
        id: row.id,
        text,
        metadata: { tags: row.tags },
      });
    } catch (e) {
      console.error(
        `Failed to publish article embed-upsert for id=${row.id}:`,
        e
      );
    }
  }

  // Ad processing
  for (const ad of ads) {
    const res = await pool.query(
      "INSERT INTO ads (image, link, tags) VALUES ($1, $2, $3) RETURNING id, tags",
      [ad.image, ad.link, ad.tags]
    );
    const row = res.rows[0];
    const text = `${(row.tags || []).join(",")}`;

    try {
      await publishMessage("content.embed.upsert", {
        type: "ad",
        id: row.id,
        text,
        metadata: { tags: row.tags },
      });
    } catch (e) {
      console.error(`Failed to publish ad embed-upsert for id=${row.id}:`, e);
    }
  }

  console.log(
    `Seed completed - ${articles.length} articles & ${ads.length} ads inserted`
  );
  process.exit(0);
}

// Execute with error handling
seed().catch((err) => {
  console.error("Seed error:", err);
  process.exit(1);
});
