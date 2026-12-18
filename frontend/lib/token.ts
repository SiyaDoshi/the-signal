import "server-only";
import { createHash, createHmac, randomBytes } from "node:crypto";

const secret = () => process.env.SUBSCRIPTION_SECRET || "";
export const hasSecret = () => secret().length > 0;
/** Same scheme as the Python sender: HMAC-SHA256(secret, email). */
export function readerToken(email: string) {
  return secret() ? createHmac("sha256", secret()).update(email).digest("hex") : randomBytes(32).toString("hex");
}
export const tokenHash = (token: string) => createHash("sha256").update(token).digest("hex");
export const validToken = (t: unknown): t is string => typeof t === "string" && /^[a-f0-9]{64}$/.test(t);
