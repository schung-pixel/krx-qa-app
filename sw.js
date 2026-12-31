/* 오프라인 캐시: 앱 파일은 캐시를 먼저 주고 뒤에서 새로 받음, 원문 목차(corpus/index.json)는 네트워크 우선(조각 파일과 짝이 어긋나지 않게),
   문서별 원문 조각(corpus/*-해시.json)은 이름이 내용마다 달라 별도 캐시(kqa-corpus)에 두고 캐시 우선,
   제개정 피드와 수록 외 법령 조회는 네트워크 우선, Claude API는 캐시하지 않음 */
const VER = "kqa-v27";
const CORPUS = "kqa-corpus"; // 앱 버전이 바뀌어도 지우지 않음. 쓰지 않는 조각은 화면 쪽에서 정리
const FONT = "kqa-font"; // 글꼴은 2MB라 앱 버전과 따로 둔다
const FONT_URL = "fonts/PretendardVariable.woff2";
const CORE = ["./", "index.html", "api.js", "settings.js", "manifest.webmanifest", "corpus/index.json",
  "icons/icon-192.png", "icons/icon-512.png", "icons/apple-touch-icon.png",
  "vendor/marked.min.js",
  "vendor/purify.min.js"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VER).then(c => c.addAll(CORE)).then(() => caches.open(FONT)).then(c => c.match(FONT_URL).then(hit => hit || c.add(FONT_URL)).catch(() => {})).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VER && k !== CORPUS && k !== FONT).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request; if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.hostname === "api.anthropic.com") return;
  if (url.hostname === "raw.githubusercontent.com" || url.hostname === "cdn.jsdelivr.net"){
    e.respondWith(fetch(req).then(r => { const c = r.clone(); caches.open(VER).then(x => x.put(req, c)); return r; }).catch(() => caches.match(req)));
    return;
  }
  if (url.origin === location.origin && /\/corpus\/index\.json$/.test(url.pathname)){
    e.respondWith(fetch(req).then(r => { if (r.ok) { const c = r.clone(); caches.open(VER).then(x => x.put(req, c)); } return r; }).catch(() => caches.match(req, { ignoreSearch: true })));
    return;
  }
  if (url.origin === location.origin && /\/corpus\/[^/]+-[0-9a-f]{8}\.json$/.test(url.pathname)){
    e.respondWith(caches.open(CORPUS).then(c => c.match(req).then(hit => hit || fetch(req).then(r => { if (r.ok) c.put(req, r.clone()); return r; }))));
    return;
  }
  if (url.origin === location.origin && url.pathname.endsWith(FONT_URL)){
    e.respondWith(caches.open(FONT).then(c => c.match(req).then(hit => hit || fetch(req).then(r => { if (r.ok) c.put(req, r.clone()); return r; }))));
    return;
  }
  // 앱 셸: 캐시를 먼저 주고 뒤에서 새로 받아 둔다
  e.respondWith(caches.match(req, { ignoreSearch: true }).then(hit => {
    const net = fetch(req).then(r => { if (r.ok) { const c = r.clone(); caches.open(VER).then(x => x.put(req, c)); } return r; }).catch(() => hit);
    return hit || net;
  }));
});
