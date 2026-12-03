/* 설정 시트에 Claude API 항목을 덧붙인다(키, 모델, 노력 수준). */
(function(){
  "use strict";
  const A = window.KQA_API; if (!A || A.isArtifact()) return; // 아티팩트 안에서는 API 키 설정이 필요 없다
  const sheet = document.getElementById("sh-info"); if (!sheet) return;
  const shb = sheet.querySelector(".shb"); if (!shb) return;

  const css = document.createElement("style");
  css.textContent = `
  .apiset .cell{flex-wrap:wrap}
  .apiset input,.apiset select{flex:1;min-width:0;height:40px;border:1px solid var(--sep);border-radius:10px;background:var(--bg);color:var(--ink);font:inherit;font-size:15px;padding:0 12px}
  .apiset input:focus,.apiset select:focus{outline:2px solid var(--ink);outline-offset:-1px}
  .apiset .row{display:flex;gap:8px;width:100%;align-items:center}
  .apiset .lab2{width:100%;font-size:13px;color:var(--muted);margin-bottom:2px}
  .apiset .btn{height:40px;padding:0 14px;border-radius:10px;background:var(--ink);color:var(--bg);font-size:14px;font-weight:600;white-space:nowrap}
  .apiset .btn.sub{background:var(--fill);color:var(--ink)}
  .apiset .st{width:100%;font-size:13px;color:var(--muted);margin-top:4px;min-height:18px}
  .apiset .st.ok{color:var(--green)}.apiset .st.bad{color:var(--red)}`;
  document.head.appendChild(css);

  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;" }[c]));
  const mask = k => k ? k.slice(0, 10) + "…" + k.slice(-4) : "";
  const wrap = document.createElement("div");
  wrap.className = "apiset";
  wrap.innerHTML = `
    <h3 class="ghead" style="margin-top:6px">Claude API</h3>
    <div class="grp">
      <div class="cell">
        <span class="lab2">API 키 · 이 기기에만 저장되며 api.anthropic.com 외에는 보내지 않습니다</span>
        <div class="row"><input id="api-key" type="password" autocomplete="off" spellcheck="false" placeholder="sk-ant-…"><button class="btn" id="api-save" type="button">저장</button></div>
        <div class="row" style="margin-top:6px"><button class="btn sub" id="api-test" type="button">연결 확인</button><button class="btn sub" id="api-del" type="button">키 지우기</button></div>
        <span class="st" id="api-st"></span>
      </div>
      <div class="cell">
        <span class="lab2">모델</span>
        <div class="row"><select id="api-model">${A.MODELS.map(m => `<option value="${m.id}">${esc(m.name)} · ${esc(m.note)}</option>`).join("")}</select></div>
      </div>
      <div class="cell">
        <span class="lab2">노력 수준 · 높을수록 꼼꼼하지만 느리고 크레딧을 더 씁니다</span>
        <div class="row"><select id="api-effort">${A.EFFORTS.map(([v, t]) => `<option value="${v}">${t}${v === "medium" ? " (기본)" : ""}</option>`).join("")}</select></div>
      </div>
    </div>
    <p class="gfoot">키는 Claude Console(platform.claude.com) &gt; API Keys에서 만듭니다. 사용 한도는 Console에서 정해 두시기를 권합니다.</p>`;
  shb.insertBefore(wrap, shb.firstChild);

  const $ = id => document.getElementById(id);
  const st = (t, cls) => { const e = $("api-st"); e.textContent = t; e.className = "st" + (cls ? " " + cls : ""); };
  const refresh = () => { const k = A.getKey(); $("api-key").value = ""; $("api-key").placeholder = k ? `저장됨 ${mask(k)}` : "sk-ant-…"; if (!k) st("키가 없습니다. 조문 검색만 쓸 수 있습니다."); };
  $("api-model").value = A.getModel();
  $("api-effort").value = A.getEffort();
  $("api-model").onchange = e => A.ls.set(A.K_MODEL, e.target.value);
  $("api-effort").onchange = e => A.ls.set(A.K_EFFORT, e.target.value);
  $("api-save").onclick = () => { const v = $("api-key").value.trim(); if (!v){ st("키를 입력해 주세요.", "bad"); return; } A.ls.set(A.K_KEY, v); refresh(); st("저장했습니다. 연결 확인을 눌러 보세요.", "ok"); };
  $("api-del").onclick = () => { A.ls.set(A.K_KEY, ""); refresh(); };
  $("api-test").onclick = async () => {
    const v = $("api-key").value.trim() || A.getKey(); if (!v){ st("키를 먼저 입력해 주세요.", "bad"); return; }
    st("확인 중…");
    try{ await A.testKey(v); if ($("api-key").value.trim()){ A.ls.set(A.K_KEY, v); refresh(); } st("연결되었습니다.", "ok"); }
    catch(e){ const m = { bad_key:"키가 거부되었습니다.", no_credit:"크레딧 잔액이 부족합니다.", rate_limited:"요청 한도에 걸렸습니다. 잠시 뒤 다시 확인해 주세요.", network:"네트워크에 연결할 수 없습니다." }; st(m[e.code] || ("실패: " + (e.detail || e.message)), "bad"); }
  };
  refresh();

  // 처음 실행이고 키가 없으면 설정을 한 번 열어 준다
  try{
    if (!A.getKey() && !localStorage.getItem("kqa-onboarded")){
      localStorage.setItem("kqa-onboarded", "1");
      setTimeout(() => { const b = document.querySelector('[data-dgo="info"]'); if (b) b.click(); }, 700);
    }
  }catch(e){}
})();
