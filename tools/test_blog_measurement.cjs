// Run: node tools/test_blog_measurement.cjs (no external network or production data)
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const native = fs.readFileSync(path.join(__dirname,"../assets/js/blog-measurement.js"),"utf8");
function setup({gpc=false,existing=null,article="homeschool-weekly-learning-portfolio",url="https://blog.learningclarity.ai/example",ref="",fetchOk=true,enabled=true}={}){
 const handlers={}, memory=new Map(), calls=[];
 if(existing) memory.set("lc.blog.measurement.v1",JSON.stringify(existing));
 const elements={};
 for(const name of ["allow","decline","revoke","change","prompt","status"]){elements[name]={hidden:true,textContent:"",addEventListener(type,fn){handlers[name]=fn}};}
 const el={dataset:{enabled:String(enabled),article,locale:"en",endpoint:"https://test.invalid/measure",on:"on",off:"off",erasing:"pending",unavailable:"unavailable"},querySelector(q){return elements[q.slice(6,-1)]},hidden:true};
 const doc={getElementById:()=>el,referrer:ref};
 let uuidCalls=0;
 const crypto={randomUUID(){uuidCalls++;return "11111111-1111-4111-8111-111111111111"}};
 const storage={getItem:k=>memory.get(k),setItem:(k,v)=>memory.set(k,v),removeItem:k=>memory.delete(k)};
 const fakeFetch=async (url,opts)=>{calls.push(JSON.parse(opts.body));return {ok:fetchOk,json:async()=>({ok:fetchOk})};};
 vm.runInNewContext(native,{document:doc,navigator:{globalPrivacyControl:gpc},location:{href:url,hostname:"blog.learningclarity.ai"},sessionStorage:storage,crypto,fetch:fakeFetch,URL,Set,Date,Promise});
 return {calls,handlers,elements,memory,uuidCalls:()=>uuidCalls};
}
const wait=()=>new Promise(r=>setTimeout(r,5));
(async()=>{
 let s=setup();assert.equal(s.calls.length,0);assert.equal(s.uuidCalls(),0);
 s.handlers.decline();await wait();assert.equal(s.calls.length,0);assert.equal(s.uuidCalls(),0);assert(s.elements.prompt.hidden);assert(!s.elements.change.hidden);
 s.handlers.change();s.handlers.allow();await wait();assert.equal(s.calls.length,1);assert.equal(s.calls[0].action,"observe");assert.equal(s.calls[0].consent,true);
 s.handlers.revoke();await wait();assert.equal(s.calls.length,2);assert.equal(s.calls[1].action,"forget");
 let t=setup({gpc:true});t.handlers.allow();await wait();assert.equal(t.calls.length,0);assert.equal(t.uuidCalls(),0);
 let u=setup({url:"https://blog.learningclarity.ai/example?utm_source=learningclarity_newsletter&utm_medium=email&utm_campaign=lc_blog&utm_content=x&email=private%40example.com"});u.handlers.allow();await wait();assert.equal(u.calls[0].source,"newsletter");assert(!JSON.stringify(u.calls[0]).includes("private"));
 let x=setup({article:"other"});x.handlers.allow();await wait();assert.equal(x.calls.length,0);
 let r=setup({fetchOk:false});r.handlers.allow();await wait();r.handlers.revoke();await wait();assert.equal(JSON.parse(r.memory.get("lc.blog.measurement.v1")).choice,"erase");assert(!r.elements.revoke.hidden);
 let rollback=setup({enabled:false,existing:{choice:"allow",id:"11111111-1111-4111-8111-111111111111",created:Date.now(),sent:false}});await wait();assert.equal(rollback.calls.length,0);assert(!rollback.elements.revoke.hidden);rollback.handlers.revoke();await wait();assert.equal(rollback.calls[0].action,"forget");
 console.log("PASS: no-consent, decline, opt-in, revoke, GPC, source minimization, allowlist, failed erase retry, collection-off still permits erase.");
})().catch(e=>{console.error(e);process.exitCode=1;});
