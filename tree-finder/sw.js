// Christmas tree finder: keeps a copy of what you have viewed so the map still opens with no cell signal.
// Always asks the network first, so the page is never older than the website when you are online.
const CACHE='tree-finder-v1';
const ROOT=new URL('./',self.location).pathname;
const CDN=['cdnjs.cloudflare.com','fonts.googleapis.com','fonts.gstatic.com'];
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('tree-finder-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  const u=new URL(r.url),mine=u.origin===self.location.origin&&u.pathname.startsWith(ROOT);
  if(!mine&&!CDN.includes(u.hostname))return;
  const key=r.mode==='navigate'?ROOT:r;
  e.respondWith(fetch(r).then(res=>{
    if(res.ok||(!mine&&res.type==='opaque')){const cp=res.clone();caches.open(CACHE).then(c=>c.put(key,cp)).catch(()=>{})}
    return res;
  }).catch(()=>caches.match(key).then(m=>m||Response.error())));
});
