// LIFER offline support: always try the network first so updates show at once; fall back to the saved copy when offline. Bird pictures are the exception: saved copy first.
var C='lifer-v3',T='lifer-tiles',P='lifer-pics',S='lifer-sounds',LEAF=['https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js','https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css'];
self.addEventListener('install',function(e){self.skipWaiting();e.waitUntil(caches.open(C).then(function(c){
  return Promise.all(['./','species.json','ranges.json','rates.json','changes.json','pics.json','sounds.json','basemap.json','months.json','pentads.json','af.json','where.json','bird.png','splash.jpg?v=2','splash-wide.jpg?v=1'].map(function(u){return c.add(u).catch(function(){})})
    .concat(LEAF.map(function(u){return fetch(u,{mode:'cors',credentials:'omit'}).then(function(r){if(r.ok)return c.put(u,r)}).catch(function(){})})))}))});
self.addEventListener('activate',function(e){e.waitUntil(caches.keys().then(function(k){return Promise.all(k.filter(function(n){return n!==C&&n!==T&&n!==P&&n!==S}).map(function(n){return caches.delete(n)}))}).then(function(){return self.clients.claim()}))});
function trim(){caches.open(T).then(function(c){c.keys().then(function(k){if(k.length>900)k.slice(0,300).forEach(function(r){c.delete(r)})})})}
self.addEventListener('fetch',function(e){var r=e.request;if(r.method!=='GET')return;var u=new URL(r.url);
  // Map tiles you have looked at are kept, so the same area shows again with no signal.
  if(u.hostname==='tile.openstreetmap.org'){e.respondWith(caches.open(T).then(function(c){return c.match(r.url).then(function(m){return m||fetch(r.url,{mode:'cors',credentials:'omit'}).then(function(res){if(res.ok){c.put(r.url,res.clone());trim()}return res})})}));return}
  if(LEAF.indexOf(r.url)>=0){e.respondWith(caches.match(r.url).then(function(m){return m||fetch(r.url,{mode:'cors',credentials:'omit'}).then(function(res){if(res.ok){var cp=res.clone();caches.open(C).then(function(c){c.put(r.url,cp)})}return res})}));return}
  if(u.origin!==location.origin)return;
  // Bird pictures: the saved copy is used at once. Their address carries a version, so a changed picture is fetched as a new file and replaces the old copy.
  if(/\/birds\/[^/]+\.webp$/.test(u.pathname)&&u.search){e.respondWith(caches.open(P).then(function(c){return c.match(r).then(function(m){return m||fetch(r).then(function(res){if(res&&res.ok){var cp=res.clone();c.delete(r,{ignoreSearch:true}).then(function(){return c.put(r,cp)}).catch(function(){})}return res}).catch(function(){return c.match(r,{ignoreSearch:true}).then(function(o){return o||Response.error()})})})}));return}
  // Bird calls: kept the first time one is played, then served from the device. A player asks for a file in pieces (a byte range), so the saved file is cut to the piece asked for.
  if(/\/sounds\/[^/]+\.m4a$/.test(u.pathname)){var key=u.origin+u.pathname+u.search,rg=r.headers.get('range'); // the address carries the clip's version
    e.respondWith(caches.open(S).then(function(c){return c.match(key).then(function(m){return m||fetch(key,{cache:'no-store'}).then(function(res){if(res&&res.status===200){var cp=res.clone();c.delete(u.origin+u.pathname,{ignoreSearch:true}).then(function(){return c.put(key,cp)}).catch(function(){})}return res}).catch(function(){return c.match(u.origin+u.pathname,{ignoreSearch:true}).then(function(o){if(o)return o;throw 0})})})}).then(function(res){
      if(!rg||!res||res.status!==200)return res;
      return res.arrayBuffer().then(function(buf){var mm=/bytes=(\d*)-(\d*)/.exec(rg)||[],n=buf.byteLength,a=mm[1]?+mm[1]:(mm[2]?Math.max(0,n-(+mm[2])):0),b=mm[1]&&mm[2]?Math.min(+mm[2],n-1):n-1;
        if(a>=n||a>b)return new Response(null,{status:416,headers:{'Content-Range':'bytes */'+n}});
        return new Response(buf.slice(a,b+1),{status:206,statusText:'Partial Content',headers:{'Content-Type':'audio/mp4','Content-Range':'bytes '+a+'-'+b+'/'+n,'Content-Length':String(b-a+1),'Accept-Ranges':'bytes'}})})}).catch(function(){return Response.error()}));return}
  if(/\.mp4$/.test(u.pathname))return; // the tour video streams in pieces, which cannot be saved for offline use
  e.respondWith(fetch(r).then(function(res){if(res&&res.ok){var cp=res.clone();caches.open(C).then(function(c){c.put(r,cp)})}return res}).catch(function(){return caches.match(r,{ignoreSearch:true}).then(function(m){return m||(r.mode==='navigate'?caches.match('./'):Response.error())})}))});
