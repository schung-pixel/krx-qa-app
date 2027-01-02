/* 상장규정 Q&A 웹앱: Claude API 연결부
 * 아티팩트 런타임(window.claude.use)과 같은 모양의 함수를 제공해, 앱 본체 코드를 거의 그대로 쓴다.
 * - API 키는 이 기기의 localStorage에만 저장되고, 요청은 브라우저에서 api.anthropic.com으로 직접 간다.
 * - 도구 호출 루프(search_rules, get_article, read_chunks 등)는 이 파일이 돌린다.
 */
(function(){
  "use strict";
  const API_URL = "https://api.anthropic.com/v1/messages";
  const K_KEY = "kqa-api-key", K_MODEL = "kqa-model", K_EFFORT = "kqa-effort";
  const MODELS = [
    { id:"claude-opus-5-5",   name:"Claude Opus 5.5",   note:"기본", fallback:true },
    { id:"claude-sonnet-5-5", name:"Claude Sonnet 5.5", note:"빠름·저렴", fallback:true },
    { id:"claude-fable-5-2",  name:"Claude Fable 5.2",  note:"최상위", fallback:true },
    { id:"claude-haiku-5-5",  name:"Claude Haiku 5.5",  note:"가장 저렴", fallback:false }
  ];
  const EFFORTS = [["low","낮음"],["medium","보통"],["high","높음"]];
  const MAX_ROUNDS = 14;

  const ls = {
    get(k, d){ try{ const v = localStorage.getItem(k); return v == null ? d : v; }catch(e){ return d; } },
    set(k, v){ try{ if (v == null || v === "") localStorage.removeItem(k); else localStorage.setItem(k, v); }catch(e){} }
  };
  const getKey = () => (ls.get(K_KEY, "") || "").trim();
  const getModel = () => { const m = ls.get(K_MODEL, ""); return MODELS.some(x => x.id === m) ? m : MODELS[0].id; };
  const getEffort = () => { const e = ls.get(K_EFFORT, ""); return EFFORTS.some(x => x[0] === e) ? e : "medium"; };
  const modelInfo = id => MODELS.find(x => x.id === id);

  function err(code, text, detail){ const e = new Error(detail || code); e.code = code; if (text) e.text = text; if (detail) e.detail = detail; return e; }

  function headers(model, key){
    const h = {
      "content-type":"application/json",
      "x-api-key": key || getKey(),
      "anthropic-version":"2023-06-01",
      "anthropic-dangerous-direct-browser-access":"true"
    };
    const m = modelInfo(model);
    if (m && m.fallback) h["anthropic-beta"] = "server-side-fallback-2026-07-01";
    return h;
  }

  async function httpError(res){
    let msg = ""; try{ const j = await res.json(); msg = (j && j.error && j.error.message) || ""; }catch(e){}
    const s = res.status;
    if (s === 401 || s === 403) return err("bad_key", "", msg);
    if (s === 429) return err("rate_limited", "", msg);
    if (s === 529 || s === 503) return err("overloaded", "", msg);
    if (s === 400 && /credit balance/i.test(msg)) return err("no_credit", "", msg);
    if (s === 400 && /(too long|context window|prompt is too)/i.test(msg)) return err("prompt_too_large", "", msg);
    return err("upstream_error", "", `HTTP ${s} ${msg}`);
  }

  /* 한 번의 스트리밍 요청. SSE를 읽어 content 블록을 조립하고, 글이 늘 때마다 onBlocks(blocks)를 부른다. */
  async function streamOnce(body, signal, onBlocks){
    let res;
    try{ res = await fetch(API_URL, { method:"POST", headers: headers(body.model), body: JSON.stringify(body), signal }); }
    catch(e){ if (signal && signal.aborted) throw err("cancelled"); throw err("network", "", String(e && e.message || e)); }
    if (!res.ok) throw await httpError(res);
    const reader = res.body.getReader(); const dec = new TextDecoder();
    const blocks = []; let stop = null, buf = "";
    const handle = ev => {
      switch (ev.type){
        case "content_block_start": {
          const b = Object.assign({}, ev.content_block);
          if (b.type === "tool_use"){ b._json = ""; b.input = {}; }
          blocks[ev.index] = b; break; }
        case "content_block_delta": {
          const b = blocks[ev.index]; if (!b) break; const d = ev.delta || {};
          if (d.type === "text_delta"){ b.text = (b.text || "") + d.text; onBlocks(blocks); }
          else if (d.type === "input_json_delta") b._json += d.partial_json || "";
          else if (d.type === "thinking_delta") b.thinking = (b.thinking || "") + (d.thinking || "");
          else if (d.type === "signature_delta") b.signature = (b.signature || "") + (d.signature || "");
          break; }
        case "content_block_stop": {
          const b = blocks[ev.index];
          if (b && b.type === "tool_use"){ try{ b.input = b._json ? JSON.parse(b._json) : {}; }catch(e){ b._bad = true; } delete b._json; }
          break; }
        case "message_delta": if (ev.delta && ev.delta.stop_reason) stop = ev.delta.stop_reason; break;
        case "error": throw err(ev.error && ev.error.type === "overloaded_error" ? "overloaded" : "upstream_error", "", ev.error && ev.error.message);
      }
    };
    try{
      for (;;){
        const { value, done } = await reader.read(); if (done) break;
        buf += dec.decode(value, { stream:true });
        let i;
        while ((i = buf.indexOf("\n\n")) >= 0){
          const chunk = buf.slice(0, i); buf = buf.slice(i + 2);
          const data = chunk.split("\n").filter(l => l.startsWith("data:")).map(l => l.slice(5).trim()).join("");
          if (!data) continue; let ev; try{ ev = JSON.parse(data); }catch(e){ continue; }
          handle(ev);
        }
      }
    }catch(e){ if (signal && signal.aborted) throw err("cancelled"); if (e && e.code) throw e; throw err("network", "", String(e && e.message || e)); }
    return { content: blocks.filter(Boolean), stop };
  }

  /* 서버 폴백 규칙: 마지막 fallback 블록 이전의 thinking/tool_use는 되돌려 보내지 않는다 */
  function echoable(content){
    let last = -1; content.forEach((b, i) => { if (b.type === "fallback") last = i; });
    return content
      .filter((b, i) => !(i < last && (b.type === "thinking" || b.type === "redacted_thinking" || b.type === "tool_use")))
      .map(b => { const c = Object.assign({}, b); delete c._bad; return c; });
  }
  const textOf = blocks => blocks.filter(b => b && b.type === "text").map(b => b.text || "").join("");

  /* 아티팩트 sample 계약: sample(messages, { signal, tools, modelTier, minEffort, onText }) → { text, truncated }
   * 실패 시 e.code(앱의 ERRCOPY 키)와 e.text(그때까지의 글)를 단 오류를 던진다. */
  async function sample(messages, opts){
    opts = opts || {};
    if (!getKey()) throw err("no_key");
    const signal = opts.signal, tools = opts.tools || [], onText = opts.onText || (() => {});
    const model = getModel(), mi = modelInfo(model);
    const msgs = messages.map(m => ({ role:m.role, content:m.content }));
    // 앱은 규정 지침을 첫 user 메시지로 보낸다. API에서는 system으로 옮긴다.
    let system;
    if (msgs.length > 1 && msgs[0].role === "user" && msgs[1].role === "user") system = msgs.shift().content;
    const apiTools = tools.map(t => ({ name:t.name, description:t.description, input_schema:t.inputSchema || { type:"object", properties:{} } }));
    const byName = Object.fromEntries(tools.map(t => [t.name, t]));
    // 정밀 검토처럼 꼼꼼해야 하는 요청은 설정이 낮아도 minEffort 이상으로 보낸다
    const lv = EFFORTS.map(x => x[0]), effort = lv[Math.max(lv.indexOf(getEffort()), lv.indexOf(opts.minEffort || "low"))];
    let all = "";
    for (let round = 0; round < MAX_ROUNDS; round++){
      const body = { model, max_tokens:32000, stream:true, messages:msgs, cache_control:{ type:"ephemeral" }, output_config:{ effort } };
      if (system) body.system = system;
      if (apiTools.length) body.tools = apiTools;
      if (mi && mi.fallback) body.fallbacks = "default";
      const prefix = all ? all + "\n\n" : "";
      let out;
      try{ out = await streamOnce(body, signal, blocks => onText({ text: prefix + textOf(blocks) })); }
      catch(e){ if (!e.text) e.text = all; throw e; }
      const cur = textOf(out.content);
      if (cur) all = prefix + cur;
      if (out.stop === "refusal") throw err("refused", all);
      if (out.stop === "max_tokens") return { text: all, truncated: true };
      const uses = out.content.filter(b => b.type === "tool_use");
      if (out.stop !== "tool_use" || !uses.length){
        if (!all.trim()) throw err("empty_completion");
        return { text: all, truncated: false };
      }
      msgs.push({ role:"assistant", content: echoable(out.content) });
      const results = [];
      for (const u of uses){
        const t = byName[u.name];
        try{
          if (!t) throw new Error("알 수 없는 도구: " + u.name);
          if (u._bad) throw new Error("도구 입력 JSON을 읽지 못했습니다");
          const r = await t.execute(u.input || {});
          results.push({ type:"tool_result", tool_use_id:u.id, content: typeof r === "string" ? r : JSON.stringify(r) });
        }catch(e){ results.push({ type:"tool_result", tool_use_id:u.id, is_error:true, content: String(e && e.message || e) }); }
      }
      msgs.push({ role:"user", content: results });
      if (signal && signal.aborted) throw err("cancelled", all);
    }
    return { text: all, truncated: true };
  }

  /* 키 확인: 아주 짧은 요청 하나 */
  async function testKey(key, model){
    const res = await fetch(API_URL, { method:"POST", headers: headers("claude-haiku-5-5", key),
      body: JSON.stringify({ model:"claude-haiku-5-5", max_tokens:16, messages:[{ role:"user", content:"ping" }] }) });
    if (!res.ok) throw await httpError(res);
    return true;
  }

  /* 내려받기: 아티팩트 downloads 계약 save({ filename, data }) */
  const downloads = {
    async save({ filename, data }){
      const blob = data instanceof Blob ? data : new Blob([data]);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a"); a.href = url; a.download = filename || "download";
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 4000);
    }
  };

  const shim = {
    async use(name){
      if (name === "sample") return sample;
      if (name === "downloads") return downloads;
      return null;
    }
  };
  // 실행 환경 감지: Claude 아티팩트 안에서는 아티팩트 런타임(window.claude, 계정 사용량)을,
  // 그 밖(GitHub Pages 웹앱)에서는 이 파일의 API 키 경로를 쓴다.
  const isArtifact = () => !!(window.claude && typeof window.claude.use === "function");
  window.KQA_RT = () => isArtifact() ? window.claude : shim;
  window.KQA_API = { MODELS, EFFORTS, getKey, getModel, getEffort, ls, K_KEY, K_MODEL, K_EFFORT, testKey, isArtifact };
})();
