/* NotiLatinos: app instalable. Guarda la portada y las páginas visitadas para leerlas sin conexión. */

var CACHE='nl-editorial-v2';
self.addEventListener('install',function(e){self.skipWaiting();e.waitUntil(caches.open(CACHE).then(function(c){return c.addAll(['/','/app/','/app/icono-192.png']);}));});
self.addEventListener('activate',function(e){e.waitUntil(caches.keys().then(function(k){return Promise.all(k.filter(function(x){return x!==CACHE}).map(function(x){return caches.delete(x)}));}).then(function(){return self.clients.claim();}));});
self.addEventListener('fetch',function(e){
  var r=e.request; if(r.method!=='GET'||new URL(r.url).origin!==location.origin) return;
  if(r.mode==='navigate'||r.destination===''){
    e.respondWith(fetch(r).then(function(res){var c=res.clone();caches.open(CACHE).then(function(x){x.put(r,c)});return res;})
      .catch(function(){return caches.match(r).then(function(m){return m||caches.match('/');});}));
  } else if(r.destination==='image'||r.destination==='style'||r.destination==='font'){
    e.respondWith(caches.match(r).then(function(m){return m||fetch(r).then(function(res){var c=res.clone();caches.open(CACHE).then(function(x){x.put(r,c)});return res;});}));
  }
});
