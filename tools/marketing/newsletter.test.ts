import assert from "node:assert/strict";
import test from "node:test";
import { NEWSLETTER_INTERESTS, matchesInterest, newsletterArticleUrl, parseInterest, readSignupPreference } from "../../supabase/functions/_shared/newsletter-interest.ts";
import { preferenceHandler, type ActivePreference } from "../../supabase/functions/_shared/newsletter-preference-handler.ts";
const base="https://blog.learningclarity.ai";
const tok="5ed4a5ad-f72d-4b94-940d-e709dc792dd8";
test("all existing opt-ins preserved, exact segmented audiences",()=>{
  for(const topic of NEWSLETTER_INTERESTS){
    assert.equal(parseInterest(topic),topic);
    assert.equal(matchesInterest(null,topic),true);
    assert.equal(matchesInterest(topic,topic),true);
    assert.equal(matchesInterest(topic,""),false);
    for (const other of NEWSLETTER_INTERESTS) assert.equal(matchesInterest(topic,other),topic===other);
  }
  assert.equal(matchesInterest(null,undefined),true);
  assert.equal(matchesInterest("unknown","unknown"),false);
  assert.equal(parseInterest("not-a-topic"),undefined);
  assert.equal(parseInterest([]),undefined);
});
test("new signup preference requires versioned eligibility and explicit valid choice",()=>{
  assert.deepEqual(readSignupPreference({}),{ok:true,interest:null});
  assert.deepEqual(readSignupPreference({newsletter_version:2,eligible:true,interest:""}),{ok:true,interest:null});
  assert.deepEqual(readSignupPreference({newsletter_version:2,eligible:true,interest:"parents"}),{ok:true,interest:"parents"});
  for(const body of [{interest:"parents"},{newsletter_version:2,eligible:false,interest:"parents"},{newsletter_version:2,eligible:true,interest:"malicious"},{newsletter_version:2,eligible:true}]) assert.deepEqual(readSignupPreference(body),{ok:false});
});
test("external newsletter campaign parameters use only canonical blog native URLs",()=>{
  const url=base+"/en/2026/12/learn-project-status-updates/";
  const u=new URL(newsletterArticleUrl(url,"learn-project-status-updates"));
  assert.equal(u.pathname,new URL(url).pathname);
  assert.deepEqual(Object.fromEntries(u.searchParams),{utm_source:"learningclarity_newsletter",utm_medium:"email",utm_campaign:"lc_blog",utm_content:"learn-project-status-updates"});
  assert.equal(newsletterArticleUrl("https://evil.example/en/2026/12/learn-project-status-updates/","learn-project-status-updates"),"https://evil.example/en/2026/12/learn-project-status-updates/");
  assert.equal(newsletterArticleUrl(url,"wrong"),url);
  assert.equal(newsletterArticleUrl(url,"bad&email=x"),url);
});
test("preference page API never changes on GET/read, scoped active token saves, never leaks identity",async()=>{
  let value:ActivePreference={interest:null},writes=0,active=true;
  const h=preferenceHandler({
    async readActive(t){ return active&&t===tok?value:null },
    async updateActive(t,interest){ if(!active||t!==tok)return null; writes++;return value={interest} }
  });
  const req=(method:string,body?:unknown,origin=base)=>new Request(base+"/functions/v1/blog-preferences",{method,headers:{origin,"content-type":"application/json"},body:body===undefined?undefined:JSON.stringify(body)});
  assert.equal((await h(req("GET"))).status,405);assert.equal(writes,0);
  const r=await h(req("POST",{action:"read",token:tok}));assert.equal(r.headers.get("cache-control"),"no-store");assert.deepEqual(await r.json(),{ok:true,interest:null});assert.equal(writes,0);
  assert.equal((await h(req("POST",{action:"save",token:tok,interest:"private-tutors"},"https://evil.example"))).status,403);
  assert.equal((await h(req("POST",{action:"save",token:"wrong",interest:"parents"}))).status,400);
  assert.equal((await h(req("POST",{action:"save",token:tok,interest:"attacker"}))).status,400);
  assert.equal(writes,0);
  assert.deepEqual(await (await h(req("POST",{action:"save",token:tok,interest:"private-tutors"}))).json(),{ok:true,interest:"private-tutors"});
  assert.equal(writes,1);
  assert.deepEqual(await (await h(req("POST",{action:"save",token:tok,interest:""}))).json(),{ok:true,interest:null});
  active=false;assert.equal((await h(req("POST",{action:"save",token:tok,interest:"parents"}))).status,404);assert.equal(writes,2);
});

import { parseInquiry } from "../../supabase/functions/_shared/inquiry.ts";
test("institution lead only accepts approved adult opted-in scoped fields",()=>{
  const good={email:" lead@example.com ",organization_name:"Example Training",organization_type:"training_company",role:"owner",size_range:"11-50",objective:"pilot",lang:"en",source:"partner",consent:true,adult_confirmed:true,unknown_field:"not stored"};
  const p=parseInquiry(good);
  assert.ok(p);assert.equal(p.email,"lead@example.com");assert.equal(p.organization_name,"Example Training");
  assert.equal(Object.hasOwn(p,"unknown_field"),false);assert.equal(Object.hasOwn(p,"consent"),false);
  for(const changes of [{consent:false},{adult_confirmed:false},{organization_type:"anything"},{source:"https://tracking.example"},{organization_name:"<script>"},{email:"bad address"},{role:""}, {lang:"xx"}]) assert.equal(parseInquiry({...good,...changes}),null);
});
