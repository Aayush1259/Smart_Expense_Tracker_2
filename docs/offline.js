// Keeps a copy of the app, so it opens without internet. Online, it always uses the newest files.
const NAME = 'expense-tracker';
const FILES = ['./', 'app.js', 'logic.js', 'store.js', 'sample.js', 'charts.js', 'icons.js', 'pay.js', 'qr.js', 'invite.js', 'receipt.js', 'files.js', 'lib/qrcode.mjs', 'style.css', 'model.json', 'icon.svg', 'icon.png', 'app.webmanifest'];

self.addEventListener('install', (event) => event.waitUntil(caches.open(NAME).then((cache) => cache.addAll(FILES))));
self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET' || new URL(request.url).origin !== location.origin) return;
  event.respondWith(fetch(request).then(async (answer) => {
    if (answer.ok) { const copy = answer.clone(); event.waitUntil(caches.open(NAME).then((cache) => cache.put(request, copy))); }
    return answer;
  }).catch(async () => (await (await caches.open(NAME)).match(request, { ignoreSearch: true })) || Response.error()));
});
