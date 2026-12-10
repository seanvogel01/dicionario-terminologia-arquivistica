const CACHE='conarq-4c2bde7f56';
const PRE=['./','index.html','data/ocorrencias.json','manifest.webmanifest',
  'icons/icon-192.png','icons/icon-512.png','icons/icon-maskable-512.png','icons/apple-touch-icon.png','icons/favicon-32.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(PRE.map(u=>new Request(u,{cache:'reload'})))).then(()=>self.skipWaiting()));});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});
self.addEventListener('fetch',e=>{
  const r=e.request; if(r.method!=='GET') return;
  const u=new URL(r.url);
  // só o próprio site e as fontes ficam guardados; o envio de sugestões vai sempre pela rede
  if(u.origin!==location.origin && !/(^|\.)fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)) return;
  if(r.mode==='navigate'){
    // só a página do app (raiz ou index.html) é guardada, e só quando veio certa: uma página de erro nunca toma o lugar do app
    const app=u.origin===location.origin&&(u.pathname.endsWith('/')||u.pathname.endsWith('/index.html'));
    e.respondWith(fetch(r).then(res=>{ if(app&&res.ok&&res.type==='basic'){const cp=res.clone();caches.open(CACHE).then(c=>c.put('index.html',cp));} return res;})
      .catch(()=>caches.match('index.html')));
    return;
  }
  e.respondWith(caches.match(r,{ignoreSearch:true}).then(hit=>{
    const net=fetch(r).then(res=>{ if(res&&(res.ok||res.type==='opaque')){const cp=res.clone();caches.open(CACHE).then(c=>c.put(r,cp));} return res; });
    return hit||net;
  }));
});
