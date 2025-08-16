import { Router } from "express";
import { pool } from "../db";
import bcrypt from "bcrypt";
import jwt from "jsonwebtoken";
import { config } from "../config";

const router = Router();

router.post("/signup", async (req, res) => {
  const { username, password } = req.body;
  const hash = await bcrypt.hash(password, 10);
  const user = await pool.query(
    "INSERT INTO users(username, password_hash) VALUES($1, $2) RETURNING id, username",
    [username, hash]
  );
  res.json(user.rows[0]);
});

router.post("/login", async (req, res) => {
  const { username, password } = req.body;
  const user = await pool.query("SELECT * FROM users WHERE username=$1", [
    username,
  ]);
  if (!user.rows.length)
    return res.status(401).json({ error: "Invalid credentials" });

  const valid = await bcrypt.compare(password, user.rows[0].password_hash);
  if (!valid) return res.status(401).json({ error: "Invalid credentials" });

  const token = jwt.sign({ id: user.rows[0].id, username }, config.jwtSecret);
  res.json({ token });
});

export default router;
