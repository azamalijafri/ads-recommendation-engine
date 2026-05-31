/**
 * Auth Routes
 * -----------
 * Handles user authentication including signup and login.
 *
 * Functions:
 * - POST /auth/signup: Create new user account
 * - POST /auth/login: Authenticate user and return JWT
 */

import { Router } from "express";
import { pool } from "../db";
import bcrypt from "bcrypt";
import jwt from "jsonwebtoken";
import { config } from "../config";

const router = Router();

/**
 * Create new user account
 * @desc Registers user with hashed password
 * @param {string} username - Unique username
 * @param {string} password - User password (will be hashed)
 * @returns {Object} User ID and username or error
 */
router.post("/signup", async (req, res) => {
  const { username, password } = req.body as {
    username?: string;
    password?: string;
  };

  if (!username || !password) {
    return res
      .status(400)
      .json({ error: "username and password are required" });
  }

  try {
    const hash = await bcrypt.hash(password, 10);
    const result = await pool.query(
      "INSERT INTO users(username, password_hash) VALUES($1, $2) RETURNING id, username",
      [username, hash]
    );

    return res.json(result.rows[0]);
  } catch (err: any) {
    const msg = err?.message || String(err);
    if (msg.includes("duplicate key") || msg.includes("unique")) {
      return res.status(409).json({ error: "username already exists" });
    }
    console.error("Error during signup:", err);
    return res.status(500).json({ error: "Internal Server Error" });
  }
});

/**
 * Authenticate user and return JWT
 * @desc Verifies credentials and returns signed token
 * @param {string} username - Registered username
 * @param {string} password - User password
 * @returns {Object} JWT token or error
 */
router.post("/login", async (req, res) => {
  const { username, password } = req.body as {
    username?: string;
    password?: string;
  };

  if (!username || !password) {
    return res
      .status(400)
      .json({ error: "username and password are required" });
  }

  try {
    const result = await pool.query("SELECT * FROM users WHERE username=$1", [
      username,
    ]);

    if (!result.rows.length) {
      return res.status(401).json({ error: "Invalid credentials" });
    }

    const user = result.rows[0];
    const valid = await bcrypt.compare(password, user.password_hash);
    if (!valid) {
      return res.status(401).json({ error: "Invalid credentials" });
    }

    const token = jwt.sign({ id: user.id, username }, config.jwtSecret, {
      expiresIn: "7d",
    });
    return res.json({ token });
  } catch (err) {
    console.error("Error during login:", err);
    return res.status(500).json({ error: "Internal Server Error" });
  }
});

export default router;
