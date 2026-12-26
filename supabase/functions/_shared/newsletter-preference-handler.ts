import { parseInterest, type NewsletterInterest } from "./newsletter-interest.ts";
export type ActivePreference = { interest: NewsletterInterest | null };
export type PreferenceStore = {
  readActive(token: string): Promise<ActivePreference | null>;
  updateActive(token: string, interest: NewsletterInterest | null): Promise<ActivePreference | null>;
};
const TOKEN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const ORIGIN = "https://blog.learningclarity.ai";

// Pure request handler. Storage only exposes active preference, never an identity or secret.
export function preferenceHandler(store: PreferenceStore) {
  return async (req: Request): Promise<Response> => {
    const response = (body: unknown, status = 200) => new Response(
      status === 204 ? null : JSON.stringify(body), {
        status,
        headers: {
          "Access-Control-Allow-Origin": ORIGIN,
          "Access-Control-Allow-Methods": "POST, OPTIONS",
          "Access-Control-Allow-Headers": "content-type",
          "Vary": "Origin",
          "Content-Type": "application/json; charset=utf-8",
          "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
        },
      },
    );
    if (req.method === "OPTIONS") return response(null, 204);
    if (req.method !== "POST") return response({ ok: false, error: "method" }, 405);
    if (req.headers.get("origin") !== ORIGIN) return response({ ok: false, error: "invalid" }, 403);
    let body: Record<string, unknown>;
    try {
      const raw = await req.text();
      if (raw.length > 1000) throw new Error("size");
      body = JSON.parse(raw);
      if (!body || typeof body !== "object" || Array.isArray(body)) throw new Error("shape");
    } catch { return response({ ok: false, error: "invalid" }, 400); }
    const token = typeof body.token === "string" ? body.token : "";
    if (!TOKEN.test(token) || (body.action !== "read" && body.action !== "save")) {
      return response({ ok: false, error: "invalid" }, 400);
    }
    const interest = parseInterest(body.interest);
    if (body.action === "save" && interest === undefined) return response({ ok: false, error: "invalid" }, 400);
    try {
      const data = body.action === "read"
        ? await store.readActive(token)
        : await store.updateActive(token, interest as NewsletterInterest | null);
      if (!data) return response({ ok: false, error: "invalid" }, 404);
      return response({ ok: true, interest: data.interest });
    } catch {
      // Never disclose token, email, or internal storage errors.
      return response({ ok: false, error: "server" }, 500);
    }
  };
}
