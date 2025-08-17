/**
 * Interactions Consumer
 * --------------------
 * Processes user interaction events from RabbitMQ and stores them in Postgres.
 *
 * Functions:
 * - startInteractionsConsumer: Initializes and runs the message consumer
 */

import amqp from "amqplib";
import { config } from "../config";
import { pool } from "../db";

const QUEUE = "events.user.view";
const MAX_DWELL_MS = 2 * 60 * 60 * 1000;

/**
 * Starts the interactions message consumer
 * @desc Listens to RabbitMQ queue and processes interaction events
 * @returns {Promise<void>} Resolves when consumer starts successfully
 */
export async function startInteractionsConsumer() {
  const conn = await amqp.connect(config.rabbitUrl);
  const channel = await conn.createChannel();

  await channel.assertQueue(QUEUE, { durable: true });
  channel.prefetch(10);

  console.log(`Interactions consumer listening on "${QUEUE}"`);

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

        const { userId, articleId } = payload || {};
        let ts = payload?.ts;
        let dwell_ms = payload?.dwell_ms;

        if (!userId || !articleId) {
          console.warn("Skipping invalid interaction payload:", payload);
          channel.ack(msg);
          return;
        }

        if (typeof ts !== "number" || !Number.isFinite(ts)) {
          ts = Math.floor(Date.now() / 1000);
        }

        if (
          typeof dwell_ms !== "number" ||
          !Number.isFinite(dwell_ms) ||
          dwell_ms < 0
        ) {
          dwell_ms = 0;
        } else if (dwell_ms > MAX_DWELL_MS) {
          dwell_ms = MAX_DWELL_MS;
        }

        await pool.query(
          `INSERT INTO user_interactions (user_id, article_id, dwell_ms, created_at)
           VALUES ($1::uuid, $2::uuid, $3::int, to_timestamp($4))`,
          [userId, articleId, Math.trunc(dwell_ms), ts]
        );

        const logTs = new Date(ts * 1000);
        console.log(
          `[${logTs.toISOString()}] user=${userId} article=${articleId} dwell_ms=${dwell_ms}`
        );

        channel.ack(msg);
      } catch (err) {
        console.error("Error processing interaction:", err);
        channel.nack(msg, false, false);
      }
    },
    { noAck: false }
  );

  conn.on("error", (e) => console.error("RabbitMQ connection error:", e));
  conn.on("close", () => console.error("RabbitMQ connection closed"));
}
