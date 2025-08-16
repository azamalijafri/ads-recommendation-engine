import { pool } from "../db";
import { initQueue, publishMessage } from "../queue";
import { articles } from "./articlesData";
import { ads } from "./adsData";

async function seed() {
  console.log("🌱 Starting seed…");
  await initQueue();

  // Insert ARTICLES
  for (const art of articles) {
    const res = await pool.query(
      "INSERT INTO articles (title, content, tags) VALUES ($1, $2, $3) RETURNING id, title, content, tags",
      [art.title, art.content, art.tags]
    );
    const row = res.rows[0];
    await publishMessage("content.embed.upsert", {
      type: "article",
      id: row.id,
      text: `${row.title}\n${row.content}\n${row.tags.join(",")}`,
      metadata: { tags: row.tags },
    });
  }

  // Insert ADS
  for (const ad of ads) {
    const res = await pool.query(
      "INSERT INTO ads (image, link, tags) VALUES ($1, $2, $3) RETURNING id, tags",
      [ad.image, ad.link, ad.tags]
    );
    const row = res.rows[0];
    await publishMessage("content.embed.upsert", {
      type: "ad",
      id: row.id,
      text: `${row.tags.join(",")}`,
      metadata: { tags: row.tags },
    });
  }

  console.log(
    `✅ Seed complete — ${articles.length} articles & ${ads.length} ads inserted`
  );
  process.exit(0);
}

seed().catch((err) => {
  console.error("❌ Seed error:", err);
  process.exit(1);
});
