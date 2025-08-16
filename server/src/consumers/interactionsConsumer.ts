import amqp from "amqplib";
import { config } from "../config";
import { pool } from "../db";

const QUEUE = "events.user.view";

export async function startInteractionsConsumer() {
  // Connect and channel
  const conn = await amqp.connect(config.rabbitUrl);
  const channel = await conn.createChannel();

  // Declare the queue (idempotent)
  await channel.assertQueue(QUEUE, { durable: true });

  // Process up to N messages in parallel
  channel.prefetch(10);

  console.log(`👂 Interactions consumer listening on "${QUEUE}"`);

  // Graceful shutdown
  const shutdown = async () => {
    try {
      console.log("Shutting down interactions consumer...");
      await channel.close().catch(() => {});
      await conn.close().catch(() => {});
      process.exit(0);
    } catch {
      process.exit(1);
    }
  };
  process.on("SIGINT", shutdown);
  process.on("SIGTERM", shutdown);

  channel.consume(
    QUEUE,
    async (msg) => {
      if (!msg) return;
      try {
        const raw = msg.content.toString();
        const payload = JSON.parse(raw);

        // Expected: { userId: string, articleId: string, ts?: number }
        const { userId, articleId, ts } = payload || {};

        if (!userId || !articleId) {
          console.warn("Skipping invalid interaction payload:", payload);
          channel.ack(msg);
          return;
        }

        // Insert into Postgres; if ts provided (epoch seconds), use it
        if (typeof ts === "number" && Number.isFinite(ts)) {
          await pool.query(
            "INSERT INTO user_interactions(user_id, article_id, created_at) VALUES($1, $2, to_timestamp($3))",
            [userId, articleId, ts]
          );
        } else {
          await pool.query(
            "INSERT INTO user_interactions(user_id, article_id) VALUES($1, $2)",
            [userId, articleId]
          );
        }

        const logTs = ts ? new Date(ts * 1000) : new Date();
        console.log(
          `[${logTs.toISOString()}] User ${userId} interacted with article ${articleId}`
        );

        channel.ack(msg);
      } catch (err) {
        console.error("Error processing interaction:", err);

        // Avoid infinite redelivery loops:
        // - nack with requeue=false sends the message to dead-letter (if configured) or drops it.
        channel.nack(msg, false, false);
      }
    },
    { noAck: false }
  );

  // Connection error handlers
  conn.on("error", (e) => console.error("RabbitMQ connection error:", e));
  conn.on("close", () => console.error("RabbitMQ connection closed"));
}
