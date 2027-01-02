/* LIFER CHALLENGES: the rules. One file, no page code, used in three places: the app, the server (copied into the Worker by
   tools/build_challenges.py) and the tests. Nothing here reads or writes sightings, trips, checklists or life lists.

   How an attempt works: it holds the list of decisions the player made, in order. The score, the feedback and the progress are always
   worked out again from that list and the reviewed answer key, so a changed score cannot be believed and a reload loses nothing. */
(function(root,make){if(typeof module==='object'&&module.exports)module.exports=make();else root.LiferChallengeEngine=make()})(typeof self!=='undefined'?self:this,function(){
'use strict';
var GAMES=['tick','ear','difference','mystery'];
var SKILLS={visual:'Visual identification',calls:'Bird calls',plumage:'Plumage'};
var BANDS={1:'Familiar',2:'Challenging',3:'Specialist'};
var EARBAND={beginner:1,intermediate:2,advanced:2,expert:3,insane:3};

/* Every number that may be tuned in playtesting, kept by version. A result remembers the version it was played under. To change a number, add a
   new version and set RULES to it: never edit an old one. */
var RULES='2027.1';
var CFG={'2027.1':{
  tick:{rounds:5,right:200,wrong:-50,aidCost:25,aids:3,max:1000,viewMs:3000},
  ear:{rounds:5,right:200,max:1000},
  difference:{rounds:5,each:100,miss:50,misses:2,margin:.025},
  mystery:{values:[1000,800,600,400,200,100],misses:3,max:1000,repeatDays:90},
  window:10,provisional:5,
  tiers:[
    {n:1,name:'Beginner',sessions:1,mean:0,positive:true},
    {n:2,name:'Intermediate',sessions:3,mean:60},
    {n:3,name:'Advanced',sessions:5,mean:75,hard:{n:2,score:75,band:2}},
    {n:4,name:'Expert',sessions:7,mean:85,hard:{n:3,score:85,band:2},top:{n:1,score:85,band:3}},
    {n:5,name:'Master',sessions:10,mean:95,top:{n:4,score:95,band:3}}],
  titles:[['Hatchling',0,0],['Fledgling',1,0],['Backyard Birder',3,2],['Casual Birder',5,5],['Keen Birder',7,10],['Experienced Birder',9,20],['Advanced Birder',11,35],['Expert Birder',13,60],['Master Birder',16,100],['Birding Legend',19,150]],
  skillWindow:50,skillMin:5,masterExamples:2,
  review:[1,3,7],reviewMax:5,
  badges:{family:{species:5,dates:2},cisticola:10,raptor:30,night:10,wader:25,golden:{right:95,of:100},eagle:20,dodgy:{run:50,ids:25},field:500,centurion:100}
}};
function cfg(v){return CFG[v]||CFG[RULES]}

/* ---------- small tools ---------- */
function Err(code,msg,more){var e=new Error(msg||code);e.code=code;if(more)for(var k in more)e[k]=more[k];return e}
function hash(s){var h=2166136261,i;s=String(s);for(i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619)}h^=h>>>16;h=Math.imul(h,2246822507);h^=h>>>13;h=Math.imul(h,3266489909);h^=h>>>16;return h>>>0}
function roll(){return hash([].join.call(arguments,'|'))/4294967296}
function shuffle(a,seed){return a.map(function(x,i){return [hash(seed+'|'+i+'|'+(x&&x.id!=null?x.id:x)),i,x]}).sort(function(p,q){return p[0]-q[0]||p[1]-q[1]}).map(function(x){return x[2]})}
function has(a,x){return a.indexOf(x)>=0}
function uniq(a){return a.filter(function(x,i){return a.indexOf(x)===i})}
function sameSet(a,b){a=uniq(a);b=uniq(b);return a.length===b.length&&a.every(function(x){return has(b,x)})}
function clone(x){return JSON.parse(JSON.stringify(x))}
/* Dates. South Africa is two hours ahead of UTC all year. */
var DAY=864e5;
function sast(t){return new Date(+t+72e5).toISOString().slice(0,10)}
function dnum(d){return Math.round(Date.parse(d+'T00:00:00Z')/DAY)}
function dstr(n){return new Date(n*DAY).toISOString().slice(0,10)}
function addDays(d,n){return dstr(dnum(d)+n)}
function weekStart(d){var n=dnum(d);return dstr(n-((n+3)%7+7)%7)}           // weeks begin on Monday
function periodFrom(p,today){return p==='today'?today:p==='week'?weekStart(today):p==='month'?today.slice(0,8)+'01':'0000-00-00'}

/* ---------- the four games: start(), then apply() one decision at a time ---------- */
var G={};
function need(ok,code,msg,more){if(!ok)throw Err(code,msg,more)}
function rounds(s,ch){return ch.items.length}
// A skipped question scores nothing and costs nothing. It is not a mistake, so it says nothing about a skill and is not brought back to practise.
function skipped(it,sp){return {id:it.id,stim:it.id,sp:sp,pick:[],skill:null,out:'skipped',right:false,aided:false,unique:false,credit:[],tag:null}}
function advance(s,ch){if(s.i+1>=ch.items.length)s.over=true;else{s.i++;s.phase='play'}}

/* 01 Would You Tick It? */
G.tick={
  start:function(ch,c){return {i:0,phase:'brief',left:c.tick.aids,shown:false,aids:ch.items.map(function(){return []}),res:[]}},
  // Is the bird identifiable from exactly what the player has seen or heard so far?
  solved:function(k,aids){return (k.solve||[]).some(function(need){return need.every(function(a){return has(aids,a)})})},
  apply:function(s,d,ch,key,c){var it=ch.items[s.i],k=key.items[it.id],aids=s.aids[s.i];
    if(d.t==='skip'){need(s.phase!=='told','order');s.res.push({v:'skipped',p:0,c:'pass',cost:0,skip:true});s.phase='told';G.tick.apply(s,{t:'next'},ch,key,c);return}
    if(d.t==='ready'){need(s.phase==='brief','order');s.phase='play';return}
    if(d.t==='aid'){need(s.phase==='play','order');if(has(aids,d.a))return false;need(has(it.aids,d.a),'noaid','That help is not available here.');need(s.left>0,'noaids','You have used all three.');s.left--;aids.push(d.a);return}
    if(d.t==='lock'){need(s.phase==='play','order');need(d.c==='pass'||it.choices.indexOf(d.c)>=0,'choice','Pick one of the answers.');
      var sure=G.tick.solved(k,aids),p,v;
      if(d.c==='pass'){v=sure?'missed':'leave';p=sure?0:c.tick.right}
      else if(sure&&d.c===k.sp){v='good';p=c.tick.right}else{v='dodgy';p=c.tick.wrong}
      s.res.push({v:v,p:p,c:d.c,cost:aids.length*c.tick.aidCost,sure:sure});s.phase='told';return}
    if(d.t==='next'){need(s.phase==='told','order');if(s.i+1>=ch.items.length)s.over=true;else{s.i++;s.phase='brief'}return}
    need(false,'what')},
  raw:function(s){return Math.max(0,s.res.reduce(function(a,r){return a+r.p-r.cost},0))},
  max:function(ch,c){return ch.items.length*c.tick.right},
  items:function(s,ch,key){return s.res.map(function(r,i){var it=ch.items[i],k=key.items[it.id],right=r.v==='good'||r.v==='leave';
    if(r.skip)return skipped(it,[k.sp]);
    return {id:it.id,stim:k.stim||it.id,sp:[k.sp],pick:r.c==='pass'?[]:[r.c],skill:r.sure?'visual':null,out:r.v,right:right,aided:s.aids[i].length>0,unique:r.sure,
      credit:r.v==='good'&&!s.aids[i].length?[k.sp]:[],tag:k.tag}})}
};

/* 02 Birding by Ear. An answer is a set of birds: one, or for Expert every bird in the foreground. */
G.ear={
  start:function(){return {i:0,phase:'play',res:[]}},
  apply:function(s,d,ch,key,c){var it=ch.items[s.i],k=key.items[it.id];
    if(d.t==='skip'){need(s.phase==='play','order');s.res.push({ok:false,a:[],p:0,part:0,skip:true});advance(s,ch);return}
    if(d.t==='answer'){need(s.phase==='play','order');var a=uniq(d.sp||[]);need(a.length===(it.pick||1),'count','Choose '+(it.pick||1)+'.');
      if(it.choices)need(a.every(function(x){return has(it.choices,x)}),'choice','Pick from the list.');
      var ok=sameSet(a,k.sp);s.res.push({ok:ok,a:a,p:ok?c.ear.right:0,part:a.filter(function(x){return has(k.sp,x)}).length});s.phase='told';return}
    if(d.t==='next'){need(s.phase==='told','order');advance(s,ch);return}
    need(false,'what')},
  raw:function(s){return s.res.reduce(function(a,r){return a+r.p},0)},
  max:function(ch,c){return ch.items.length*c.ear.right},
  items:function(s,ch,key){return s.res.map(function(r,i){var it=ch.items[i],k=key.items[it.id];
    if(r.skip)return skipped(it,k.sp);
    return {id:it.id,stim:k.stim||it.id,sp:k.sp,pick:r.a,skill:'calls',out:r.ok?'right':'wrong',right:r.ok,aided:false,unique:true,credit:r.ok?k.sp.slice():[],audio:true,tag:k.tag}})}
};

/* 03 Spot the Difference. Points are in the picture's own coordinates, 0 to 1 from its top left corner. */
function inPoly(x,y,p){var r=false,i,j;for(i=0,j=p.length-1;i<p.length;j=i++){var a=p[i],b=p[j];if((a[1]>y)!==(b[1]>y)&&x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])r=!r}return r}
function segDist(x,y,a,b){var dx=b[0]-a[0],dy=b[1]-a[1],l=dx*dx+dy*dy,t=l?Math.max(0,Math.min(1,((x-a[0])*dx+(y-a[1])*dy)/l)):0;return Math.hypot(x-a[0]-t*dx,y-a[1]-t*dy)}
function near(x,y,p,m){if(inPoly(x,y,p))return true;for(var i=0;i<p.length;i++)if(segDist(x,y,p[i],p[(i+1)%p.length])<=m)return true;return false}
function hits(regions,x,y,m){var inside=[],close=[];Object.keys(regions||{}).forEach(function(f){if(inPoly(x,y,regions[f]))inside.push(f);else if(near(x,y,regions[f],m))close.push(f)});return inside.length?inside:close}
// A tap on the screen, turned back into a point on the picture. v: the box (W,H), the picture's natural size (w,h), zoom, and how far it was dragged (x,y).
function toImage(tx,ty,v){var f=Math.min(v.W/v.w,v.H/v.h),dw=v.w*f,dh=v.h*f,z=v.z||1,x=(tx-v.W/2-(v.x||0))/z+v.W/2,y=(ty-v.H/2-(v.y||0))/z+v.H/2;return {x:(x-(v.W-dw)/2)/dw,y:(y-(v.H-dh)/2)/dh}}
function fromImage(ix,iy,v){var f=Math.min(v.W/v.w,v.H/v.h),dw=v.w*f,dh=v.h*f,z=v.z||1,x=(v.W-dw)/2+ix*dw,y=(v.H-dh)/2+iy*dh;return {x:(x-v.W/2)*z+v.W/2+(v.x||0),y:(y-v.H/2)*z+v.H/2+(v.y||0)}}
G.difference={
  start:function(){return {i:0,phase:'play',found:[],miss:[],res:[]}},
  // which named feature a decision means: picked by name, or by where the marker sits
  feature:function(d,it,k,c){if(d.f){need(it.features.some(function(f){return f.id===d.f}),'choice','Pick a feature from the list.');return d.f}
    var b=it.birds[d.b];need(b,'choice','Put the marker on a bird.');need(d.rev===b.rev,'stale','The picture has changed. Put the marker down again.');
    var h=hits(k.regions[d.b],d.x,d.y,c.difference.margin);if(h.length>1)throw Err('which','Which feature do you mean?',{features:h});
    need(h.length,'none','That spot is not one of the choices here, so nothing was lost. Try another part of the bird.');return h[0]},
  // two kinds of round: find the differences, or (kind 'which') say which of the unnamed birds is the one asked for
  // every real difference is worth the same. A wrong pick costs half of one, and the second wrong pick ends the round.
  apply:function(s,d,ch,key,c){var it=ch.items[s.i],k=key.items[it.id],C=c.difference;
    function shut(){var n=k.marks.length;s.res.push({ok:s.found.length===n&&!s.miss.length,n:n,found:s.found,miss:s.miss,p:Math.max(0,s.found.length*C.each-s.miss.length*C.miss)});s.found=[];s.miss=[];s.phase='told'}
    // skipping keeps what was already found in this pair, and any wrong pick still costs
    if(d.t==='skip'){need(s.phase==='play','order');if(it.kind==='which')s.res.push({which:true,ok:false,n:1,b:-1,found:[],miss:[],p:0,skip:true});else{var any=s.found.length||s.miss.length;shut();if(!any)s.res[s.res.length-1].skip=true}advance(s,ch);return}
    if(d.t==='which'){need(s.phase==='play'&&it.kind==='which','order');need(d.b===-1||it.birds[d.b],'choice','Choose a bird.');
      var yes=d.b===k.b;s.res.push({which:true,ok:yes,n:1,b:d.b,found:yes?[0]:[],miss:[],p:yes?C.each:d.b<0?0:-C.miss});s.phase='told';return}
    if(d.t==='check'){need(s.phase==='play'&&it.kind!=='which','order');var f=G.difference.feature(d,it,k,c),g=-1;k.marks.forEach(function(m,i){if(has(m.f,f))g=i});
      if(g>=0?has(s.found,g):has(s.miss,f))return false;   // already picked: it neither scores nor costs again
      if(g>=0)s.found.push(g);else s.miss.push(f);
      if(s.found.length===k.marks.length||s.miss.length>=C.misses)shut();return}
    if(d.t==='stop'){need(s.phase==='play'&&it.kind!=='which','order');shut();return}
    if(d.t==='next'){need(s.phase==='told','order');advance(s,ch);return}
    need(false,'what')},
  raw:function(s){return Math.max(0,s.res.reduce(function(a,r){return a+r.p},0))},
  max:function(ch,c){return ch.items.reduce(function(a,it){return a+it.n},0)*c.difference.each},
  items:function(s,ch,key){return s.res.map(function(r,i){var it=ch.items[i],k=key.items[it.id];
    if(r.skip){var z=skipped(it,it.birds.map(function(b){return b.sp}));z.n=r.n;z.found=0;z.miss=[];z.which=!!r.which;return z}
    return {id:it.id,stim:it.id,sp:it.birds.map(function(b){return b.sp}),pick:[],n:r.n,found:r.found.length,miss:r.miss,skill:'plumage',which:!!r.which,out:r.ok?'right':r.p>0||r.which&&r.b<0?'second':'wrong',right:r.ok,aided:false,unique:true,credit:[],tag:k.tag}})}
};

