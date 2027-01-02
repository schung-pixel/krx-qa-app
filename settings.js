/* 설정 시트에 Claude API 항목을 덧붙인다(키, 모델, 노력 수준). */
(function(){
  "use strict";
  const A = window.KQA_API; if (!A || A.isArtifact()) return; // 아티팩트 안에서는 API 키 설정이 필요 없다
  const sheet = document.getElementById("sh-info"); if (!sheet) return;
  const shb = sheet.querySelector(".shb"); if (!shb) return;

  const css = document.createElement("style");
  css.textContent = `
  .apiset .cell{flex-wrap:wrap;padding-block:16px}
  .apiset input{flex:1;min-width:0;height:48px;border:1px solid var(--line);border-radius:24px;background:var(--card);color:var(--fg);font:inherit;font-size:16px;padding:0 16px}
  .apiset input::placeholder{color:var(--sub);opacity:1}
  .apiset input:focus{outline:2px solid var(--on);outline-offset:-2px}
  .apiset .row{display:flex;gap:8px;width:100%;align-items:center}
  .apiset .lab2{width:100%;font-size:13px;line-height:1.5;color:var(--sub)}
  .apiset .btn{min-height:48px;padding:0 20px;border:1px solid var(--on);border-radius:24px;background:var(--on);color:var(--on-ink);font-size:15px;font-weight:700;white-space:nowrap}
  .apiset .btn.sub{border-color:var(--line);background:var(--well);color:var(--fg)}
  .apiset .st{width:100%;font-size:13px;color:var(--sub);min-height:20px}
  .apiset .st:empty{display:none}.apiset .st.ok{color:var(--green)}.apiset .st.bad{color:var(--red)}
  .apiset .rows{width:calc(100% + 16px);margin:-4px -8px}
  .apiset .rows button{display:flex;align-items:center;gap:12px;width:100%;min-height:50px;padding:8px 12px;border-radius:16px;font-size:15px;text-align:left}
  .apiset .rows button span{margin-left:auto;font-size:13px;font-weight:400;color:var(--sub)}
  .apiset .rows button b{font-weight:inherit}
  .apiset .rows button[aria-checked="true"]{background:var(--sel);font-weight:700}
  .apiset .segc{width:100%;margin:0}
  .apiset .ghead{margin-top:20px!important}
  .apiset .need{margin:6px 0 12px;border-color:var(--on)}.apiset .need[hidden]{display:none}`;
  document.head.appendChild(css);

  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;" }[c]));
  const mask = k => k ? k.slice(0, 10) + "…" + k.slice(-4) : "";
  /* 자주 바꾸는 모델과 노력 수준은 화면 모드 아래, 한 번 넣으면 되는 API 키는 맨 아래 */
  const box = html => { const d = document.createElement("div"); d.className = "apiset"; d.innerHTML = html; return d; };
  shb.insertBefore(box(`
    <button class="grp cell need" id="api-need" type="button" hidden><span class="tx"><span class="t1 b">API 키를 넣어 주세요</span><span class="t3">키가 있어야 질문할 수 있습니다. 누르면 입력하는 곳으로 갑니다</span></span></button>`), shb.firstChild);
  shb.insertBefore(box(`
    <h3 class="ghead">답변</h3>
    <div class="grp">
      <div class="cell">
        <span class="lab2">새 버전이 나오면 자동으로 최신 모델을 씁니다</span>
        <div class="rows" id="api-model" role="radiogroup" aria-label="모델">${A.MODELS.map(m => `<button type="button" role="radio" data-v="${m.line}"><b></b><span>${esc(m.note)}</span></button>`).join("")}</div>
      </div>
      <div class="cell">
        <span class="lab2">노력 수준은 높을수록 꼼꼼하지만 느리고 크레딧을 더 씁니다</span>
        <div class="segc" id="api-effort" role="group" aria-label="노력 수준">${A.EFFORTS.map(([v, n]) => `<button type="button" data-v="${v}">${n}${v === "medium" ? "(기본)" : ""}</button>`).join("")}</div>
      </div>
    </div>`), document.getElementById("set-docs"));
  const keyBox = shb.appendChild(box(`
    <h3 class="ghead">Claude API 키</h3>
    <div class="grp">
      <div class="cell">
        <span class="lab2">API 키는 이 기기에만 저장되며 api.anthropic.com 외에는 보내지 않습니다</span>
        <div class="row"><input id="api-key" type="password" autocomplete="off" spellcheck="false" aria-label="Claude API 키" placeholder="sk-ant-…"><button class="btn" id="api-save" type="button">저장</button></div>
        <div class="row" style="margin-top:6px"><button class="btn sub" id="api-test" type="button">연결 확인</button><button class="btn sub" id="api-del" type="button">키 지우기</button></div>
        <span class="st" id="api-st"></span>
      </div>
    </div>
    <p class="gfoot">키는 Claude Console(platform.claude.com) &gt; API Keys에서 만듭니다. 사용 한도는 Console에서 정해 두시기를 권합니다.</p>`));

  const $ = id => document.getElementById(id);
  const st = (t, cls) => { const e = $("api-st"); e.textContent = t; e.className = "st" + (cls ? " " + cls : ""); };
  const refresh = () => { const k = A.getKey(); $("api-need").hidden = !!k; $("api-key").value = ""; $("api-key").placeholder = k ? `저장됨 ${mask(k)}` : "sk-ant-…"; if (!k) st("키가 없습니다. 조문 검색만 쓸 수 있습니다."); };
  const pick = (id, attr, get, key) => { const box = $(id), draw = () => box.querySelectorAll("[data-v]").forEach(b => b.setAttribute(attr, String(b.dataset.v === get())));
    box.addEventListener("click", e => { const b = e.target.closest("[data-v]"); if (b){ A.ls.set(key, b.dataset.v); draw(); } }); draw(); };
  const toKey = () => { shb.scrollTop += keyBox.getBoundingClientRect().top - shb.getBoundingClientRect().top; };
  $("api-need").onclick = () => { toKey(); $("api-key").focus({ preventScroll:true }); };
  pick("api-model", "aria-checked", A.getLine, A.K_MODEL);
  const names = () => $("api-model").querySelectorAll("[data-v]").forEach(b => { b.querySelector("b").textContent = A.current(b.dataset.v).name; });
  addEventListener("kqa-models", names); names();
  pick("api-effort", "aria-pressed", A.getEffort, A.K_EFFORT);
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
