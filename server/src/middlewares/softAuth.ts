import { Request, Response, NextFunction } from "express";
import jwt from "jsonwebtoken";
import { config } from "../config";

export interface AuthRequest extends Request {
  user?: { id: string; username: string };
}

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
      // ignore invalid token; treat as anonymous
    }
  }
  next();
}