/* 04 The Mystery Bird */
G.mystery={
  start:function(){return {clue:0,wrong:0,log:[],guesses:[],out:null}},
  apply:function(s,d,ch,key,c){var k=key.items[ch.items[0].id],last=c.mystery.values.length-1;
    if(d.t==='clue'){need(s.clue<last,'last','There are no more clues.');s.log[s.clue]=s.log[s.clue]||'skip';s.clue++;return}
    if(d.t==='guess'){need(d.sp!=null,'choice','Pick a bird from the list.');need(!has(s.guesses,d.sp),'again','You have already tried that bird.');
      s.guesses.push(d.sp);if(d.sp===k.sp){s.log[s.clue]='solve';s.out='solved';s.over=true;return}
      s.wrong++;s.log[s.clue]='miss';if(s.wrong>=c.mystery.misses||s.clue>=last){s.out='lost';s.over=true}else s.clue++;return}
    if(d.t==='give'){if(!s.log[s.clue])s.log[s.clue]='skip';s.out='gave up';s.over=true;return}
    need(false,'what')},
  raw:function(s,ch,key,c){return s.out==='solved'?c.mystery.values[s.clue]:0},
  max:function(ch,c){return c.mystery.max},
  strip:function(s,c){return c.mystery.values.map(function(_,i){return s.log[i]||'unseen'})},
  // A skill is only tested when the player guessed from the silhouette alone, and only when a reviewer marked that silhouette as enough on its own.
  items:function(s,ch,key){var it=ch.items[0],k=key.items[it.id],firstGuess=s.log[0]==='solve'||s.log[0]==='miss',tested=!!k.enough&&firstGuess,right=s.out==='solved',clean=right&&s.clue===0&&s.guesses.length===1;
    return [{id:it.id,stim:k.stim||it.id,sp:[k.sp],pick:s.guesses.slice(),clue:s.clue+1,skill:tested?'visual':null,out:right?'right':'wrong',right:clean,aided:right&&!clean,unique:!!k.enough,credit:clean&&k.enough?[k.sp]:[],tag:s.out==='gave up'&&!s.guesses.length?null:k.tag}]}
};

