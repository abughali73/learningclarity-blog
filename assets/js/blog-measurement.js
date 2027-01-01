/* Optional, first-party blog measurement. No network or random ID until explicit opt-in. */
(function () {
  "use strict";
  var el = document.getElementById("lc-blog-measurement");
  if (!el) return;
  var KEY="lc.blog.measurement.v1", AGE=24*60*60*1000;
  var article=el.dataset.article, locale=el.dataset.locale, endpoint=el.dataset.endpoint;
  var eligible=el.dataset.enabled==='true' && new Set(["homeschool-weekly-learning-portfolio","maths-revision-equation-error-log",
    "learn-project-status-updates","help-teen-after-practice-quiz","plan-first-tutoring-session-quiz",
    "verify-ai-meeting-summaries","open-book-university-exam"]).has(article);
  var allow=el.querySelector("[data-allow]"), decline=el.querySelector("[data-decline]"), revoke=el.querySelector("[data-revoke]");
  var prompt=el.querySelector("[data-prompt]"), status=el.querySelector("[data-status]"), change=el.querySelector("[data-change]");
  var gpc=navigator.globalPrivacyControl===true || navigator.globalPrivacyControl==="1" || navigator.globalPrivacyControl===1;
  var current=null, inFlight=Promise.resolve();
  function save(v) { try { sessionStorage.setItem(KEY,JSON.stringify(v)); return true; } catch(_) {return false;} }
  function read() {
    try { var v=JSON.parse(sessionStorage.getItem(KEY)||"null");
      if(!v || !["allow","decline","erase"].includes(v.choice)) return null;
      if(v.choice!=="erase" && (Date.now()-v.created>AGE || v.created>Date.now())) {sessionStorage.removeItem(KEY);return null;}
      if(v.choice!=="decline" && (typeof v.id!=="string" || !/^[0-9a-f-]{36}$/i.test(v.id)))return null;
      return v;
    } catch(_) { return null; }
  }
  function source(){
    try {
      var u=new URL(location.href), q=u.searchParams;
      if(q.get("utm_source")==="learningclarity_newsletter" && q.get("utm_medium")==="email" &&
          q.get("utm_campaign")==="lc_blog") return "newsletter";
      if(!document.referrer)return "direct-or-unknown";
      var h=new URL(document.referrer).hostname.toLowerCase();
      if(/(^|\.)google\.[a-z]{2,}(\.[a-z]{2})?$/.test(h) || /(^|\.)bing\.com$/.test(h) ||
         /(^|\.)duckduckgo\.com$/.test(h) || /(^|\.)search\.yahoo\.com$/.test(h)) return "organic-search";
      if(h===location.hostname)return "direct-or-unknown";
      return "other";
    } catch (_) {return "direct-or-unknown";}
  }
  function call(payload){
    return fetch(endpoint,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload),
      credentials:"omit",referrerPolicy:"no-referrer",cache:"no-store",keepalive:true})
      .then(function(r){return r.ok && r.json().then(function(d){return d.ok===true;});}).catch(function(){return false;});
  }
  function render(){
    var offered=eligible && !current;
    change.hidden=!eligible || gpc || !current || current.choice!=="decline";
    if(gpc)offered=false;
    prompt.hidden=!offered;
    revoke.hidden=!current || (current.choice!=="allow" && current.choice!=="erase");
    if(current && current.choice==="decline") {
      // Re-offer only as an explicit preference control, not an intrusive prompt.
      status.textContent=el.dataset.off;
    } else if(current && current.choice==="allow")status.textContent=eligible&&!gpc?el.dataset.on:el.dataset.off;
    else if(current && current.choice==="erase") status.textContent=el.dataset.erasing;
    else status.textContent="";
    el.hidden=!offered && revoke.hidden && change.hidden;
  }
  function observe(v){
    if(!eligible || gpc || v.choice!=="allow" || v.sent)return;
    if(!v.article){v.article=article;v.locale=locale;v.source=source();if(!save(v))return;}
    inFlight=inFlight.then(function(){
      if(!current || current.choice!=="allow" || current.id!==v.id || gpc)return;
      return call({action:"observe",session:v.id,article:v.article,locale:v.locale,source:v.source,
        consent:true,version:"lc-blog-analytics-v1"}).then(function(ok){
        if(ok && current && current.choice==="allow" && current.id===v.id){current.sent=true;save(current);}
      });
    });
  }
  function erase(v) {
    current={choice:"erase",id:v.id,created:Date.now()};
    save(current);render();
    inFlight=inFlight.then(function(){return call({action:"forget",session:v.id});}).then(function(ok){
      if(ok && current && current.choice==="erase" && current.id===v.id) {
        current={choice:"decline",created:Date.now()};save(current);render();
      }
    });
  }
  allow.addEventListener("click",function(){
    if(gpc || !eligible || !crypto.randomUUID)return;
    current={choice:"allow",created:Date.now(),id:crypto.randomUUID(),sent:false};
    if(!save(current)){current=null;status.textContent=el.dataset.unavailable;return;}
    render();observe(current);
  });
  decline.addEventListener("click",function(){current={choice:"decline",created:Date.now()};save(current);render();});
  change.addEventListener("click",function(){current=null;try{sessionStorage.removeItem(KEY);}catch(_){}render();});
  revoke.addEventListener("click",function(){if(current && (current.choice==="allow" || current.choice==="erase"))erase(current);});
  current=read();render();
  if(current && (current.choice==="erase" || (gpc && current.choice==="allow")))erase(current);
  else if(current && current.choice==="allow")observe(current);
})();
