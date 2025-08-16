import amqp from "amqplib";
import { config } from "./config";

let channel: amqp.Channel;

export const initQueue = async () => {
  const conn = await amqp.connect(config.rabbitUrl);
  channel = await conn.createChannel();
  await channel.assertQueue("content.embed.upsert");
  await channel.assertQueue("events.user.view");
  console.log("✅ RabbitMQ connected & queues ready");
};

export const publishMessage = (queue: string, msg: any) => {
  if (!channel) throw new Error("RabbitMQ not initialized");
  channel.sendToQueue(queue, Buffer.from(JSON.stringify(msg)));
};
