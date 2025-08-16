import "dotenv/config";

export const config = {
  port: process.env.PORT || 3000,
  dbUrl: process.env.DATABASE_URL!,
  redisUrl: process.env.REDIS_URL!,
  rabbitUrl: process.env.RABBITMQ_URL!,
  jwtSecret: process.env.JWT_SECRET!,
  genaiUrl: process.env.GENAI_BASE_URL!,
  cacheTtl: parseInt(process.env.CACHE_TTL_SECONDS || "90", 10),
};
