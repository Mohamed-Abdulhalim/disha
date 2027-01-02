// Keeps the pages a visitor has opened, so they still open without internet. Votes, posts and requests are never stored.
const NAME = 'ld-1';
const FIRST = ['/offline', '/ar/offline', '/', '/ar', '/community', '/ar/community', '/articles', '/ar/articles', '/app.js', '/lang.js', '/favicon.svg'];
self.addEventListener('install', e => e.waitUntil((async () => {
  const box = await caches.open(NAME);
  await Promise.all(FIRST.map(x => box.add(new Request(x, { cache: 'reload' })).catch(() => {})));
  await self.skipWaiting();
})()));
self.addEventListener('activate', e => e.waitUntil((async () => {
  for (const x of await caches.keys()) if (x !== NAME) await caches.delete(x);
  await self.clients.claim();
})()));
const keep = async (request, answer) => {
  if (answer.ok || answer.type === 'opaque') await (await caches.open(NAME)).put(request, answer.clone());
  return answer;
};
self.addEventListener('fetch', e => {
  const r = e.request, to = new URL(r.url);
  if (r.method !== 'GET') return;
  if (r.mode === 'navigate' && to.origin === location.origin) {
    const plain = to.origin + to.pathname;
    return e.respondWith((async () => {
      try {
        const answer = await fetch(r);
        if (answer.ok && !answer.redirected && (answer.headers.get('content-type') || '').includes('text/html')) await keep(plain, answer);
        return answer;
      } catch {
        return await caches.match(plain) || await caches.match(/^\/ar(\/|$)/.test(to.pathname) ? '/ar/offline' : '/offline') || Response.error();
      }
    })());
  }
  const font = /^fonts\.(googleapis|gstatic)\.com$/.test(to.hostname);
  const file = to.origin === location.origin && /\.(js|css|svg|png|jpg|webp|woff2|webmanifest)$/.test(to.pathname);
  if (font) e.respondWith((async () => await caches.match(r) || keep(r, await fetch(r)))());
  else if (file) e.respondWith((async () => { try { return await keep(r, await fetch(r)); } catch { return await caches.match(r) || Response.error(); } })());
});
