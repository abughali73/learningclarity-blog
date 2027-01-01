// Pure newsletter segmentation helpers. Null = all topics; undefined = invalid input.
// Keep this list aligned with the native blog's editorial audience enum.
export const NEWSLETTER_INTERESTS = [
  "homeschooling", "high-school", "career-advancement", "parents",
  "private-tutors", "workplace-ai", "university", "adult-professionals",
] as const;
export type NewsletterInterest = typeof NEWSLETTER_INTERESTS[number];
export function parseInterest(value: unknown): NewsletterInterest | null | undefined {
  if (value === null || value === "") return null;
  if (typeof value !== "string") return undefined;
  return (NEWSLETTER_INTERESTS as readonly string[]).includes(value)
    ? value as NewsletterInterest : undefined;
}
export function matchesInterest(interest: unknown, postAudience: unknown): boolean {
  // Old subscribers and unsegmented subscribers retain their original all-post preference.
  if (interest === null) return true;
  const s = parseInterest(interest);
  const p = parseInterest(postAudience);
  return s != null && p != null && s === p;
}
export function newsletterArticleUrl(url: string, ref: string): string {
  try {
    const u = new URL(url);
    if (u.origin !== "https://blog.learningclarity.ai" || u.username || u.password ||
      !/^\/(en|ar|de|es|fr)\/\d{4}\/\d{2}\/[a-z0-9-]+\/$/.test(u.pathname) ||
      !/^[a-z0-9-]{1,120}$/.test(ref) || !u.pathname.endsWith("/" + ref + "/")) return url;
    u.search = "";
    u.hash = "";
    u.searchParams.set("utm_source", "learningclarity_newsletter");
    u.searchParams.set("utm_medium", "email");
    u.searchParams.set("utm_campaign", "lc_blog");
    u.searchParams.set("utm_content", ref);
    return u.toString();
  } catch { return url; }
}
export function readSignupPreference(body: Record<string, unknown>):
  { ok: true; interest: NewsletterInterest | null } | { ok: false } {
  // Old cached forms omit the v2 fields; their existing all-post consent stays unchanged.
  if (body.newsletter_version === undefined && body.interest === undefined) {
    return { ok: true, interest: null };
  }
  const interest = parseInterest(body.interest);
  if (body.newsletter_version !== 2 || body.eligible !== true || interest === undefined) return { ok: false };
  return { ok: true, interest };
}