/* ---------- attempts ---------- */
// The 0 to 100 session score.
function sessionScore(game,raw,max){return max>0?raw/max*100:null}
function begin(o){var ch=o.ch;need(G[ch.game],'game');
  var rated=!!o.rated;
  return {aid:o.aid||(rated?['r',o.date,ch.game,o.player].join('_'):['p',o.player,(+o.now||0).toString(36),(o.salt||hash(Math.random()+''+o.now).toString(36))].join('_')),
    player:o.player,game:ch.game,cid:ch.id,no:ch.no||null,date:o.date,mode:ch.mode||'',band:ch.band||0,crev:ch.rev||'',rules:RULES,
    kind:rated?'rated':'practice',demo:!!o.demo,why:rated?'':(o.why||'practice'),order:ch.items.map(function(x){return x.id}),start:new Date(+o.now).toISOString(),end:null,dec:[]}}
function replay(ch,key,dec,rules){var c=cfg(rules),s=G[ch.game].start(ch,c);dec.forEach(function(d){need(!s.over,'over','This round is finished.');G[ch.game].apply(s,d,ch,key,c)});return s}
function act(att,ch,key,d,now){need(!att.end,'over','This round is finished.');need(att.cid===ch.id&&att.crev===(ch.rev||''),'content','This puzzle has changed.');
  var c=cfg(att.rules),s=replay(ch,key,att.dec,att.rules),r=G[ch.game].apply(s,d,ch,key,c);if(r===false)return {att:att,state:s,same:true};
  var a=clone(att);a.dec.push(clone(d));if(s.over)close(a,ch,key,s,now);return {att:a,state:s}}
