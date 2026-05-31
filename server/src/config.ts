import "dotenv/config";

function requireEnv(name: string): string {
  const val = process.env[name];
  if (!val) {
    console.error(`FATAL: Missing required environment variable: ${name}`);
    process.exit(1);
  }
  return val;
}

export const config = {
  port: parseInt(process.env.PORT || "3000", 10),
  dbUrl: requireEnv("DATABASE_URL"),
  redisUrl: requireEnv("REDIS_URL"),
  rabbitUrl: requireEnv("RABBITMQ_URL"),
  jwtSecret: requireEnv("JWT_SECRET"),
  genaiUrl: requireEnv("GENAI_BASE_URL"),
  cacheTtl: parseInt(process.env.CACHE_TTL_SECONDS || "90", 10),
};
