import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { BLOG_URL, db, UUID_RE } from "../_shared/blog.ts";

const articles = new Set(["homeschool-weekly-learning-portfolio","maths-revision-equation-error-log",
 "learn-project-status-updates","help-teen-after-practice-quiz","plan-first-tutoring-session-quiz",
 "verify-ai-meeting-summaries","open-book-university-exam"]);
const langs = new Set(["en","ar","de","es","fr"]);
const sources = new Set(["newsletter","organic-search","direct-or-unknown","other"]);
Deno.serve(async req => {
  const origin = req.headers.get("origin") ?? "";
  const permitted = origin === BLOG_URL || (Deno.env.get("BLOG_MEASUREMENT_ALLOW_LOCAL") === "true" &&
    ["http://localhost:4000","http://127.0.0.1:4000"].includes(origin));
  const headers = { "Access-Control-Allow-Origin": permitted ? origin : BLOG_URL,
    "Access-Control-Allow-Methods":"POST, OPTIONS","Access-Control-Allow-Headers":"content-type",
    "Vary":"Origin","Cache-Control":"no-store","Content-Type":"application/json" };
  const send=(status:number,body:unknown=null)=>new Response(status===204?null:JSON.stringify(body),{status,headers});
  if (!permitted) return send(403,{ok:false});
  if (req.method==="OPTIONS") return send(204);
  if (req.method!=="POST" || !req.headers.get("content-type")?.startsWith("application/json")) return send(405,{ok:false});
  // Limit body before parsing. No raw headers, referrer, network address or payload logs.
  const reader=req.body?.getReader(); if(!reader) return send(400,{ok:false});
  const decoder=new TextDecoder(); let raw="", bytes=0;
  try {
    while(true){ const chunk=await reader.read(); if(chunk.done)break; bytes+=chunk.value.byteLength;
      if(bytes>1000){await reader.cancel();return send(413,{ok:false});} raw+=decoder.decode(chunk.value,{stream:true}); }
    raw+=decoder.decode();
    const body=JSON.parse(raw);
    if(!body || Object.getPrototypeOf(body)!==Object.prototype || typeof body.session!=="string" || !UUID_RE.test(body.session))
      return send(400,{ok:false});
    const keys=Object.keys(body);
    if(body.action==="forget" && keys.every(k=>["action","session"].includes(k))){
      const {data,error}=await db().rpc("blog_forget_session",{p_session:body.session});
      return send(!error&&data===true?200:503,{ok:!error&&data===true});
    }
    if(body.action!=="observe" || body.consent!==true || body.version!=="lc-blog-analytics-v1" ||
      !keys.every(k=>["action","session","article","locale","source","consent","version"].includes(k)) ||
      !articles.has(body.article) || !langs.has(body.locale) || !sources.has(body.source)) return send(400,{ok:false});
    // The database RPC is authoritative and its collection status defaults to OFF. This optional
    // emergency kill switch can only further restrict collection; erase remains above.
    if(Deno.env.get("BLOG_MEASUREMENT_COLLECTION_DISABLED")==="true")return send(503,{ok:false});
    const {data,error}=await db().rpc("blog_measure_session",{p_session:body.session,p_article:body.article,
       p_locale:body.locale,p_source:body.source});
    return send(!error&&data===true?200:error?503:429,{ok:!error&&data===true});
  } catch {return send(400,{ok:false});}
});
