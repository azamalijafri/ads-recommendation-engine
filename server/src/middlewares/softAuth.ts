import { Request, Response, NextFunction } from "express";
import jwt from "jsonwebtoken";
import { config } from "../config";

export interface AuthRequest extends Request {
  user?: { id: string; username: string };
}

/**
 * Auth Middleware
 * ---------------
 * Handles JWT authentication with soft failure mode.
 *
 * Functions:
 * - softAuth: Optional authentication that attaches user if valid token exists
 */

/**
 * Soft authentication middleware
 * @desc Verifies JWT if present and attaches user to request
 * @param {Request} req - Express request object
 * @param {Response} _res - Express response object
 * @param {NextFunction} next - Express next function
 * @returns {void} Calls next() with optional user context
 */
export function softAuth(req: AuthRequest, _res: Response, next: NextFunction) {
  const authHeader = req.headers.authorization;

  if (authHeader?.startsWith("Bearer ")) {
    const token = authHeader.split(" ")[1];
    try {
      const decoded = jwt.verify(token, config.jwtSecret) as {
        id: string;
        username: string;
      };
      req.user = { id: decoded.id, username: decoded.username };
    } catch {
      // Silently ignore invalid tokens
    }
  }

  next();
}
