/**
 * RabbitMQ Messaging Utilities
 *
 * Provides connection and message publishing for RabbitMQ queues.
 *
 * Features:
 * - Queue initialization
 * - Message publishing
 * - Connection management
 *
 * Queues:
 * - content.embed.upsert: For content embedding/indexing
 * - events.user.view: For user interaction tracking
 *
 * Dependencies:
 * - Requires config.rabbitUrl connection string
 */

import amqp from "amqplib";
import { config } from "./config";

let channel: amqp.Channel;

/**
 * Initialize RabbitMQ connection and queues
 *
 * @throws Error if connection fails
 *
 * Example:
 *   await initQueue();
 */
export const initQueue = async () => {
  const conn = await amqp.connect(config.rabbitUrl);
  channel = await conn.createChannel();

  await channel.assertQueue("content.embed.upsert");
  await channel.assertQueue("events.user.view");

  console.log("RabbitMQ connected");

  conn.on("error", (e) => console.error("RabbitMQ error:", e));
  conn.on("close", () => console.error("RabbitMQ connection closed"));
};

/**
 * Publish message to specified queue
 *
 * @param queue - Target queue name
 * @param msg - JSON-serializable message payload
 * @throws Error if queue not initialized
 *
 * Example:
 *   publishMessage("content.embed.upsert", { id: "123", type: "article" });
 */
export const publishMessage = (queue: string, msg: any) => {
  if (!channel) throw new Error("RabbitMQ not initialized");
  channel.sendToQueue(queue, Buffer.from(JSON.stringify(msg)));
};
