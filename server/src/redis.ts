/**
 * Redis Client Initialization
 *
 * Creates and exports a singleton Redis client instance.
 *
 * Features:
 * - Shared Redis connection for caching and queues
 * - Connection status logging
 * - Automatic reconnection with backoff
 *
 * Environment:
 * - Requires config.redisUrl connection string
 *
 * Usage Example:
 *   import { redis } from './redis';
 *   await redis.set('key', 'value');
 *   const value = await redis.get('key');
 */

import Redis from "ioredis";
import { config } from "./config";

/**
 * Singleton Redis client instance
 *
 * Configuration:
 * - Connection URL from config.redisUrl
 * - Automatic reconnection enabled
 * - Default timeout/retry settings
 */
export const redis = new Redis(config.redisUrl);

// Connection event handlers
redis.on("connect", () => console.log("Redis connected"));
redis.on("error", (err) => console.error("Redis error:", err));
