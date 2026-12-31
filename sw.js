// LIFER.AFRICA front door. The app itself now lives at /app/ and has its own offline support there.
// This small worker replaces the app's old one at this address. It does two things only:
// it clears what the old one saved, and it sends anyone opening the front door with no signal on to the app.
self.addEventListener('install',function(){self.skipWaiting()});
self.addEventListener('activate',function(e){e.waitUntil(Promise.all(['lifer-v3','lifer-pics','lifer-sounds'].map(function(n){return caches.delete(n)})).then(function(){return self.clients.claim()}))});
self.addEventListener('fetch',function(e){var r=e.request;if(r.method!=='GET'||r.mode!=='navigate')return;var u=new URL(r.url);
  if(u.origin!==location.origin||(u.pathname!=='/'&&u.pathname!=='/index.html'))return;
  e.respondWith(fetch(r).catch(function(){return Response.redirect('/app/'+u.search,302)}))});
