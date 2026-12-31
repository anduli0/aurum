// 설치(홈 화면에 추가)를 위한 최소 서비스 워커. 데이터와 화면 코드가 늘 최신이어야 하므로 캐시를 쓰지 않고,
// 같은 사이트의 파일은 매번 서버에 바뀌었는지 물어본다 (배포 뒤 옛 화면이 남지 않게). v2
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method === 'GET' && u.origin === location.origin) e.respondWith(fetch(e.request, { cache: 'no-cache' }));
});
