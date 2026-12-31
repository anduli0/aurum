// 설치(홈 화면에 추가)를 위한 최소 서비스 워커. 데이터가 늘 최신이어야 하므로 캐시하지 않고 네트워크로 그대로 보낸다.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', () => {});