function close(a,ch,key,s,now){var c=cfg(a.rules),g=G[ch.game];a.end=new Date(+now).toISOString();a.raw=g.raw(s,ch,key,c);a.max=g.max(ch,c);a.score=sessionScore(ch.game,a.raw,a.max);a.items=g.items(s,ch,key,c)}
// The server's check. Plays the decisions through the reviewed puzzle and returns the attempt as it should be, whatever score was sent.
function verify(sent,ch,key){need(sent&&sent.cid===ch.id&&sent.game===ch.game,'content','That is not this puzzle.');need((sent.crev||'')===(ch.rev||''),'content','That puzzle has changed since.');need(CFG[sent.rules],'rules','Those rules are not known.');
  need((sent.mode||'')===(ch.mode||'')&&(sent.band||0)===(ch.band||0),'mode','That is not the mode this puzzle was published in.');
  need(JSON.stringify(sent.order)===JSON.stringify(ch.items.map(function(x){return x.id})),'order','The questions do not match.');need(Array.isArray(sent.dec)&&sent.dec.length<=400,'decisions','The answers are missing.');
  var a=clone(sent),s;delete a.raw;delete a.max;delete a.score;delete a.items;a.end=null;
  s=replay(ch,key,a.dec,a.rules);
  if(s.over)close(a,ch,key,s,sent.end&&!isNaN(Date.parse(sent.end))?Date.parse(sent.end):Date.now());return a}
