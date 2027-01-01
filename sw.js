/* 주차각 서비스워커 — 오프라인에서도 마지막 화면이 뜨게 하는 최소 캐시
   · HTML/항해 요청: 네트워크 우선(항상 최신), 실패하면 캐시
   · 정적 파일: 캐시 우선 + 뒤에서 갱신(stale-while-revalidate)
   · 버전을 올리면 예전 캐시는 activate 에서 지웁니다. */
const VERSION = 'juchagak-6.6.33';
const CORE = [
  './',
  'index.html',
  'style.css',
  'assets/fonts/pretendard/pretendard-variable.css',
  'app.js',
  'data.js',
  'mapdata.js',
  'mapdata_geo.js',
  'map.js',
  'kakaomap.js',
  'fee.js',
  'legal.js',
  'analytics.js',
  'manifest.webmanifest',
  'assets/icon-gak-192.png',
  'assets/icon-gak-512.png',
  'assets/icon-gak-favicon.svg'
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(VERSION)
      .then((c) => Promise.all(CORE.map((u) => c.add(new Request(u, { cache: 'reload' })).catch(() => null))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  /* 지도 타일·공공 API 같은 외부 요청은 그대로 통과(캐시하지 않음) */
  if (url.origin !== location.origin) return;
  /* data/ 아래 자동 갱신 JSON(행사·서울 실시간·프로모션 설정)은 캐시하지 않고 항상 새로 받습니다 */
  if (url.pathname.indexOf('/data/') !== -1) return;
  /* 화면(문서)은 네트워크 우선 */
  if (req.mode === 'navigate' || (req.headers.get('accept') || '').includes('text/html')) {
    e.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(VERSION).then((c) => c.put(req, copy)).catch(() => null);
          return res;
        })
        .catch(() => caches.match(req).then((r) => r || caches.match('index.html')))
    );
    return;
  }
  /* 정적 파일은 캐시 우선, 뒤에서 조용히 갱신 */
  e.respondWith(
    caches.match(req).then((hit) => {
      const net = fetch(req).then((res) => {
        if (res && res.status === 200) {
          const copy = res.clone();
          caches.open(VERSION).then((c) => c.put(req, copy)).catch(() => null);
        }
        return res;
      }).catch(() => hit);
      return hit || net;
    })
  );
});
