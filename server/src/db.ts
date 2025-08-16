import { Pool } from "pg";
import { config } from "./config";

export const pool = new Pool({
  connectionString: config.dbUrl,
});

pool
  .connect()
  .then((client) => {
    console.log("✅ PostgreSQL connected");
    client.release();
  })
  .catch((err) => console.error("❌ Postgres connection error", err));