// Bring two sets of attempts together (two tabs, two devices, a guest signing in). Safe to run any number of times, in any order.
function mergeOne(a,b){if(!a)return b;if(!b)return a;if(!!a.end!==!!b.end)return a.end?a:b;if(a.dec.length!==b.dec.length)return a.dec.length>b.dec.length?a:b;return JSON.stringify(a)<=JSON.stringify(b)?a:b}
function merge(){var m={};[].forEach.call(arguments,function(list){(list||[]).forEach(function(a){if(a&&a.aid)m[a.aid]=mergeOne(m[a.aid],a)})});return Object.keys(m).sort().map(function(k){return m[k]})}
// A guest signs in: their attempts move to the account. If both hold a rated attempt for the same game and date, the one started first stays rated and the other is kept as practice.
function claim(list,guest,uid){var mine=pinned(list.filter(function(a){return a.player===uid}));return merge(list.map(function(a){if(a.player!==guest)return a;a=clone(a);a.player=uid;if(a.kind!=='rated'){a.aid=a.aid.split('_'+guest+'_').join('_'+uid+'_');return a}
    var k=a.game+'|'+a.date,o=mine[k];if(!o||a.start<o.start||(a.start===o.start&&a.dec.length>o.dec.length)){a.aid='r_'+a.date+'_'+a.game+'_'+uid;return a}a.aid='p_'+uid+'_'+hash(a.aid).toString(36);a.kind='practice';a.why='replay';return a}).concat()
  .reduce(function(out,a){if(a.kind==='rated'&&a.player===uid){var i=-1;out.forEach(function(x,n){if(x.aid===a.aid)i=n});if(i>=0){var x=out[i],first=a.start<x.start?a:x,late=first===a?x:a;out[i]=first;if(JSON.stringify(a)!==JSON.stringify(x)&&a.start!==x.start){late=clone(late);late.aid='p_'+uid+'_'+hash(late.aid+late.start).toString(36);late.kind='practice';late.why='replay';out.push(late)}else if(a.dec.length>x.dec.length)out[i]=a;return out}}out.push(a);return out},[]))}
// One authoritative rated attempt for each game and date: the one started first. It counts once it is finished.
function pinned(list){var m={};list.forEach(function(a){if(a.kind!=='rated')return;var k=a.game+'|'+a.date,o=m[k];if(!o||a.start<o.start||(a.start===o.start&&a.aid<o.aid))m[k]=a});return m}
function eligible(list,o){o=o||{};var v=o.void||{},p=pinned(list.filter(function(a){return !!a.demo===!!o.demo}));
  return Object.keys(p).map(function(k){return p[k]}).filter(function(a){return a.end&&a.score!=null&&!voided(a,v)}).sort(function(a,b){return a.date<b.date?-1:a.date>b.date?1:a.game<b.game?-1:1})}
function voided(a,v){if(!v)return '';return v[a.cid]||(a.order||[]).map(function(i){return v[i]}).filter(Boolean)[0]||''}   // one withdrawn question holds back the whole puzzle
function whyNot(a,list,o){o=o||{};if(!a.end)return 'Not finished yet.';if(a.kind!=='rated')return {replay:'A replay is practice.',archive:'Past puzzles are practice.',drill:'This was a practice session.'}[a.why]||'This was practice.';var x=voided(a,o.void);if(x)return 'This puzzle was withdrawn: '+x;var p=pinned(list)[a.game+'|'+a.date];if(p&&p.aid!==a.aid)return 'You had already started this puzzle.';return ''}

/* ---------- levels ---------- */
function meets(t,w,mean){function n(x){return w.filter(function(a){return a.score>=x.score&&a.band>=x.band}).length}
  if(w.length<t.sessions||mean<t.mean)return false;if(t.positive&&!w.some(function(a){return a.score>0}))return false;if(t.hard&&n(t.hard)<t.hard.n)return false;if(t.top&&n(t.top)<t.top.n)return false;return true}
function avg(w){return w.length?w.reduce(function(s,a){return s+a.score},0)/w.length:0}
function gameRecord(list,rules){   // list: this game's counted attempts in date order
  var tier=0,awards=[],w=[],mean=0,c;
  list.forEach(function(a,i){c=cfg(a.rules);w=list.slice(Math.max(0,i+1-c.window),i+1);mean=avg(w);
    var top=0;c.tiers.forEach(function(t){if(meets(t,w,mean))top=Math.max(top,t.n)});
    for(;tier<top;)awards.push({tier:++tier,date:a.date,aid:a.aid,rules:a.rules})});
  c=cfg(rules);return {played:list.length,tier:tier,name:tier?c.tiers[tier-1].name:'Unplayed',awards:awards,form:list.length?mean:null,sample:w.length,provisional:w.length<c.provisional,next:nextStep(tier,w,mean,c),best:list.length?Math.max.apply(null,list.map(function(a){return a.raw})):null,top:list.length?Math.max.apply(null,list.map(function(a){return a.score})):null}}
