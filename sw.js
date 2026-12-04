/* 오프라인 캐시: 앱 파일과 원문(corpus.json)은 캐시 우선, 제개정 피드와 수록 외 법령 조회는 네트워크 우선, Claude API는 캐시하지 않음 */
const VER = "kqa-v3";
const CORE = ["./", "index.html", "api.js", "settings.js", "manifest.webmanifest", "corpus.json",
  "icons/icon-192.png", "icons/icon-512.png", "icons/apple-touch-icon.png",
  "vendor/marked.min.js",
  "vendor/purify.min.js"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VER).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VER).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request; if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.hostname === "api.anthropic.com") return;
  if (url.hostname === "raw.githubusercontent.com" || url.hostname === "cdn.jsdelivr.net"){
    e.respondWith(fetch(req).then(r => { const c = r.clone(); caches.open(VER).then(x => x.put(req, c)); return r; }).catch(() => caches.match(req)));
    return;
  }
  // 앱 셸: 캐시를 먼저 주고 뒤에서 새로 받아 둔다
  e.respondWith(caches.match(req, { ignoreSearch: true }).then(hit => {
    const net = fetch(req).then(r => { if (r.ok) { const c = r.clone(); caches.open(VER).then(x => x.put(req, c)); } return r; }).catch(() => hit);
    return hit || net;
  }));
});
