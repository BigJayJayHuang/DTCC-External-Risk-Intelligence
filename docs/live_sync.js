/* Risk Horizon · live review sync (shared by index.html and review.html).

   Review decisions (news approve / deny, card reviews) and cards pulled off the board are shared through one file in the repo,
   docs/data/live_decisions.json:
     1. A click is applied at once in this browser: every open tab of the board and review page updates immediately.
     2. The change is queued (localStorage "rh-live-outbox") and committed to the repo in the background through the
        GitHub contents API, using a fine-grained token the reviewer pastes at sign-in (kept in this tab's
        sessionStorage only, never in the repo). Any open tab that has the token sends the queue.
     3. Everyone else's board reads the file from GitHub Pages and picks the change up after Pages republishes
        (usually under a minute). Tabs with a token read it straight from the API, which is faster.
   Without a token, decisions stay in this browser, as before. ?data=<file> (test data) or ?live=off turns sharing off.
   localStorage "rh-review-v1" is kept as a mirror of the shared decisions, so code that already reads it keeps working. */
(function(){
  const P=new URLSearchParams(location.search);
  const host=location.hostname.endsWith(".github.io");
  const OWNER=host?location.hostname.split(".")[0]:"BigJayJayHuang";
  const REPO=host?(location.pathname.split("/")[1]||"DTCC-External-Risk-Intelligence"):"DTCC-External-Risk-Intelligence";
  const BRANCH="main", PATH="docs/data/live_decisions.json", PAGES_URL="data/live_decisions.json";
  const API=`https://api.github.com/repos/${OWNER}/${REPO}/contents/${PATH}`;
  const K={remote:"rh-live-remote",outbox:"rh-live-outbox",lock:"rh-live-lock",mirror:"rh-review-v1",token:"rh-gh-token"};
  const ENABLED=!P.get("data")&&P.get("live")!=="off";
  if(!ENABLED){K.remote+=":off"; K.outbox+=":off";}            /* test data never shares a queue with the real board */
  const EMPTY=()=>({schema:"risk-horizon-live-decisions/1",updated_at:null,decisions:{},pulled:{},cards:{}});
  const rj=(s,k,d)=>{try{const v=s.getItem(k);return v?JSON.parse(v):d}catch(e){return d}};
  const wj=(s,k,v)=>{try{s.setItem(k,JSON.stringify(v));return true}catch(e){return false}};
  const b64e=s=>{const b=new TextEncoder().encode(s);let x="";b.forEach(c=>x+=String.fromCharCode(c));return btoa(x)};
  const b64d=s=>new TextDecoder().decode(Uint8Array.from(atob(String(s).replace(/\s/g,"")),c=>c.charCodeAt(0)));
  const listeners=[]; let status=ENABLED?"idle":"off", lastError="", busy=false, timer=null;

  const token=()=>{try{return sessionStorage.getItem(K.token)||""}catch(e){return ""}};
  const remote=()=>{const r=rj(localStorage,K.remote,null);return r&&r.data?r.data:EMPTY()};
  const outbox=()=>rj(localStorage,K.outbox,[]);
  /* shared state = last file read from the repo + this browser's changes not committed yet */
  function state(){
    const s=JSON.parse(JSON.stringify(remote())); s.decisions=s.decisions||{}; s.pulled=s.pulled||{}; s.cards=s.cards||{};
    outbox().forEach(o=>{const m=s[o.kind]; if(!m) return; if(o.value==null) delete m[o.key]; else m[o.key]=o.value;});
    return s;
  }
  function mirror(){const all=rj(localStorage,K.mirror,{}); all.decisions=state().decisions; wj(localStorage,K.mirror,all);}
  function emit(){listeners.forEach(f=>{try{f()}catch(e){console.error(e)}});}
  function setStatus(s,err){status=s; lastError=err||""; emit();}

  /* one change: "decisions" (news queue item id → decision or null), "pulled" ("<Monday>|<card_id>" → entry or null)
     or "cards" ("<Monday>|<card_id>" → card review: approved / edited (analyst S, V, family, text) / denied, or null) */
  function set(kind,key,value){
    if(!["decisions","pulled","cards"].includes(kind)) throw new Error("unknown kind "+kind);
    const ob=outbox(); ob.push({id:Date.now().toString(36)+Math.random().toString(36).slice(2,7),kind,key,value:value??null,at:new Date().toISOString()});
    const ok=wj(localStorage,K.outbox,ob); mirror(); emit(); flushSoon(200); return ok;
  }

  async function readRemote(){
    if(!ENABLED) return;
    const t=token();
    try{
      let data;
      if(t){ const r=await fetch(`${API}?ref=${BRANCH}`,{cache:"no-store",headers:{Authorization:`Bearer ${t}`,Accept:"application/vnd.github.raw+json"}});
        if(r.status===404) data=EMPTY(); else if(!r.ok) throw new Error("GitHub "+r.status); else data=await r.json(); }
      else { const r=await fetch(`${PAGES_URL}?t=${Date.now()}`,{cache:"no-store"}); if(r.status===404) return; if(!r.ok) throw new Error("Pages "+r.status); data=await r.json(); }
      const before=JSON.stringify(remote());
      if(JSON.stringify(data)!==before){ wj(localStorage,K.remote,{data,read_at:new Date().toISOString()}); mirror(); emit(); }
    }catch(e){ /* offline or a hiccup: keep the last copy */ }
  }

  function flushSoon(ms){clearTimeout(timer); timer=setTimeout(flush,ms);}
  async function flush(){
    if(!ENABLED||busy) return;
    const ob=outbox(); if(!ob.length){ if(status!=="off") setStatus(status==="error"?"error":"saved"); return; }
    const t=token(); if(!t){ setStatus("local"); return; }
    const lk=rj(localStorage,K.lock,null); if(lk&&Date.now()-lk.t<20000&&lk.tab!==TAB) { flushSoon(3000); return; }
    busy=true; wj(localStorage,K.lock,{t:Date.now(),tab:TAB}); setStatus("saving");
    const H={Authorization:`Bearer ${t}`,Accept:"application/vnd.github+json"};
    try{
      for(let attempt=0;attempt<4;attempt++){
        const g=await fetch(`${API}?ref=${BRANCH}`,{cache:"no-store",headers:H});
        let sha=null, data=EMPTY();
        if(g.ok){const j=await g.json(); sha=j.sha; data=JSON.parse(b64d(j.content));}
        else if(g.status!==404) throw new Error(g.status===401||g.status===403?"GitHub rejected the token ("+g.status+")":"GitHub "+g.status);
        data.decisions=data.decisions||{}; data.pulled=data.pulled||{}; data.cards=data.cards||{};
        ob.forEach(o=>{if(o.value==null) delete data[o.kind][o.key]; else data[o.kind][o.key]=o.value;});
        data.schema="risk-horizon-live-decisions/1"; data.updated_at=new Date().toISOString();
        const who=[...new Set(ob.map(o=>o.value&&o.value.by).filter(Boolean))].join(", ");
        const what=ob.length===1?describe(ob[0]):`${ob.length} review changes`;
        const body={message:`Live review: ${what}${who?` (${who})`:""}`.slice(0,140),content:b64e(JSON.stringify(data,null,1)+"\n"),branch:BRANCH};
        if(sha) body.sha=sha;
        const p=await fetch(API,{method:"PUT",headers:{...H,"Content-Type":"application/json"},body:JSON.stringify(body)});
        if(p.status===409||p.status===422){ await new Promise(r=>setTimeout(r,600*(attempt+1))); continue; }   /* someone saved first: re-read and re-apply */
        if(!p.ok) throw new Error(p.status===401||p.status===403?"GitHub rejected the token ("+p.status+")":"GitHub "+p.status);
        const sent=new Set(ob.map(o=>o.id));
        wj(localStorage,K.outbox,outbox().filter(o=>!sent.has(o.id)));
        wj(localStorage,K.remote,{data,read_at:new Date().toISOString()});
        mirror(); busy=false; localStorage.removeItem(K.lock);
        if(outbox().length) return flush();
        return setStatus("saved");
      }
      throw new Error("GitHub kept reporting a conflict");
    }catch(e){
      busy=false; try{localStorage.removeItem(K.lock)}catch(x){}
      setStatus("error",e.message||String(e)); flushSoon(10000);
    }
  }
  function describe(o){
    const v=o.value||{}, t=String(v.title||o.key).slice(0,60);
    if(o.kind==="cards") return o.value?`card ${o.value.decision} "${t}"`:`card ${o.key} back to pending`;
    if(o.kind==="pulled") return o.value?`moved "${t}" to review`:`restored ${o.key} to the board`;
    return o.value?`${v.decision} "${t}"`:`undid ${o.key}`;
  }

  const TAB=Math.random().toString(36).slice(2);
  window.addEventListener("storage",e=>{ if([K.remote,K.outbox].includes(e.key)){ if(e.key===K.outbox) mirror(); emit(); } });
  document.addEventListener("visibilitychange",()=>{ if(!document.hidden){readRemote(); flushSoon(100);} });
  if(ENABLED){
    setInterval(()=>{ if(!document.hidden) readRemote(); },token()?5000:10000);
    setInterval(()=>{ if(outbox().length&&!busy) flush(); },15000);
  }

  window.RHLive={
    enabled:ENABLED, repo:`${OWNER}/${REPO}`, path:PATH,
    state, set, onChange:f=>listeners.push(f), refresh:readRemote, flush,
    pending:()=>outbox().length,
    status:()=>ENABLED&&!token()&&outbox().length?"local":status, error:()=>lastError,
    hasToken:()=>!!token(),
    setToken(t){ try{ t?sessionStorage.setItem(K.token,t.trim()):sessionStorage.removeItem(K.token);}catch(e){} emit(); readRemote(); flushSoon(100); },
    statusText(){
      const s=this.status(), n=outbox().length;
      if(!ENABLED) return "Saved in this browser only";
      if(s==="saving") return "Saving to GitHub…";
      if(s==="error") return `Not saved yet${n?` (${n} waiting)`:""}: ${lastError}. Retrying…`;
      if(s==="local") return `${n} change${n===1?"":"s"} in this browser only: add a GitHub token to share`;
      if(n) return this.hasToken()?"Saving to GitHub…":`${n} change${n===1?"":"s"} in this browser only`;
      return this.hasToken()?"Saved to GitHub ✓":"Shared board (read only)";
    }
  };
  /* decisions saved before sharing existed are kept aside once (not published) */
  try{ if(!localStorage.getItem("rh-review-v1-backup")){const old=localStorage.getItem(K.mirror); localStorage.setItem("rh-review-v1-backup",old||"{}");} }catch(e){}
  mirror();
  if(ENABLED) readRemote().then(()=>flushSoon(300));
})();