function nextStep(tier,w,mean,c){var t=c.tiers[tier];if(!t)return {done:true,text:'You have reached Master.'};
  var need=[],m=w.length,k;
  if(m<t.sessions){k=t.sessions-m;need.push('Play '+(k===1?'one more daily game':k+' more daily games')+'.')}
  function hard(x,label){var h=w.filter(function(a){return a.score>=x.score&&a.band>=x.band}).length,k=x.n-h;if(k>0)need.push('Score '+x.score+' or more on '+(k===1?'one more ':k+' more ')+label+' round'+(k===1?'':'s')+'.')}
  if(t.positive&&!w.some(function(a){return a.score>0})&&m)need.push('Finish a daily game with a score above zero.');
  if(t.top)hard(t.top,'specialist');if(t.hard)hard(t.hard,'challenging');
  if(m&&mean<t.mean)need.push('Bring your average up to '+t.mean+'. It is '+Math.floor(mean*10)/10+' over your last '+m+'.');
  return {tier:t.n,name:t.name,need:need,text:need[0]||'Keep playing.',got:Math.min(m,t.sessions),of:t.sessions}}
function overall(points,mastered,rules){var T=cfg(rules).titles,l=0;T.forEach(function(t,i){if(points>=t[1]&&mastered>=t[2])l=i});var n=T[l+1];
  return {level:l+1,title:T[l][0],points:points,mastered:mastered,next:n?{level:l+2,title:n[0],points:n[1],mastered:n[2],morePoints:Math.max(0,n[1]-points),moreSpecies:Math.max(0,n[2]-mastered)}:null}}

/* ---------- streaks, mastery, skills, badges ---------- */
function streaks(dates,today){var d=uniq(dates).sort(),best=0,run=0,prev=null,cur=0;d.forEach(function(x){var n=dnum(x);run=prev!=null&&n===prev+1?run+1:1;best=Math.max(best,run);prev=n});
  if(prev!=null&&(prev===dnum(today)||prev===dnum(today)-1))cur=run;return {current:cur,best:best,days:d.length,today:has(d,today)}}
function credits(list){var out=[];list.forEach(function(a){(a.items||[]).forEach(function(x){if(x.right&&!x.aided&&x.unique)(x.credit||[]).forEach(function(sp){out.push({sp:sp,stim:x.stim,date:a.date,skill:x.skill,audio:!!x.audio,aid:a.aid})})})});return out}
function pairUp(c,test){for(var j=1;j<c.length;j++)for(var i=0;i<j;i++)if(c[i].date!==c[j].date&&c[i].stim!==c[j].stim&&(!test||test(c[i],c[j])))return c[j].date;return null}
function mastery(cr,o){var by={},out={any:{},calls:{},multi:{}},alias=o&&o.alias||{};cr.forEach(function(c){var id=alias[c.sp]||c.sp;(by[id]=by[id]||[]).push(c)});
  Object.keys(by).forEach(function(id){var c=by[id].slice().sort(function(a,b){return a.date<b.date?-1:a.date>b.date?1:0}),d;
    if(d=pairUp(c))out.any[id]=d;if(d=pairUp(c.filter(function(x){return x.audio})))out.calls[id]=d;if(d=pairUp(c,function(a,b){return a.skill!==b.skill}))out.multi[id]=d});return out}
function skills(list,rules){var c=cfg(rules),m={};Object.keys(SKILLS).forEach(function(k){m[k]=[]});
  list.forEach(function(a){(a.items||[]).forEach(function(x){if(x.skill&&x.unique&&m[x.skill])m[x.skill].push(x.right&&!x.aided?1:0)})});
  return Object.keys(SKILLS).map(function(k){var l=m[k].slice(-c.skillWindow),r=l.reduce(function(a,b){return a+b},0);return {id:k,name:SKILLS[k],n:l.length,right:r,rate:l.length?r/l.length:null,state:!l.length?'Not assessed':l.length<c.skillMin?'Still learning':'Measured'}})}
