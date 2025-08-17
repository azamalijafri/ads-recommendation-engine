/**
 * PostgreSQL Database Pool
 *
 * Creates and exports a singleton connection pool for PostgreSQL.
 *
 * Features:
 * - Shared connection pool for all database queries
 * - Initial connection test on startup
 * - Configurable pool settings
 *
 * Environment:
 * - Requires config.dbUrl connection string
 *
 * Usage Example:
 *   import { pool } from './db';
 *   const { rows } = await pool.query('SELECT * FROM users');
 */

import { Pool } from "pg";
import { config } from "./config";

/**
 * PostgreSQL connection pool instance
 *
 * Configuration:
 * - Connection URL from config.dbUrl
 * - Default pool settings
 * - Optional SSL configuration for production
 */
export const pool = new Pool({
  connectionString: config.dbUrl,
});

// Verify connection on startup
pool
  .connect()
  .then((client) => {
    console.log("PostgreSQL connected");
    client.release();
  })
  .catch((err) => console.error("Postgres connection error", err));
