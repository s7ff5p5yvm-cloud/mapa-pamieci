const CACHE = 'mapa-pamieci-1.1.0';
const FILES = ['./','./index.html','./style.css','./import-core.js','./app.js','./manifest.webmanifest','./icon-192.png','./icon-512.png'];
self.addEventListener('install', e => e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('mapa-pamieci-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch', e => {
 if(e.request.method!=='GET'||new URL(e.request.url).origin!==self.location.origin)return;
 const path=new URL(e.request.url).pathname;
 if(e.request.mode==='navigate'){e.respondWith(caches.open(CACHE).then(async c=>await c.match('./index.html')||fetch(e.request)));return}
 if(FILES.some(f=>new URL(f,self.location.href).pathname===path)){e.respondWith(caches.open(CACHE).then(c=>c.match(e.request)).then(r=>r||fetch(e.request)));return}
});