function dates2(o){return Object.keys(o).map(function(k){return o[k]}).sort()}
function badges(list,cr,ms,st,cat,o){   // cat: species groups {fam:{id:family}, sets:{cisticola:[],raptor:[],night:[],wader:[]}, support:{badge:how many the catalogue can support}}
  var B=cfg(o&&o.rules).badges,out=[],fam=cat&&cat.fam||{},sets=cat&&cat.sets||{},sup=cat&&cat.support||{};
  function add(id,name,rule,count,target,date,more){var s=sup[id],short=s!=null&&s<target,b={id:id,name:name,rule:rule,count:Math.min(count,target),target:target,date:date||null,got:!!date,future:!date&&short,missing:short?target-s:0};if(more)for(var k in more)b[k]=more[k];out.push(b)}
  function inSet(m,ids){var r={};Object.keys(m).forEach(function(i){if(has(ids||[],+i))r[i]=m[i]});return dates2(r)}
  // families
  var F={};cr.slice().sort(function(a,b){return a.date<b.date?-1:1}).forEach(function(c){var f=fam[c.sp];if(!f)return;var x=F[f]=F[f]||{sp:[],dates:[],date:null};if(!has(x.sp,c.sp))x.sp.push(c.sp);if(!has(x.dates,c.date))x.dates.push(c.date);if(!x.date&&x.sp.length>=B.family.species&&x.dates.length>=B.family.dates)x.date=c.date});
  var fs=Object.keys(F).sort(function(a,b){return (F[b].date?1:0)-(F[a].date?1:0)||F[b].sp.length-F[a].sp.length||(a<b?-1:1)}).slice(0,60);
  fs.forEach(function(f){var x=F[f];add('family:'+f,'Family: '+f,'Identify five distinct species in this family without help, across at least two dates.',x.sp.length,B.family.species,x.date,{family:f})});
  function master(id,name,rule,m,ids,target){var d=ids?inSet(m,ids):dates2(m);add(id,name,rule,d.length,target,d[target-1])}
  master('cisticola','Cisticola Whisperer','Master ten cisticola species by call.',ms.calls,sets.cisticola||[],B.cisticola);
  master('raptor','Raptor Specialist','Master 30 distinct raptor species.',ms.any,sets.raptor||[],B.raptor);
  master('night','Night Owl','Master ten nocturnal species by call.',ms.calls,sets.night||[],B.night);
  master('wader','Wader Wizard','Master 25 distinct wader species.',ms.any,sets.wader||[],B.wader);
  var ear=[],gd=null,eagle=[],run=0,ids=0,dd=null,bestRun=0,runNow=0;
  list.forEach(function(a){
    if(a.game==='ear')(a.items||[]).forEach(function(x){ear.push(x.right&&!x.aided?1:0);if(!gd&&ear.length>=B.golden.of&&ear.slice(-B.golden.of).reduce(function(p,q){return p+q},0)>=B.golden.right)gd=a.date});
    if(a.game==='difference'&&a.items&&a.items.length&&a.items.every(function(x){return x.right}))eagle.push(a.date);
    if(a.game==='tick')(a.items||[]).forEach(function(x){if(x.out==='skipped')return;if(x.out==='dodgy'){run=0;ids=0}else{run++;if(x.out==='good')ids++}runNow=run;bestRun=Math.max(bestRun,run);if(!dd&&run>=B.dodgy.run&&ids>=B.dodgy.ids)dd=a.date})});
  var last=ear.slice(-B.golden.of),lr=last.reduce(function(p,q){return p+q},0);
  add('golden','Golden Ear','Answer at least 95 of your latest 100 daily audio questions correctly and without help.',lr,B.golden.right,gd,{note:last.length<B.golden.of?last.length+' of '+B.golden.of+' questions answered so far.':''});
  add('eagle','Eagle Eye','Complete 20 perfect daily Spot the Difference sessions: every difference found and every bird named, with no wrong picks.',eagle.length,B.eagle,eagle[B.eagle-1]);
  add('dodgy','No Dodgy Ticks','Complete 50 daily encounters in a row in Would You Tick It? without an unsupported claim, with at least 25 supported identifications.',dd?B.dodgy.run:runNow,B.dodgy.run,dd,{note:ids+' of '+B.dodgy.ids+' supported identifications in this run.'});
  master('field','Field Guide','Master 500 distinct species, each with two identification skills.',ms.multi,null,B.field);
  // 100 days in a row
  var dd2=uniq(list.map(function(a){return a.date})).sort(),r=0,pv=null,cd=null;dd2.forEach(function(x){var n=dnum(x);r=pv!=null&&n===pv+1?r+1:1;pv=n;if(!cd&&r>=B.centurion)cd=x});
  add('centurion','Centurion','Complete a daily challenge on 100 calendar days in a row.',cd?B.centurion:st.current,B.centurion,cd);
  return out}

/* ---------- practice: what was missed comes back after one, three and seven days ---------- */
function reviews(list,today,rules){var step=cfg(rules).review,m={};
  list.filter(function(a){return a.end}).slice().sort(function(a,b){return a.end<b.end?-1:a.end>b.end?1:0}).forEach(function(a){(a.items||[]).forEach(function(x){if(!x.tag||x.out==='leave')return;
    var k=a.game+'|'+x.tag,r=m[k],day=sast(Date.parse(a.end)),miss=!x.right;
    if(miss)m[k]={game:a.game,tag:x.tag,stage:0,due:addDays(day,step[0]),day:day,sp:x.sp,pick:x.pick,skill:x.skill,out:x.out,used:uniq(((r&&r.used)||[]).concat([x.stim]))};
    else if(r&&day>=r.due){r.used=uniq(r.used.concat([x.stim]));r.stage++;r.day=day;if(r.stage>=step.length)delete m[k];else r.due=addDays(day,step[r.stage])}})});
  return Object.keys(m).map(function(k){var r=m[k];r.ready=r.due<=today;return r}).sort(function(a,b){return a.due<b.due?-1:a.due>b.due?1:a.tag<b.tag?-1:1})}

/* ---------- everything on the profile, worked out from the attempts each time ---------- */
function profile(list,o){o=o||{};var today=o.today||sast(Date.now()),el=eligible(list,o),games={},pts=0;
  GAMES.forEach(function(g){games[g]=gameRecord(el.filter(function(a){return a.game===g}),RULES);pts+=games[g].tier});
  var cr=credits(el),ms=mastery(cr,o),n=Object.keys(ms.any).length,st=streaks(el.map(function(a){return a.date}),today),ov=overall(pts,n,RULES),sk=skills(el,RULES);
  var bd=badges(el,cr,ms,st,o.cat,o),aw=[];
  GAMES.forEach(function(g){games[g].awards.forEach(function(a){aw.push({id:'tier:'+g+':'+a.tier,kind:'tier',game:g,tier:a.tier,name:cfg(a.rules).tiers[a.tier-1].name,date:a.date,rules:a.rules})})});
  for(var i=2;i<=ov.level;i++)aw.push({id:'title:'+i,kind:'title',level:i,name:cfg(RULES).titles[i-1][0],rules:RULES});
  bd.forEach(function(b){if(b.got)aw.push({id:'badge:'+b.id,kind:'badge',name:b.name,rule:b.rule,date:b.date,rules:RULES})});
  return {today:today,games:games,overall:ov,skills:sk,mastery:ms,streak:st,badges:bd,awards:aw,reviews:reviews(list.filter(function(a){return !!a.demo===!!o.demo}),today,RULES),counted:el.length,weak:weakest(sk)}}
