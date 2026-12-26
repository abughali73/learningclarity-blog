import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { db } from "../_shared/blog.ts";
import { preferenceHandler } from "../_shared/newsletter-preference-handler.ts";

// The token is a dedicated opaque UUID, never the unsubscribe/verify token.
// POST only; no GET is allowed to change subscriber preferences.
Deno.serve(preferenceHandler({
  async readActive(token) {
    const { data, error } = await db().from("blog_subscribers").select("interest")
      .eq("preferences_token", token).eq("status", "active").maybeSingle();
    if (error) throw error;
    return data;
  },
  async updateActive(token, interest) {
    const { data, error } = await db().from("blog_subscribers")
      .update({ interest, updated_at: new Date().toISOString() })
      .eq("preferences_token", token).eq("status", "active").select("interest").maybeSingle();
    if (error) throw error;
    return data;
  },
}));
