import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { BLOG_URL, db, json, sha256Hex } from "../_shared/blog.ts";
import { parseInquiry } from "../_shared/inquiry.ts";

// Receives an explicitly authorized callback request into a service-role-only inbox.
// No sender invocation, email confirmation, org creation, newsletter enrollment or billing.
Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return json(req, null, 204);
  if (req.method !== "POST") return json(req, {ok:false,error:"method"},405);
  if (req.headers.get("origin") !== BLOG_URL) return json(req,{ok:false,error:"invalid"},403);
  let body:Record<string,unknown>;
  try {
    const raw=await req.text();
    if (raw.length>2500) throw new Error("size");
    body=JSON.parse(raw);
    if (!body || typeof body!=="object" || Array.isArray(body)) throw new Error("shape");
  } catch { return json(req,{ok:false,error:"invalid"},400); }
  if (String(body.hp??"").trim()) return json(req,{ok:true});
  const inquiry=parseInquiry(body);
  if (!inquiry) return json(req,{ok:false,error:"invalid"},400);
  const today=new Date().toISOString().slice(0,10);
  const ip=(req.headers.get("x-forwarded-for")??"").split(",")[0].trim() || req.headers.get("x-real-ip") || "";
  // Separate short daily pseudonym for basic abuse control, never retain raw IP/UA.
  const ipHash=ip?(await sha256Hex(`blog-inquiry:${ip}:${today}`)).slice(0,32):null;
  // One atomic database check+insert preserves the global/per-IP caps under concurrency.
  const {data,error}=await db().rpc("blog_insert_institutional_inquiry",{p_inquiry:inquiry,p_ip_hash:ipHash});
  if (error || (data!=="ok" && data!=="rate")) return json(req,{ok:false,error:"server"},500);
  if (data==="rate") return json(req,{ok:false,error:"rate"},429);
  return json(req,{ok:true});
});
