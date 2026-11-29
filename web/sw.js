/* Static cache only. API requests must reach the local GCC service, never be cached. */
const KEY='cform-foundry-public-4b161bc8f346';
const FILES=['./','./index.html','./styles.css','./curriculum.js','./examples.js','./app-v2.js','./assets/icon.svg'];
self.addEventListener('install', event=>event.waitUntil(caches.open(KEY).then(cache=>cache.addAll(FILES)).then(()=>self.skipWaiting())));
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(x=>x.startsWith('cform')&&x!==KEY).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',event=>{const u=new URL(event.request.url);if(u.pathname.startsWith('/api/'))return; if(u.origin!==self.location.origin||event.request.method!=='GET')return;event.respondWith(fetch(event.request).then(r=>r).catch(()=>caches.match(event.request)));});
