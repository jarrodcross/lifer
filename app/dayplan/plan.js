/* Birding from the city: works out the plans. No page code here, so the app and the tests use the same file.
   Distances and hours come from day.json (tools/dayplan/build.py), everything else from the app's own files. Drive times are estimates, never a promise. */
(function(g){
var P={},DATA=null,city=null;
var WT={3:.6,2:.22,1:.04};
/* day: day.json. app: {places: the hotspot list, find(name) -> bird id, cls(lat,lng) -> {bird id: 1 to 3}, bird(id) -> [name, months, tag] or null} */
P.use=function(day,app){var pub={},C={};app.places.forEach(function(p){if(p.st==='Published'&&p.lat!=null&&!p.res&&!p.priv)pub[p.slug]=p});
  function key(a){return a.map(function(n){return typeof n==='number'?n:day.alias[n]||app.find(n)}).filter(Boolean)}
  DATA={cities:day.cities.map(function(c){return Object.assign({},c,{p:c.p.filter(function(s){return pub[s]&&day.p[s]&&!(Math.abs(pub[s].lat-day.p[s].lat)>.03||Math.abs(pub[s].lng-day.p[s].lng)>.03)})})}),places:{},routes:day.routes.map(function(r){return Object.assign({},r,{stops:r.stops.map(function(s){return Object.assign({},s,{b:app.cls(s.lat,s.lng)})})})}),
    sp:{get:function(i){return i in C?C[i]:(C[i]=app.bird(i))}}};
  DATA.cities.forEach(function(c){c.p.forEach(function(s){if(DATA.places[s])return;var p=pub[s],u=(p.vr&&p.vr.reviewed)||p.upd;DATA.places[s]=Object.assign({},day.p[s],{n:p.n,lat:p.lat,lng:p.lng,hab:p.hab,town:p.town,key:key(p.key||[]),b:app.cls(p.lat,p.lng),pl:p,newer:!!u&&u!==day.p[s].u})})});return DATA};
P.city=function(id){city=DATA.cities.filter(function(c){return c.id===id})[0];return city};
P.place=function(id){if(id.indexOf('/')<0)return DATA.places[id];var a=id.split('/');return DATA.routes.filter(function(r){return r.id===a[0]})[0].stops[+a[1]]};
function path(f){var o=[],x=0,y=0;for(var i=0;i<f.length;i+=2){x+=f[i];y+=f[i+1];o.push([x/1000,y/1000])}return o}
P.leg=function(a,b){if(a===b)return [5,1,null];return city.d[a+'|'+b]||city.d[b+'|'+a]||null};
P.road=function(a,b){if(a===b)return [];var x=city.d[a+'|'+b];if(x)return path(x[2]);x=city.d[b+'|'+a];return x?path(x[2]).reverse():[]};   // [lng, lat] points for the map
P.drive=function(a,b){var l=P.leg(a,b);return l?Math.ceil((l[0]+4)/5)*5:9999};           // rounded up to five minutes, with a few to park
function rad(x){return x*Math.PI/180}
/* sunrise and sunset in minutes after midnight, South African time */
P.sun=function(lat,lng,date){var n=Math.round((Date.UTC(date.getFullYear(),date.getMonth(),date.getDate())-Date.UTC(date.getFullYear(),0,0))/864e5),b=2*Math.PI*(n-81)/364,
  eq=9.87*Math.sin(2*b)-7.53*Math.cos(b)-1.5*Math.sin(b),de=rad(23.45)*Math.sin(2*Math.PI*(284+n)/365),h=Math.acos((Math.sin(rad(-.833))-Math.sin(rad(lat))*Math.sin(de))/(Math.cos(rad(lat))*Math.cos(de)))*180/Math.PI,noon=720-4*(lng-30)-eq;return [Math.round(noon-4*h),Math.round(noon+4*h)]};
function mins(t){return t?+t.slice(0,2)*60+ +t.slice(3):null}
/* opening hours on that day: [open, close, what was assumed]. Where the hotspot page gives no time the plan stays between 07:00 and 17:00 and says so:
   the third part is '' (known), 'open', 'close' or 'both'. Free, open places have no hours at all. */
P.hours=function(id,date){var p=P.place(id),m=date.getMonth()+1,w=String(date.getDay()),s=P.sun(p.lat,p.lng,date);if(p.sun)return [s[0],s[1],''];if(p.free||id.indexOf('/')>=0)return [null,null,''];if(!p.h)return [420,1020,'both'];
  for(var i=0;i<p.h.length;i++){var a=p.h[i][0].split('-'),f=+a[0],t=+a[1];if(!(f<=t?m>=f&&m<=t:m>=f||m<=t))continue;if(p.h[i][1].indexOf(w)<0)continue;var x=mins(p.h[i][2]),y=mins(p.h[i][3]);return [x==null?420:x,y==null?1020:y,x==null?'open':y==null?'close':'']}
  return [-1,-1,'']};                                                                    // closed on that day
/* share of a bird's best month that this month reaches, 0 to 1 */
P.season=function(id,month){var m=(DATA.sp.get(id)||[])[1];if(!m)return 1;var x=Math.max.apply(0,m);return x?m[month]/x:1};
/* one day: start and end are places, stops is a list of [id, minutes] */
P.day=function(start,end,stops,date,opt){opt=opt||{};var o={start:start,end:end,stops:[],drive:0,km:0,bad:0},t,from=start;if(!stops.length)return null;
  var f=P.place(stops[0][0]),sun=P.sun(f.lat,f.lng,date),h=P.hours(stops[0][0],date),d0=P.drive(start,stops[0][0]);
  t=Math.max(Math.round(sun[0]/5)*5,h[0]>0?h[0]:0,d0+(opt.earliest==null?270:opt.earliest))-d0;o.leave=t;
  stops.forEach(function(s){var id=s[0],p=P.place(id),l=P.leg(from,id),h=P.hours(id,date),d=P.drive(from,id),su=P.sun(p.lat,p.lng,date),x={id:id,drive:d,km:l?l[1]:0,note:[]};t+=d;o.drive+=d;o.km+=x.km;
    if(h[0]===-1){x.note.push('closed')}else if(h[0]!=null&&t<h[0]){x.wait=h[0]-t;t=h[0]}
    x.arrive=t;x.stay=s[1];t+=s[1];x.leave=t;x.hours=h;var close=Math.min(h[1]>0?h[1]:1e9,su[1]+10);
    if(h[0]!==-1&&t>close)x.note.push(h[1]>0&&h[1]<=su[1]+10?'late':'dark');if(p.last&&x.arrive>mins(p.last))x.note.push('lastentry');
    if(x.note.length)o.bad++;o.stops.push(x);from=id});
  var b=P.leg(from,end);o.back=P.drive(from,end);o.backKm=b?b[1]:0;o.drive+=o.back;o.km+=o.backKm;o.home=t+o.back;o.total=o.home-o.leave;return o};
/* how good a set of stops is: chance-like weight of each bird, counted once however many stops have it */
P.vec=function(id,month,want,stay){var p=P.place(id),o={},k={};p.key.forEach(function(i){k[i]=1});function add(i,c){var s=P.season(i,month);if(s<.2)return;var sp=DATA.sp.get(i);if(!sp)return;o[i]=[(1-Math.pow(1-(WT[c]||.03),stay/90))*s,(k[i]?3:sp[2]==='Endemic'||sp[2]==='Threatened'?2:1)*(want?(want[i]?.25:2):1)]}
  Object.keys(p.b).forEach(function(i){add(i,p.b[i])});p.key.forEach(function(i){if(!p.b[i])add(i,0)});return o};
function gain(sets,miss){var s=0;sets.forEach(function(v){for(var i in v){var m=miss[i]==null?1:miss[i];s+=m*v[i][0]*v[i][1];miss[i]=m*(1-v[i][0])}});return s}
function perms(a){if(a.length<2)return [a];var o=[];a.forEach(function(x,i){perms(a.slice(0,i).concat(a.slice(i+1))).forEach(function(r){o.push([x].concat(r))})});return o}
function sets(a,n){var o=[];(function f(i,c){if(c.length)o.push(c);if(c.length<n)for(var j=i;j<a.length;j++)f(j+1,c.concat(a[j]))})(0,[]);return o}
/* q: {home, kind: half|day|weekend, date, far (minutes), want (ids already done) or null, hc} -> up to three plans */
P.build=function(q){var next=new Date(q.date.getFullYear(),q.date.getMonth(),q.date.getDate()+1),mo=q.date.getMonth(),V={};
  var ids=city.p.filter(function(id){var p=P.place(id);return !(p.hc&&!q.hc)&&!p.appt&&P.drive(q.home,id)<=q.far});
  var PEN=.07,MAXT={half:330,day:630,weekend:660}[q.kind],T=function(id){var s=P.place(id).stay;return q.kind==='half'?Math.max(45,Math.round(s*.75/15)*15):s};ids.forEach(function(id){V[id]=P.vec(id,mo,q.want,T(id))});   // a longer stay finds more of what is there
  function best(start,end,date,miss,skip,n,must){var L=[],cap=MAXT;sets(ids.filter(function(i){return !skip[i]}),n).forEach(function(s){if(must&&s.indexOf(must)<0)return;var st=s.reduce(function(a,i){return a+T(i)},0);if(st>cap)return;var b=null;
      perms(s).forEach(function(r){if(must&&r[r.length-1]!==must)return;var d=P.day(start,end,r.map(function(i){return [i,T(i)]}),date);if(d.bad||d.total>cap)return;var w=d.drive+(d.stops.reduce(function(a,x){return a+(x.wait||0)},0));if(!b||w<b.w)b={w:w,d:d}});
      if(b){var m={};if(miss)for(var k in miss)m[k]=miss[k];b.s=gain(s.map(function(i){return V[i]}),m)-PEN*b.w;b.m=m;b.ids=s;L.push(b)}});
    return L.sort(function(a,b){return b.s-a.s})}
  function differ(L){var o=[];L.some(function(x){if(o.every(function(y){var c=x.ids.filter(function(i){return y.ids.indexOf(i)>=0}).length;return c/Math.min(x.ids.length,y.ids.length)<.5||(c===0)}))o.push(x);return o.length===3});return o}
  if(q.kind!=='weekend'){var all=best(q.home,q.home,q.date,null,{},q.kind==='half'?2:4),L=differ(all).slice(0,2),big=q.kind==='day'&&all.filter(function(x){return x.ids.length===1&&P.place(x.ids[0]).stay>=180&&!(L[0].ids.length===1&&L[0].ids[0]===x.ids[0])})[0];
    return L.map(function(x,i){return {t:i?'A different mix':'Best mix',days:[pack(x.d)],ids:x.ids,s:x.s}}).concat(big?[{t:'One big place',days:[pack(big.d)],ids:big.ids,s:big.s}]:[])}
  // a weekend: sleep near the last stop of the first day, or go home in between. Both kinds are offered where both work.
  function two(end){var o=null,near={};if(end!==q.home)ids.forEach(function(i){if(P.drive(q.home,i)<=35)near[i]=1});   // a weekend away leaves the places close to home for another day
    best(q.home,end,q.date,null,near,3,end===q.home?null:end).slice(0,3).forEach(function(a){var sk={};Object.keys(near).concat(a.ids).forEach(function(i){sk[i]=1});var c=best(end,q.home,next,a.m,sk,3)[0];if(c&&(!o||a.s+c.s>o.s))o={s:a.s+c.s,t:end===q.home?'Home both nights':'Weekend away',ids:a.ids.concat(c.ids),days:[pack(a.d),pack(c.d)],sleep:end===q.home?'':end}});return o}
  var out=ids.filter(function(b){return P.drive(q.home,b)>=75}).map(two).filter(Boolean).sort(function(a,b){return b.s-a.s}),o=out.slice(0,1),h=two(q.home);
  out.slice(1).some(function(x){var n=x.ids.filter(function(i){return o[0].ids.indexOf(i)>=0}).length;if(x.sleep!==o[0].sleep&&n/Math.min(x.ids.length,o[0].ids.length)<=.6){o.push(x);return true}});
  return o.concat(h?[h]:[])};
function pack(d){return {start:d.start,end:d.end,stops:d.stops.map(function(x){return [x.id,x.stay]})}}
/* the birds of one stop, sorted for the page */
P.birds=function(id,month,want){var p=P.place(id),o={top:[],com:[],reg:[],off:[]},k={};p.key.forEach(function(i){k[i]=1});
  var all=Object.keys(p.b).map(Number);p.key.forEach(function(i){if(!p.b[i])all.push(i)});
  all.forEach(function(i){var s=DATA.sp.get(i);if(!s)return;var c=p.b[i]||0,x={id:i,n:s[0],c:c,tag:s[2],key:!!k[i],need:!!want&&!want[i]};
    if(P.season(i,month)<.2){if(k[i])o.off.push(x);return}
    if(k[i]||c>=2&&(s[2]==='Endemic'||s[2]==='Threatened'))o.top.push(x);if(c===3)o.com.push(x);else if(c===2)o.reg.push(x)});
  o.top.sort(function(a,b){return (want?b.need-a.need:0)||b.key-a.key||b.c-a.c||(a.n<b.n?-1:1)});function az(a,b){return (want?b.need-a.need:0)||(a.n<b.n?-1:1)}o.com.sort(az);o.reg.sort(az);return o};
if(typeof module!=='undefined')module.exports=P;g.LiferPlan=P})(typeof window!=='undefined'?window:globalThis);
