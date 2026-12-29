import { createHmac } from "node:crypto";
import type { Page } from "@playwright/test";

export const API_URL = process.env.E2E_API_URL ?? "http://127.0.0.1:8000";
export const FAKES_URL = process.env.E2E_FAKES_URL ?? "http://127.0.0.1:9000";
export const CSRF = { "X-Requested-With": "XploWhatsApp" };

/** RFC 6238 code (SHA-1, 6 digits, 30 s), as authenticator apps compute it. */
export function totp(base32Secret: string, at = Date.now()): string {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  let bits = "";
  for (const ch of base32Secret.replace(/=+$/, "").toUpperCase()) {
    const v = alphabet.indexOf(ch);
    if (v < 0) throw new Error("bad base32 secret");
    bits += v.toString(2).padStart(5, "0");
  }
  const key = Buffer.from(bits.match(/.{8}/g)!.map((b) => parseInt(b, 2)));
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(at / 1000 / 30)));
  const mac = createHmac("sha1", key).update(counter).digest();
  const offset = mac[mac.length - 1] & 0xf;
  const code = (mac.readUInt32BE(offset) & 0x7fffffff) % 1_000_000;
  return code.toString().padStart(6, "0");
}

export async function json<T = any>(res: Response, what: string): Promise<T> {
  const text = await res.text();
  if (!res.ok) throw new Error(`${what}: HTTP ${res.status} ${text}`);
  return (text ? JSON.parse(text) : null) as T;
}

/** Calls the API as a signed-in user. */
export async function api<T = any>(token: string, method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${API_URL}/api/v1${path}`, {
    method,
    headers: { ...CSRF, Authorization: `Bearer ${token}`, ...(body ? { "Content-Type": "application/json" } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  return json<T>(res, `${method} ${path}`);
}

export const fakes = {
  async reset(): Promise<{ waba_id: string; phone_number_id: string }> {
    return json(await fetch(`${FAKES_URL}/_control/reset`, { method: "POST" }), "reset fakes");
  },
  async meta(): Promise<{ waba_id: string; phone_number_id: string; subscribed: boolean; sent: any[] }> {
    return json(await fetch(`${FAKES_URL}/_control/meta`), "read fake Meta");
  },
  /** Queue the model's next answer. `closing` and `feedback` end the conversation politely. */
  async answer(
    provider: string,
    text: string,
    options:
      | boolean
      | { needsHuman?: boolean; closing?: "wrap_up" | "goodbye"; feedback?: { rating?: number; comment?: string } } = {},
  ): Promise<void> {
    const opts = typeof options === "boolean" ? { needsHuman: options } : options;
    await json(
      await fetch(`${FAKES_URL}/_control/ai/${provider}/answers`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text,
          needs_human: opts.needsHuman ?? false,
          closing: opts.closing ?? null,
          feedback: opts.feedback ?? null,
        }),
      }),
      "queue AI answer",
    );
  },
  async aiCalls(provider: string): Promise<any[]> {
    return json(await fetch(`${FAKES_URL}/_control/ai/${provider}/calls`), "read AI calls");
  },
  /** A customer writes to the business on WhatsApp (a signed Meta webhook). */
  async customerSays(text: string, from = { wa_id: "919812345678", name: "Priya" }): Promise<void> {
    const r = await json<{ status: number }>(
      await fetch(`${FAKES_URL}/_control/inbound`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, ...from }),
      }),
      "deliver inbound message",
    );
    if (r.status !== 200) throw new Error(`webhook answered ${r.status}`);
  },
};

/**
 * Stands in for Meta's sign-up page. The real page asks the business to log in and pick
 * a WhatsApp account, then sends the browser back to the redirect address with a code
 * and the state we sent. This answers the same way. Everything after that (code
 * exchange, number lookup, webhook subscription, registration) is the product's real
 * code talking to the fake Graph API.
 */
export async function stubMetaSignup(page: Page) {
  await page.route(/facebook\.com\/[^/]+\/dialog\/oauth/, (route) => {
    const sent = new URL(route.request().url());
    const back = new URL(sent.searchParams.get("redirect_uri") ?? "");
    back.searchParams.set("code", "good-code");
    back.searchParams.set("state", sent.searchParams.get("state") ?? "");
    return route.fulfill({ status: 302, headers: { location: back.toString() } });
  });
}

/** Keeps runs independent of the internet: web fonts fall back to system fonts. */
export async function blockThirdParty(page: Page) {
  await page.route(/fonts\.(googleapis|gstatic)\.com/, (route) => route.abort());
}