function weakest(sk){var m=sk.filter(function(s){return s.state==='Measured'&&s.rate<1}).sort(function(a,b){return a.rate-b.rate});return m[0]||null}

/* ---------- leaderboards ----------
   sched: {date:{game:{cid,band}}} with void puzzles already taken out. rows: [{uid,game,date,cid,band,raw,score}], verified results only. */
function board(sched,rows,q){var today=q.today,from=periodFrom(q.period,today),games=q.game==='overall'?GAMES:[q.game],off={},P={},launch={},seen={};
  Object.keys(sched).forEach(function(d){if(d<from||d>today||(q.launch&&d<q.launch))return;games.forEach(function(g){var c=sched[d][g];if(!c||(q.band&&c.band!==+q.band))return;(off[g]=off[g]||{})[d]=c.cid})});
  rows.forEach(function(r){if(!off[r.game]||off[r.game][r.date]!==r.cid)return;var k=r.uid+'|'+r.game+'|'+r.date;if(seen[k])return;seen[k]=1;var p=P[r.uid]=P[r.uid]||{uid:r.uid,g:{}},x=p.g[r.game]=p.g[r.game]||{sum:0,raw:0,n:0};x.sum+=r.score;x.raw+=r.raw;x.n++});
  var open=Object.keys(off),list=Object.keys(P).map(function(u){var p=P[u],out={uid:p.uid},offered=0,played=0,t=0;
    open.forEach(function(g){var n=Object.keys(off[g]).length,x=p.g[g]||{sum:0,raw:0,n:0};offered+=n;played+=x.n;t+=x.sum/n});
    out.played=played;out.offered=offered;out.score=q.game==='overall'?t/open.length:q.period==='today'?(p.g[q.game]?p.g[q.game].raw:0):t;return out});
  return {rows:rank(list),offered:open.reduce(function(a,g){return a+Object.keys(off[g]).length},0),games:open,unit:q.game!=='overall'&&q.period==='today'?'points':'score'}}
function rank(l){l.sort(function(a,b){return b.score-a.score||(String(a.uid)<String(b.uid)?-1:1)});var r=0;l.forEach(function(x,i){if(!i||Math.abs(l[i-1].score-x.score)>1e-9)r=i+1;x.rank=r});return l}

/* ---------- the result card: never names a bird ---------- */
var NAMES={tick:'Would You Tick It?',ear:'Birding by Ear',difference:'Spot the Difference',mystery:'The Mystery Bird'};
var MARK={skipped:'⬜',good:'🟩',leave:'🟦',missed:'🟨',dodgy:'🟥',right:'🟩',second:'🟨',wrong:'🟥',skip:'⬜',miss:'🟥',solve:'🟩',unseen:'▫️'};
function share(a,o){o=o||{};var c=cfg(a.rules),L=[],st=a.game==='mystery'?G.mystery.strip(o.state,c):null,d=a.date.split('-'),mon=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  L.push('LIFER Challenges: '+NAMES[a.game]+(a.no?' no. '+a.no:''));
  L.push((+d[2])+' '+mon[+d[1]-1]+' '+d[0]+(o.modeName?' · '+o.modeName:'')+(a.kind==='rated'?'':' · Practice'));
  L.push(a.raw+' of '+a.max+' points');
  if(st)L.push(st.map(function(x){return MARK[x]}).join('')+' ('+st.join(', ')+')');else L.push(a.items.map(function(x){return MARK[x.out]||'⬜'}).join('')+' ('+a.items.filter(function(x){return x.right}).length+' of '+a.items.length+' right)');
  if(o.streak>1)L.push('Streak: '+o.streak+' days');if(o.link)L.push(o.link);return L.join('\n')}

return {GAMES:GAMES,NAMES:NAMES,SKILLS:SKILLS,BANDS:BANDS,EARBAND:EARBAND,RULES:RULES,CFG:CFG,cfg:cfg,G:G,Err:Err,hash:hash,roll:roll,shuffle:shuffle,uniq:uniq,sast:sast,addDays:addDays,dnum:dnum,weekStart:weekStart,periodFrom:periodFrom,
  begin:begin,act:act,replay:replay,verify:verify,merge:merge,claim:claim,pinned:pinned,eligible:eligible,voided:voided,whyNot:whyNot,sessionScore:sessionScore,
  profile:profile,gameRecord:gameRecord,overall:overall,streaks:streaks,credits:credits,mastery:mastery,skills:skills,badges:badges,reviews:reviews,board:board,share:share,
  hits:hits,toImage:toImage,fromImage:fromImage};
});
