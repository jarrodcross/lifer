#!/usr/bin/env python3
"""Builds the stand-alone hotspot pages for search engines and AI assistants.

    python3 tools/build_pages.py --places <public places.json> --out <site folder>

Reads ONLY the public places file (Published hotspots), so drafts can never reach a page.
Writes  <out>/birding-hotspots/index.html, one <out>/birding-hotspots/<slug>/index.html per hotspot,
<out>/sitemap.xml and <out>/robots.txt. Pages carry no links off the site except the photo credit,
which a Creative Commons licence requires.
"""
import argparse, datetime, html, html.parser, json, os, re, shutil, sys

SITE = 'https://lifer.africa'
PROV_ORDER = ['Western Cape', 'Eastern Cape', 'Northern Cape', 'KwaZulu-Natal', 'Free State', 'Gauteng', 'North West', 'Mpumalanga', 'Limpopo']
SA = set(PROV_ORDER)

def e(s):
    return html.escape(str(s or ''), quote=True)

def paras(s):
    return ''.join('<p>%s</p>' % e(p.strip()) for p in str(s or '').split('\n') if p.strip())

def nice_date(d):
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', str(d or ''))
    if not m:
        return ''
    return '%d %s %s' % (int(m.group(3)), ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][int(m.group(2)) - 1], m.group(1))

def clip(s, n):
    s = re.sub(r'\s+', ' ', str(s or '')).strip()
    if len(s) <= n:
        return s
    cut = s[:n - 1]
    return cut[:cut.rfind(' ')].rstrip(',;:. ') + '\u2026'

CSS = """
:root{--bg:#f3f3f0;--surface:#fff;--ink:#151614;--muted:#5d5f57;--line:#e2e3dd;--olive:#b9c28c;--olive-deep:#4f5b24;--accent:#f58220;--body:"Figtree","Segoe UI",system-ui,sans-serif;--display:"Gabarito","Trebuchet MS","Segoe UI",sans-serif}
@media (prefers-color-scheme:dark){:root{--bg:#111210;--surface:#1c1d1a;--ink:#f1f2ec;--muted:#a9ab9f;--line:#30322c;--olive:#56602f;--olive-deep:#c5cf97;--accent:#ff9238}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 var(--body)}
a{color:inherit}
html{scroll-padding-top:84px}
.skip{position:absolute;left:-999px;top:8px;z-index:30;background:var(--ink);color:var(--bg);padding:12px 16px;border-radius:10px;font-weight:700}.skip:focus{left:8px}
.top a.nav[aria-current]{text-decoration-thickness:3px;text-decoration-color:var(--accent);text-underline-offset:6px}
.top a.nav.go{background:var(--accent);color:#151614;text-decoration:none;border-radius:10px;padding:0 14px;min-height:44px;display:inline-flex;align-items:center}
.top{border-bottom:1px solid var(--line);background:color-mix(in srgb,var(--surface) 92%,transparent);position:sticky;top:0;z-index:20;backdrop-filter:saturate(1.4) blur(10px);-webkit-backdrop-filter:saturate(1.4) blur(10px)}
.top div,.wrap{max-width:820px;margin:0 auto;padding:0 18px}
.top div{display:flex;align-items:center;gap:14px;min-height:60px}
.brand{font:800 20px var(--display);text-decoration:none;letter-spacing:.2px;margin-right:auto;display:inline-flex;align-items:center;gap:9px;padding:10px 0;color:inherit}.brand img{width:36px;height:36px;display:block}.top .brand{min-height:48px}
.find{display:block;width:100%;max-width:420px;font:inherit;font-size:16px;padding:11px 14px;min-height:46px;border:1px solid var(--line);border-radius:12px;background:var(--surface);color:inherit;margin:14px 0 0}
.find:focus-visible,.back:focus-visible,button:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.more{margin-top:34px}.more h2{margin-bottom:12px}
.feat-go{display:inline-flex;align-items:center;min-height:44px;font-weight:700;color:var(--olive-deep);text-underline-offset:4px}
.top a.nav{font-weight:650;font-size:15px;padding:12px 0;display:inline-block;white-space:nowrap}
.wrap{padding-top:22px;padding-bottom:40px}
.crumb{font-size:14.5px;color:var(--muted);margin:0 0 10px}.crumb a{display:inline-block;padding:11px 0}
h1{font:800 clamp(28px,5.2vw,40px)/1.12 var(--display);margin:0 0 8px;text-wrap:balance}
h2{font:750 22px/1.25 var(--display);margin:30px 0 8px}
h3{font:700 18px/1.3 var(--display);margin:18px 0 4px}
.where{color:var(--muted);margin:0 0 16px;font-weight:600}
.lead{font-size:19px;margin:0 0 18px}
figure{margin:0 0 20px}
figure img{display:block;width:100%;height:auto;border-radius:14px;background:var(--line);aspect-ratio:3/2;object-fit:cover}
figcaption{font-size:13px;color:var(--muted);margin-top:6px;overflow-wrap:anywhere}
p{margin:0 0 12px}
ul.birds{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
ul.birds li{background:color-mix(in srgb,var(--olive) 45%,var(--surface));border-radius:999px;padding:5px 13px;font-size:15.5px;font-weight:600}
.note{border-left:4px solid var(--accent);background:var(--surface);padding:12px 16px;border-radius:0 10px 10px 0;margin:0 0 12px}
.cta{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:20px;margin:32px 0 0}
.cta h2{margin-top:0}
.btn{display:inline-block;background:var(--accent);color:#151614;font-weight:750;text-decoration:none;border-radius:12px;padding:13px 20px;min-height:48px}
.small{font-size:14px;color:var(--muted)}
.foot{border-top:1px solid var(--line);margin-top:36px;background:var(--surface)}
.foot .fgrid{max-width:820px;margin:0 auto;padding:36px 18px 10px;display:grid;grid-template-columns:minmax(0,1.5fr) repeat(3,minmax(0,1fr));gap:28px 36px;font-size:15px}
.foot h2{font:750 13.5px var(--body);margin:6px 0 10px;color:var(--muted)}
.foot ul{list-style:none;margin:0;padding:0}.foot li{margin:0}
.foot nav a{display:inline-flex;align-items:center;min-height:44px;color:inherit;text-decoration:none}.foot nav a:hover{text-decoration:underline}
.foot .fabout p{margin:6px 0 14px;color:var(--muted);max-width:30ch}.foot .fabout .brand{padding:0;min-height:44px}
.foot .fabout{max-width:none;margin:0;padding:0}
@media(max-width:640px){.top a.nav:not(.go):not([href="/birding-hotspots/"]){display:none}}@media(max-width:480px){.brand{font-size:16px;gap:7px}.top div{gap:10px}.top a.nav{font-size:14px}.top a.nav.go{padding:0 11px}}@media(max-width:380px){.top a.nav[href="/birding-hotspots/"]{display:none}}
.foot .fine{max-width:820px;margin:0 auto;padding:14px 18px 28px;font-size:13.5px;color:var(--muted)}
@media(max-width:820px){.foot .fgrid{grid-template-columns:repeat(2,minmax(0,1fr))}.foot .fabout{grid-column:1/-1}}
.intro{font-size:18.5px;max-width:62ch}
.jump{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 4px;padding:0;list-style:none}
.jump a[aria-current]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.filt .back{font:650 15px var(--body);background:none;border:1px solid var(--line);border-radius:999px;padding:9px 16px 9px 12px;min-height:44px;cursor:pointer;color:inherit;display:inline-flex;align-items:center;gap:6px}.filt .back::before{content:"";width:8px;height:8px;border-left:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(45deg);margin-left:4px}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.filt .fback{margin:14px 0 0}.filt .fnow{margin:12px 0 0;font-weight:650}
section.prov[hidden],ul.spots li[hidden]{display:none}
.jump a{display:inline-flex;align-items:center;min-height:44px;border:1px solid var(--line);background:var(--surface);border-radius:999px;padding:8px 16px;font-weight:650;font-size:15px;text-decoration:none}
ul.spots{list-style:none;margin:0;padding:0;display:grid;gap:10px}
ul.spots li{background:var(--surface);border:1px solid var(--line);border-radius:14px}
ul.spots a{display:block;padding:14px 16px;text-decoration:none}
ul.spots b{display:block;font:750 18.5px/1.25 var(--display)}
ul.spots span{display:block;color:var(--muted);font-size:14.5px;font-weight:600;margin:2px 0 4px}
ul.spots i{font-style:normal;font-size:15.5px}
.hero{padding:26px 0 10px}.hero h1{font-size:clamp(32px,6.4vw,52px);max-width:16ch}.hero .lead{font-size:20px;max-width:56ch}.hero .acts{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 8px}
.btn.ghost{background:transparent;border:2px solid var(--ink);color:var(--ink);padding:11px 18px}
.feats{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px;margin:22px 0 6px}.feat{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:18px 20px 6px;font-size:16.5px;max-width:none}.feat{overflow:hidden}.feat .cap{display:block;font-size:12.5px;color:var(--muted);margin:-8px 0 10px}.feat img{display:block;width:calc(100% + 40px);height:auto;max-width:none;margin:-18px -20px 16px;aspect-ratio:4/3;object-fit:cover;background:var(--line)}.feat.prose h2{margin:0 0 8px;font-size:20px}.feat.prose p{margin:0 0 12px;line-height:1.6}
a:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.kick{font:750 13.5px var(--body);letter-spacing:.08em;text-transform:uppercase;color:var(--olive-deep);margin:0 0 6px}
figure.pic img{aspect-ratio:auto;object-fit:contain;max-height:80vh;width:100%}
figure.hero{margin:4px 0 24px}figure.hero img{aspect-ratio:16/9;object-fit:cover}
.prose{font-size:18px;line-height:1.7;max-width:68ch}
.prose p{margin:0 0 18px}.prose h2{margin:36px 0 10px}.prose h3{margin:26px 0 8px}
.prose ul,.prose ol{margin:0 0 18px;padding-left:24px}.prose li{margin:0 0 6px}
.prose a{color:var(--olive-deep);font-weight:600;text-underline-offset:3px}
.prose blockquote{margin:0 0 18px;padding:4px 0 4px 18px;border-left:4px solid var(--accent);font:500 20px/1.5 var(--display)}.prose blockquote p{margin:0}
.prose figure.pic{margin:26px 0}
.prose.legal{font-size:17px}.prose.legal h2{font-size:20px;margin:28px 0 8px}
figure.pic.hero img{border-radius:14px;aspect-ratio:16/9}
svg.ic{width:26px;height:26px;flex:none;fill:none;stroke:var(--olive-deep);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
.prose ul.icons{list-style:none;padding:0;margin:0 0 20px;display:grid;gap:2px}.prose ul.icons li{display:flex;gap:14px;align-items:flex-start;margin:0;padding:12px 0;border-top:1px solid var(--line)}.prose ul.icons li:last-child{border-bottom:1px solid var(--line)}.prose ul.icons svg.ic{margin-top:2px}
ul.notes{list-style:none;margin:0;padding:0;display:grid;gap:14px;grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}
ul.notes li{background:var(--surface);border:1px solid var(--line);border-radius:14px;overflow:hidden}
ul.notes a{display:block;text-decoration:none;height:100%}
ul.notes img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;background:var(--line)}
ul.notes div{padding:14px 16px 16px}
ul.notes em{display:block;font:750 12.5px var(--body);letter-spacing:.08em;text-transform:uppercase;color:var(--olive-deep);margin-bottom:4px}
ul.notes b{display:block;font:750 19px/1.25 var(--display)}
ul.notes span{display:block;color:var(--muted);font-size:14px;font-weight:600;margin:3px 0 6px}
ul.notes i{font-style:normal;font-size:15.5px}
""".strip()

HAS_NOTES = False   # set once the owner has a note live; adds Field Notes to every page's menu

FOOT_PROV = []   # (province, number of hotspots) for the footer's site map

def footer():
    """The site map at the foot of every page: the same on all of them, so people and search engines can reach every part of the site."""
    anchor = lambda g: re.sub(r'[^a-z0-9]+', '-', g.lower()).strip('-')
    col = lambda head, links: '<nav aria-label="%s"><h2>%s</h2><ul>%s</ul></nav>' % (e(head), e(head), ''.join('<li><a href="%s">%s</a></li>' % (h, e(x)) for x, h in links))
    return ('<footer class="foot"><div class="fgrid"><div class="fabout"><a class="brand" href="/"><img src="@APP@bird.png" alt="" width="36" height="36">LIFER.AFRICA</a><p>A birding app and guide for southern Africa. Try it free for a year.</p><p><a class="btn" href="@APP@">Open the app</a></p></div>'
            + col('Explore', [('Home', '/'), ('Birding hotspots', '/birding-hotspots/')] + ([('Field Notes', '/field-notes/')] if HAS_NOTES else []) + [('About', '/about/')])
            + (col('Hotspots by province', [('%s (%d)' % (g, n), '/birding-hotspots/#' + anchor(g)) for g, n in FOOT_PROV]) if FOOT_PROV else '')
            + col('LIFER.AFRICA', [('Open the app', '@APP@'), ('Privacy policy', '/privacy-policy'), ('Terms and conditions', '/terms-and-conditions'), ('hello@lifer.africa', 'mailto:hello@lifer.africa')])
            + '</div><p class="fine">\u00a9 %s LIFER.AFRICA. Southern African birding.</p></footer>' % datetime.date.today().year)

APP = '/'   # where the app opens. It becomes '/app/' once the app has moved there, which is known by out/app/index.html existing.

OUT = ''          # the folder being written, so picture sizes can be read
OG_DEFAULT = ''   # the picture shown when a page with none of its own is shared
ALL_PLACES = []

def img_size(url):
    """Width and height of a picture in the site's files, read from the file itself. (0, 0) if it cannot be told."""
    try:
        f = open(os.path.join(OUT, url.lstrip('/')), 'rb'); d = f.read(200000); f.close()
        if d[:8] == b'\x89PNG\r\n\x1a\n':
            return int.from_bytes(d[16:20], 'big'), int.from_bytes(d[20:24], 'big')
        if d[:2] == b'\xff\xd8':
            i = 2
            while i + 9 < len(d):
                if d[i] != 0xff:
                    i += 1; continue
                m = d[i + 1]
                if m in (0xc0, 0xc1, 0xc2):
                    return int.from_bytes(d[i + 7:i + 9], 'big'), int.from_bytes(d[i + 5:i + 7], 'big')
                i += 2 + int.from_bytes(d[i + 2:i + 4], 'big')
    except Exception:
        pass
    return 0, 0

def dims(url):
    w, h = img_size(url)
    return ' width="%d" height="%d"' % (w, h) if w and h else ''

# ----- the owner's tags (Google, Meta, their own code), written in Manage under Tracking -----
TRACK_HEAD = ''   # site-ownership tags: they collect nothing, so they go straight into every page
TRACK_JS = ''     # everything else: a small script that asks the visitor first, and loads nothing until they agree
TRACK_IDS = {'gtm': r'GTM-[A-Z0-9]{4,12}', 'ga4': r'G-[A-Z0-9]{6,14}', 'ads': r'AW-\d{6,14}(?:/[\w-]{4,40})?', 'pixel': r'\d{10,20}'}
TRACK_OWN = {'gsc': ('google-site-verification', r'[\w-]{20,100}'), 'bing': ('msvalidate.01', r'[A-Fa-f0-9]{16,64}'), 'fbv': ('facebook-domain-verification', r'[A-Za-z0-9]{16,64}')}
NO_TRACKING = 'no visitor tracking or analytics'   # while the privacy policy says this, no tracking goes on the site

TRACK_CSS = """
.ck{position:fixed;right:20px;bottom:20px;z-index:40;width:420px;background:var(--surface);color:var(--ink);border:1px solid var(--line);border-radius:22px;box-shadow:0 10px 34px rgba(0,0,0,.2);padding:20px 22px 22px;font-size:15.5px;line-height:1.5}
.ck img{position:absolute;right:20px;top:-26px;width:72px;height:72px;pointer-events:none}
.ck h2{font:800 22px/1.2 var(--display);margin:0 0 6px;padding-right:80px}.ck p{margin:0 0 16px}.ck a{padding:6px 0;white-space:nowrap}.ck div{display:flex;gap:10px;flex-wrap:wrap}
.ck button{flex:1 1 130px;font:700 15.5px var(--body);min-height:48px;border-radius:999px;border:0;background:var(--olive);color:var(--ink);cursor:pointer}.ck button:hover{filter:brightness(.95)}
.ck.in{animation:ckin .4s cubic-bezier(.2,.8,.2,1)}@keyframes ckin{from{opacity:0;transform:translateY(24px)}}
@media(max-width:520px){.ck{left:12px;right:12px;bottom:12px;width:auto;padding:16px 18px 18px;font-size:15px}.ck h2{font-size:20px;padding-right:68px}.ck img{width:60px;height:60px;top:-22px}}
@media(prefers-reduced-motion:reduce){.ck.in{animation:none}}
.ckl{font:inherit;color:inherit;background:none;border:0;padding:0 6px;min-height:44px;text-decoration:underline;cursor:pointer}
.ck button:focus-visible,.ckl:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
"""

# The Tag Manager part follows the snippet Google gives now (gtm.js, then gtag('js', date)), not the older one with gtm.start.
# The question waits a moment on the first page so the page is seen first; on later pages it is simply there, without moving.
# Both answers must stay the same size and colour. With only Tag Manager or Analytics set (ADS false) the question asks about counting visits
# and nothing else, and Google is told that adverts are not allowed. Google Ads, a Meta Pixel or the owner's own code brings the fuller question,
# and a yes to counting does not cover it: those visitors are asked again. Tags added inside Tag Manager cannot be seen from here. T holds the owner's settings. Nothing here contacts anyone before go(), and go() runs only on a stored or fresh yes.
TRACK_SCRIPT = r"""(function(){var T=@T@,K='lifer.consent',d=document,w=window,box=null,on=false,ADS=!!(T.ads||T.pixel||T.head||T.body||T.foot);
function said(){try{var v=(localStorage.getItem(K)||'').split(':');return Date.now()-Number(v[1])<31536e6&&!(ADS&&v[0]==='yes'&&v[2]!=='ads')?v[0]:''}catch(e){return ''}}
function keep(v){try{localStorage.setItem(K,v+':'+Date.now()+(ADS&&v==='yes'?':ads':''))}catch(e){}}
function add(src,done){var s=d.createElement('script');s.async=true;s.src=src;if(done)s.onload=s.onerror=done;d.head.appendChild(s)}
function safe(f){try{f()}catch(e){if(w.console)console.error(e)}}
function gtag(){w.dataLayer.push(arguments)}
function cookie(n){var m=d.cookie.match(new RegExp('(?:^|; )'+n+'=([^;]*)'));return m?m[1]:''}
function id(){return Date.now().toString(36)+'.'+Math.random().toString(36).slice(2,12)}
function server(name,eid){if(!T.capi)return;safe(function(){fetch(T.api,{method:'POST',keepalive:true,credentials:'omit',body:JSON.stringify({name:name,id:eid,path:location.pathname,fbp:cookie('_fbp'),fbc:cookie('_fbc')})}).catch(function(){})})}
function paste(code,where){var r=d.createRange();r.selectNode(d.body);var L=[].slice.call(r.createContextualFragment(code).childNodes),mark=where==='body'?d.body.firstChild:null,home=where==='head'?d.head:d.body;
(function next(){var n=L.shift();if(!n)return;var wait=n.nodeName==='SCRIPT'&&n.src&&!n.hasAttribute('async')&&!n.hasAttribute('defer');if(wait)n.onload=n.onerror=next;safe(function(){home.insertBefore(n,mark)});if(!wait)next()})()}
function go(){if(on)return;on=true;
if(T.gtm||T.ga4||T.ads){w.dataLayer=w.dataLayer||[];w.gtag=w.gtag||gtag;var A=ADS?'granted':'denied';gtag('consent','default',{ad_storage:A,ad_user_data:A,ad_personalization:A,analytics_storage:'granted'});gtag('js',new Date())}
if(T.gtm)safe(function(){add('https://www.googletagmanager.com/gtm.js?id='+T.gtm)});
if(T.ga4||T.ads)safe(function(){var a=(T.ads||'').split('/')[0];add('https://www.googletagmanager.com/gtag/js?id='+(T.ga4||a));if(T.ga4)gtag('config',T.ga4);if(a)gtag('config',a)});
if(T.pixel)safe(function(){var e=id(),sent=false,f=w.fbq;function tell(){if(!sent){sent=true;server('PageView',e)}}
if(!f){f=w.fbq=function(){f.callMethod?f.callMethod.apply(f,arguments):f.queue.push(arguments)};w._fbq=w._fbq||f;f.push=f;f.loaded=true;f.version='2.0';f.queue=[];add('https://connect.facebook.net/en_US/fbevents.js',function(){setTimeout(tell,300)})}
f('init',T.pixel);f('track','PageView',{},{eventID:e});setTimeout(tell,3000)});
if(T.head)safe(function(){paste(T.head,'head')});if(T.body)safe(function(){paste(T.body,'body')});if(T.foot)safe(function(){paste(T.foot,'foot')});
d.addEventListener('click',function(ev){var a=ev.target.closest&&ev.target.closest('a[href]');if(!a||a.origin!==location.origin||a.pathname.indexOf(T.app)!==0)return;var e=id();
if(T.gtm)safe(function(){w.dataLayer.push({event:'open_app'})});if(T.ga4)safe(function(){gtag('event','open_app',{send_to:T.ga4})});if((T.ads||'').indexOf('/')>0)safe(function(){gtag('event','conversion',{send_to:T.ads})});
if(T.pixel){safe(function(){w.fbq('trackCustom','OpenApp',{},{eventID:e})});server('OpenApp',e)}},true)}
function close(){if(box){box.remove();box=null}}
function forget(){d.cookie.split('; ').forEach(function(c){var n=c.split('=')[0];if(/^(_ga|_gid|_gcl|_gat|_fb)/.test(n))['','; domain='+location.hostname,'; domain=.'+location.hostname].forEach(function(x){d.cookie=n+'=; max-age=0; path=/'+x})})}
function ask(focus,calm){if(box)return;box=d.createElement('section');box.className=calm?'ck':'ck in';box.setAttribute('aria-label','Cookie choices');
box.innerHTML='<img src="'+T.app+'bird.png" alt="" width="72" height="72"><h2>May we count you too?</h2><p>'+(ADS?'You keep a list of birds. We\'d like to keep a count of visitors, and see which adverts bring them. Google, Meta or similar services would set cookies and receive details of your visit.':'You keep a list of birds. We\'d like to keep a count of visitors, using Google Analytics cookies. No names, no emails.')+' <a href="/privacy-policy">Privacy policy</a></p><div><button type="button">No thanks</button><button type="button">Yes, count me in</button></div>';
var b=box.querySelectorAll('button');b[0].onclick=function(){keep('no');close();if(on){forget();location.reload()}};b[1].onclick=function(){keep('yes');close();go()};d.body.appendChild(box);if(focus)b[0].focus()}
var f=d.querySelector('.foot .fine');if(f){var l=d.createElement('button');l.type='button';l.className='ckl';l.textContent='Cookie choices';l.onclick=function(){ask(true)};f.appendChild(l)}
var s=said();if(s==='yes')go();else if(s!=='no'){var again=false;try{again=sessionStorage.getItem('lifer.asked')==='1'}catch(e){}
setTimeout(function(){if(said())return;try{sessionStorage.setItem('lifer.asked','1')}catch(e){}ask(false,again)},again?0:1500)}})();"""

def split_metas(code):
    """Plain <meta name content> tags in the header code say who owns the site and collect nothing, so they need no consent. Returns (those tags, the rest)."""
    tags = []
    def take(m):
        got = []
        class P(html.parser.HTMLParser):
            def handle_starttag(s, t, a):
                got.append(dict(a))
        P().feed(m.group(0))
        a = got[0] if got else {}
        k = 'name' if a.get('name') else 'property'
        if set(a) - {'name', 'property', 'content'} or not a.get(k) or not a.get('content'):
            return ''   # anything cleverer, such as http-equiv, could redirect the page: left out
        tags.append('<meta %s="%s" content="%s">' % (k, e(a[k]), e(a['content'])))
        return ''
    parts = re.split(r'(<script\b.*?</script\s*>)', code, flags=re.S | re.I)   # never look inside a script
    rest = ''.join(x if i % 2 else re.sub(r'<meta\b(?:"[^"]*"|\'[^\']*\'|[^>"\'])*>', take, x, flags=re.I) for i, x in enumerate(parts))
    return tags, re.sub(r'<!--.*?-->', '', rest, flags=re.S).strip() and rest.strip()

def set_tracking(t, policy):
    """Works out what the owner's tags add to each page. t is cms.json's tracking part; policy is the privacy policy's text."""
    global TRACK_HEAD, TRACK_JS
    TRACK_HEAD = TRACK_JS = ''
    if not isinstance(t, dict):
        return
    own = ['<meta name="%s" content="%s">' % (n, e(t[k])) for k, (n, rx) in TRACK_OWN.items() if re.fullmatch(rx, str(t.get(k) or ''))]
    c = {k: t[k] for k, rx in TRACK_IDS.items() if re.fullmatch(rx, str(t.get(k) or ''))}
    for k in ('head', 'body', 'foot'):
        code = str(t.get(k) or '')[:8000].strip()
        if k == 'head':
            more, code = split_metas(code)
            own += more
        if code:
            c[k] = code
    TRACK_HEAD = ''.join('\n' + x for x in own)
    if not c:
        return
    if not policy or NO_TRACKING in policy:
        print('tracking is held back: the privacy policy still says the site has none')
        return
    if c.get('pixel') and t.get('capi') is True:
        c['capi'] = True
        c['api'] = 'https://liferapi.jarrod-cross.workers.dev/event'
    c['app'] = '/app/'
    TRACK_JS = '<script>' + TRACK_SCRIPT.replace('@T@', json.dumps(c).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')) + '</script>\n'

def shell(title, desc, path, body, ld, image=None):
    image = image or OG_DEFAULT or None
    url = SITE + path
    og = ('<meta property="og:image" content="%s">' % e(image)) if image else ''
    if APP != '/':
        body = body.replace('class="btn" href="/">', 'class="btn" href="%s">' % APP).replace('href="/?hotspot=', 'href="%s?hotspot=' % APP)
    page = ("""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
<link rel="canonical" href="%s">
<meta property="og:type" content="article"><meta property="og:site_name" content="LIFER.AFRICA"><meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:url" content="%s">%s
<meta name="twitter:card" content="%s">
<link rel="icon" href="/icon-192.png">
<meta name="theme-color" content="#b9c28c">
<style>%s</style>
<script type="application/ld+json">%s</script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div><a class="brand" href="/"><img src="@APP@bird.png" alt="" width="36" height="36">LIFER.AFRICA</a><a class="nav" href="/birding-hotspots/">Hotspots</a>%s<a class="nav" href="/about/">About</a><a class="nav go" href="@APP@">Open the app</a></div></header>
<main class="wrap" id="main">
%s
</main>
@FOOT@
</body>
</html>
""" % (e(title), e(desc), e(url), e(title), e(desc), e(url), og, 'summary_large_image' if image else 'summary', CSS,
       json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026'),
       ('<a class="nav opt" href="/field-notes/">Field Notes</a>' if HAS_NOTES else ''), body)).replace('@FOOT@', footer()).replace('@APP@', APP)
    if TRACK_HEAD:
        page = page.replace('<link rel="icon"', TRACK_HEAD.strip() + '\n<link rel="icon"', 1)
    if TRACK_JS:
        page = page.replace('</style>', TRACK_CSS.strip() + '</style>', 1).replace('</body>\n</html>', TRACK_JS + '</body>\n</html>')
    sect = '/birding-hotspots/' if path.startswith('/birding-hotspots') else '/field-notes/' if path.startswith('/field-notes') else '/about/' if path.startswith('/about') else ''
    if sect:   # show which section this page belongs to
        page = page.replace('<a class="nav" href="%s">' % sect, '<a class="nav" href="%s" aria-current="page">' % sect, 1).replace('<a class="nav opt" href="%s">' % sect, '<a class="nav opt" href="%s" aria-current="page">' % sect, 1)
    return page

def credit(p):
    h = p.get('ph')
    if p.get('credit') == 'LIFER' or not h:
        return 'Photo: LIFER.AFRICA'
    def link(u, t):
        return '<a href="%s" rel="noopener nofollow">%s</a>' % (e(u), e(t)) if str(u or '').startswith('https://') else e(t)
    bits = ['Photo: ' + ('\u201c%s\u201d ' % e(h['title']) if h.get('title') else '') + 'by ' + e(h.get('creator')), link(h.get('source'), h.get('provider') or 'Source'), link(h.get('licence_url'), h.get('licence'))]
    note = h.get('change_note')
    if note:
        bits.append('Not edited' if re.search(r'no edits by lifer', note, re.I) else e(note))
    return ' \u00b7 '.join(b for b in bits if b)

def hotspot(p, out, seo=None):
    seo = seo or {}
    slug, name, prov = p['slug'], p['n'], p.get('prov') or ''
    path = '/birding-hotspots/%s/' % slug
    country = 'South Africa' if prov in SA else prov
    where = ' \u00b7 '.join(x for x in [p.get('town'), prov if prov in SA else '', country] if x)
    birds = [b for b in (p.get('key') or []) if b]
    title = next((t for t in ['%s birding guide: birds, costs and safety | LIFER.AFRICA' % name, '%s birding guide | LIFER.AFRICA' % name, '%s | LIFER.AFRICA' % name] if len(t) <= 68), clip(name, 68))
    desc = clip('%s %s' % (p.get('sum') or '', ('Key birds: ' + ', '.join(birds[:4]) + '.') if birds else ''), 158)
    # what the owner wrote in the content editor wins over the automatic wording
    if str(seo.get('title') or '').strip():
        title = clip(seo['title'], 70)
    if str(seo.get('desc') or '').strip():
        desc = clip(seo['desc'], 170)
    faq = [(str(f.get('q') or '').strip(), str(f.get('a') or '').strip()) for f in (seo.get('faq') or []) if isinstance(f, dict)]
    faq = [f for f in faq if f[0] and f[1]][:8]
    pre = APP   # hotspot photographs live with the app's files
    image = SITE + pre + p['cover'] if p.get('cover') else None
    b = ['<p class="crumb"><a href="/birding-hotspots/">Birding hotspots</a> \u203a %s</p>' % e(prov or country), '<h1>%s</h1>' % e(name), '<p class="where">%s</p>' % e(where)]
    if p.get('cover'):
        b.append('<figure><img src="%s%s" alt="%s" width="1200" height="800" fetchpriority="high"><figcaption>%s</figcaption></figure>' % (pre, e(p['cover']), e((p.get('ph') or {}).get('caption') or name), credit(p)))
    b.append('<p class="lead">%s</p>' % e(p.get('sum')))
    if p.get('aka'):
        b.append('<p class="small">Also known as: %s.</p>' % e('; '.join(x.strip() for x in p['aka'].split(';') if x.strip())))
    if birds:
        b.append('<h2>Key birds at %s</h2><ul class="birds">%s</ul>' % (e(name), ''.join('<li>%s</li>' % e(x) for x in birds)))
    if p.get('best'):
        b.append('<h2>Best time to visit</h2>' + paras(p['best']))
    if p.get('hab'):
        b.append('<h2>Habitat</h2><p>%s%s</p>' % (e(p['hab']), e(' in the %s birding area.' % p['reg']) if p.get('reg') else '.'))
    if p.get('fac'):
        b.append('<h2>What is there</h2>' + paras(p['fac']))
    if p.get('acc'):
        b.append('<h2>Getting there and where to look</h2>' + paras(p['acc']))
    if p.get('res'):
        b.append('<h2>Restrictions</h2>' + ''.join('<div class="note">%s</div>' % paras(x) for x in p['res']))
    vr = p.get('vr') or {}
    cost = '\n'.join(x for x in [vr.get('text'), vr.get('retained')] if x) or p.get('cost')
    if cost:
        chk = nice_date(vr.get('reviewed'))
        b.append('<h2>Costs and opening hours</h2>' + paras(cost) + ('<p class="small">Checked %s. Fees and hours change, so confirm before you travel.</p>' % e(chk) if chk else '<p class="small">Fees and hours change, so confirm before you travel.</p>'))
    if p.get('safe'):
        b.append('<h2>Safety</h2><div class="note">%s</div><p class="small">Safety notes are general guidance, not a guarantee. Conditions change.</p>' % paras(p['safe']))
    if faq:
        b.append('<h2>Questions about %s</h2>' % e(name) + ''.join('<h3>%s</h3>%s' % (e(q), paras(a)) for q, a in faq))
    near = [x for x in ALL_PLACES if x['slug'] != slug and x.get('reg') and x.get('reg') == p.get('reg')]
    where_more = p.get('reg') if len(near) >= 2 else prov
    if len(near) < 2:
        near = [x for x in ALL_PLACES if x['slug'] != slug and x.get('prov') == prov]
    if near:
        pa = re.sub(r'[^a-z0-9]+', '-', prov.lower()).strip('-')
        b.append('<section class="more"><h2>More hotspots in %s</h2><ul class="spots">%s</ul><p class="upd"><a href="/birding-hotspots/#%s">All hotspots in %s</a></p></section>' % (e(where_more), ''.join('<li><a href="/birding-hotspots/%s/"><b>%s</b><span>%s</span></a></li>' % (e(x['slug']), e(x['n']), e(' \u00b7 '.join(y for y in [x.get('town'), x.get('hab')] if y))) for x in sorted(near, key=lambda x: x['n'])[:6]), pa, e(prov)))
    upd = nice_date(p.get('upd'))
    b.append('<section class="cta"><h2>Keep your list for %s</h2><p>LIFER.AFRICA is a birding app for southern Africa. Log what you see here, keep your life list, and see which of these birds you still need. Try it free for a year.</p><p><a class="btn" href="/?hotspot=%s">Open %s in LIFER.AFRICA</a></p></section>' % (e(name), e(slug), e(name)))
    if upd:
        b.append('<p class="small" style="margin-top:18px">This guide was last updated on %s.</p>' % e(upd))
    ld = [{'@context': 'https://schema.org', '@type': 'TouristAttraction', 'name': name, 'description': p.get('sum') or '', 'url': SITE + path, 'touristType': 'Birdwatchers',
           'address': {'@type': 'PostalAddress', **({'addressLocality': p['town']} if p.get('town') else {}), **({'addressRegion': prov} if prov in SA else {}), 'addressCountry': 'ZA' if prov in SA else country}},
          {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Birding hotspots', 'item': SITE + '/birding-hotspots/'}, {'@type': 'ListItem', 'position': 2, 'name': name, 'item': SITE + path}]}]
    if faq:
        ld.append({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]})
    if image:
        ld[0]['image'] = image
    if isinstance(p.get('lat'), (int, float)) and isinstance(p.get('lng'), (int, float)):
        ld[0]['geo'] = {'@type': 'GeoCoordinates', 'latitude': p['lat'], 'longitude': p['lng']}
    if upd:
        ld[0]['dateModified'] = p['upd']
    d = os.path.join(out, 'birding-hotspots', slug)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(shell(title, desc, path, '\n'.join(b), ld, image))
    return path


PIC = r'/media/notes/[a-z0-9-]{1,60}\.(?:jpg|png|webp)'   # the only pictures a note may show: ones uploaded through Manage

def inline(t):
    """Bold, italic and links inside a line. The text is escaped first, so nothing typed can become markup."""
    t = e(t)
    t = re.sub(r'\[([^\[\]]{1,200})\]\((https?://[^\s()]{1,500}|/[^\s()]{0,300})\)',
               lambda m: '<a href="%s"%s>%s</a>' % (m.group(2), '' if m.group(2).startswith('/') or m.group(2).startswith(SITE + '/') else ' rel="nofollow noopener"', m.group(1)), t)
    t = re.sub(r'\*\*(?!\s)([^*\n]{1,400}?)(?<!\s)\*\*', r'<strong>\1</strong>', t)
    return re.sub(r'(?<![*\w])\*(?!\s)([^*\n]{1,400}?)(?<!\s)\*(?![*\w])', r'<em>\1</em>', t)

def rich(s):
    """The owner's writing as page markup. An empty line parts paragraphs. A line starting '## ' is a heading, '### ' a smaller one,
    '- ' a list item, '1. ' a numbered item, '> ' a quotation. A line holding only ![description](picture "caption") is a picture.
    Everything is escaped; only these marks become markup, and only pictures uploaded through Manage are shown."""
    out, buf, kind = [], [], [None]
    def flush():
        if buf:
            k = kind[0]
            if k == 'p':
                out.append('<p>%s</p>' % '<br>'.join(buf))
            elif k == 'q':
                out.append('<blockquote><p>%s</p></blockquote>' % '<br>'.join(buf))
            else:
                out.append('<%s>%s</%s>' % (k, ''.join('<li>%s</li>' % x for x in buf), k))
        buf[:] = []; kind[0] = None
    def add(k, x):
        if kind[0] != k:
            flush(); kind[0] = k
        buf.append(inline(x))
    for line in str(s or '').replace('\r', '').split('\n'):
        t = line.strip()
        pic = re.fullmatch(r'!\[([^\[\]]{0,200})\]\((%s)(?:\s+"([^"]{0,300})")?\)' % PIC, t)
        num = re.match(r'\d{1,3}[.)]\s+(\S.*)', t)
        if not t:
            flush()
        elif pic:
            flush(); out.append('<figure class="pic"><img src="%s" alt="%s"%s loading="lazy">%s</figure>' % (pic.group(2), e(pic.group(1)), dims(pic.group(2)), '<figcaption>%s</figcaption>' % inline(pic.group(3)) if pic.group(3) else ''))
        elif t.startswith('### ') and t[4:].strip():
            flush(); out.append('<h3>%s</h3>' % inline(t[4:].strip()))
        elif t.startswith('## ') and t[3:].strip():
            flush(); out.append('<h2>%s</h2>' % inline(t[3:].strip()))
        elif t.startswith('- ') and t[2:].strip():
            add('ul', t[2:].strip())
        elif num:
            add('ol', num.group(1))
        elif t.startswith('> ') and t[2:].strip():
            add('q', t[2:].strip())
        else:
            add('p', t)
    flush()
    return ''.join(out)

def small(url):
    """The small copy of an uploaded picture, when Manage saved one beside it; otherwise the picture itself."""
    s = re.sub(r'\.(jpg|png|webp)$', r'-s.jpg', url)
    return s if s != url and os.path.isfile(os.path.join(OUT, s.lstrip('/'))) else url

def note_card(n):
    return '<li><a href="/field-notes/%s/">%s<div>%s<b>%s</b><span>%s</span><i>%s</i></div></a></li>' % (
        e(n['slug']), '<img src="%s" alt=""%s loading="lazy">' % (small(n['cover']), dims(small(n['cover']))) if n['cover'] else '', '<em>%s</em>' % e(n['cat']) if n['cat'] else '', e(n['title']), e(nice_date(n['day'])), e(clip(n['summary'], 170)))

def field_notes(notes, out, cms=None):
    """Writes /field-notes/ and one article page per note. Returns their sitemap entries."""
    root = os.path.join(out, 'field-notes')
    if os.path.isdir(root):
        shutil.rmtree(root)   # so a note the owner removes loses its page
    if not notes:
        return []
    os.makedirs(root)
    urls = [('/field-notes/', max(n['upd'] or n['day'] for n in notes))]
    for n in notes:
        path = '/field-notes/%s/' % n['slug']
        mins = max(1, round(len(re.findall(r'\w+', n['body'])) / 220))
        meta = ' \u00b7 '.join(x for x in [nice_date(n['day']), 'By ' + n['author'] if n['author'] else '', '%d min read' % mins] if x)
        more = [x for x in notes if x['slug'] != n['slug']]
        more = ([x for x in more if n['cat'] and x['cat'] == n['cat']] + [x for x in more if not (n['cat'] and x['cat'] == n['cat'])])[:3]
        b = ['<article>', '<nav class="crumb"><a href="/">LIFER.AFRICA</a> \u203a <a href="/field-notes/">Field Notes</a></nav>',
             '<p class="kick">%s</p>' % e(n['cat']) if n['cat'] else '', '<h1>%s</h1>' % e(n['title']), '<p class="where">%s</p>' % e(meta), '<p class="lead">%s</p>' % e(n['summary']),
             '<figure class="pic hero"><img src="%s" alt="%s"%s></figure>' % (n['cover'], e(n['alt']), dims(n['cover'])) if n['cover'] else '',
             '<div class="prose">%s</div>' % rich(n['body']),
             '<h2>Questions</h2>' + ''.join('<h3>%s</h3>%s' % (e(q), paras(a2)) for q, a2 in n['faq']) if n['faq'] else '', '</article>',
             '<section class="cta"><h2>Keep your own list</h2><p>LIFER.AFRICA lists the birds of southern Africa and keeps your sightings, photos and life list. Try it free for a year.</p><p><a class="btn" href="/">Open the app</a></p></section>',
             '<section><h2>More Field Notes</h2><ul class="notes">%s</ul></section>' % ''.join(note_card(x) for x in more) if more else '']
        who = {'@type': 'Person', 'name': n['author']} if n['author'] else {'@type': 'Organization', 'name': 'LIFER.AFRICA', 'url': SITE + '/'}
        ld = {'@context': 'https://schema.org', '@type': 'BlogPosting', 'headline': n['title'], 'description': n['summary'], 'datePublished': n['day'], 'dateModified': n['upd'] or n['day'],
              'mainEntityOfPage': SITE + path, 'author': who, 'publisher': {'@type': 'Organization', 'name': 'LIFER.AFRICA', 'url': SITE + '/'}}
        if n['cover']:
            ld['image'] = SITE + n['cover']
        if n['cat']:
            ld['articleSection'] = n['cat']
        if n['faq']:
            ld = [ld, {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a2}} for q, a2 in n['faq']]}]
        os.makedirs(os.path.join(root, n['slug']))
        open(os.path.join(root, n['slug'], 'index.html'), 'w', encoding='utf-8').write(shell(n['seot'] or clip(n['title'], 48) + ' | LIFER.AFRICA', n['seod'] or clip(n['summary'], 155), path, '\n'.join(x for x in b if x), ld, SITE + n['cover'] if n['cover'] else None))
        urls.append((path, n['upd'] or n['day']))
    cats = []
    for n in notes:
        if n['cat'] and n['cat'] not in cats:
            cats.append(n['cat'])
    anchor = lambda g: re.sub(r'[^a-z0-9]+', '-', g.lower()).strip('-') or 'topic'
    d = site_page('_notes', cms or {})
    b = ['<h1>%s</h1>' % e(d.get('h1') or 'Field Notes'), '<p class="intro">%s</p>' % e(d.get('intro') or ''),
         '<ul class="jump">%s</ul>' % ''.join('<li><a href="#%s">%s</a></li>' % (anchor(c), e(c)) for c in cats) if len(cats) > 1 else '',
         '<ul class="notes">%s</ul>' % ''.join(note_card(n) for n in notes)]
    if len(cats) > 1:
        for c in cats:
            b.append('<h2 id="%s">%s</h2><ul class="notes">%s</ul>' % (anchor(c), e(c), ''.join(note_card(n) for n in notes if n['cat'] == c)))
    ld = {'@context': 'https://schema.org', '@type': 'Blog', 'name': 'LIFER.AFRICA Field Notes', 'url': SITE + '/field-notes/',
          'blogPost': [{'@type': 'BlogPosting', 'headline': n['title'], 'url': SITE + '/field-notes/%s/' % n['slug'], 'datePublished': n['day']} for n in notes]}
    open(os.path.join(root, 'index.html'), 'w', encoding='utf-8').write(shell(d.get('title') or 'Field Notes: birding stories from southern Africa | LIFER.AFRICA', d.get('desc') or 'Stories, trip reports and birding advice from southern Africa, written by LIFER.AFRICA.', '/field-notes/', '\n'.join(x for x in b if x), ld))
    return urls

SITE_PAGES = {}   # the site's own pages: the wording LIFER.AFRICA wrote, with the owner's edits from Manage laid over it

def cap(f):
    """What a site photograph shows, then who took it: ('Crested Barbet', 'Crested Barbet. Photo: Jarrod Cross')."""
    ph = SITE_PAGES.get('_photos') or {}
    what = str((ph.get('captions') or {}).get(f) or '').strip()
    who = str(ph.get('credit') or '').strip()
    return what, '. '.join(x for x in [what.rstrip('.'), 'Photo: ' + who if who else ''] if x)

# Line icons drawn for this site: one weight, round ends, 24 by 24. Chosen by a word in the heading they sit beside.
ICONS = [
    (r'know|identif|bird', '<circle cx="7" cy="15" r="4"/><circle cx="17" cy="15" r="4"/><path d="M4.6 11.8 6.6 5h3l1 4.2M19.4 11.8 17.4 5h-3l-1 4.2M11 14.5h2"/>'),
    (r'rarit|alert|hear', '<path d="M6 16v-5a6 6 0 0 1 12 0v5l1.5 2.2h-15z"/><path d="M10 20.5a2.1 2.1 0 0 0 4 0"/>'),
    (r'photo|picture', '<path d="M4 8h3.2l1.9-2.5h5.8L16.8 8H20v11H4z"/><circle cx="12" cy="13.2" r="3.4"/>'),
    (r'log|sighting|record', '<path d="M4 20l1-4.2L16.2 4.6l3.2 3.2L8.2 19z"/><path d="M13.8 7l3.2 3.2"/>'),
    (r'guide', '<circle cx="12" cy="8" r="3.4"/><path d="M5 20c.9-3.9 3.7-6 7-6s6.1 2.1 7 6"/>'),
    (r'plan|trip|where|hotspot|go\b', '<path d="M12 21s-6.5-5.7-6.5-10.6a6.5 6.5 0 0 1 13 0C18.5 15.3 12 21 12 21z"/><circle cx="12" cy="10.4" r="2.3"/>'),
    (r'find|next|lifer|grow', '<circle cx="12" cy="12" r="9"/><path d="M15.6 8.4l-2.1 5.1-5.1 2.1 2.1-5.1z"/>'),
    (r'list|keep', '<path d="M9.5 6H20M9.5 12H20M9.5 18H20"/><path d="M3.6 6l1.3 1.3L7.2 5M3.6 12l1.3 1.3L7.2 11M3.6 18l1.3 1.3L7.2 17"/>'),
]
def icon(words):
    w = re.sub(r'<[^>]+>', ' ', str(words or '')).lower()
    for pat, d in ICONS:
        if re.search(pat, w):
            return '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">%s</svg>' % d
    return '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M8.5 12.3l2.4 2.4 4.8-5"/></svg>'

# A drawn landscape for the hotspots section: koppies, thorn trees and a low sun, in the site's own colours. Not a picture of any real place.
def feat_link(words):
    """Where a feature on the home page leads, chosen from its heading."""
    w = re.sub(r'<[^>]+>', ' ', str(words or '')).lower()
    for pat, label, href in ((r'plan|trip|hotspot|where', 'Browse the hotspots', '/birding-hotspots/'), (r'know|identif|bird', 'Open the checklist', '@APP@#birds'), (r'list|keep|log', 'Open your logbook', '@APP@#logbook'), (r'find|next|lifer|rarit', 'See what is near you', '@APP@')):
        if re.search(pat, w):
            return '<p><a class="feat-go" href="%s">%s</a></p>' % (href, label)
    return ''

def veld():
    tree = lambda x, y, s: '<g transform="translate(%d %d) scale(%s)"><path d="M0 0v-26M0-14l-9-9M0-18l8-8" stroke="#3d4720" stroke-width="2.2" fill="none" stroke-linecap="round"/><path d="M-24-27q24-15 48 0q-24 5-48 0z" fill="#3d4720"/></g>' % (x, y, s)
    return ('<svg class="veld" viewBox="0 0 1440 360" preserveAspectRatio="xMidYMax slice" aria-hidden="true">'
            '<circle cx="1090" cy="150" r="46" fill="#f58220" opacity=".85"/>'
            '<path d="M0 214l120-40 90 26 130-62 110 50 140-34 120 44 150-70 130 58 160-42 150 50 140-30v236H0z" fill="#d5dab2"/>'
            '<path d="M0 262l150-52 130 36 170-58 150 48 190-44 170 54 200-62 280 70v146H0z" fill="#b3bd82"/>'
            '<path d="M0 300l210-40 190 30 240-46 220 44 260-38 320 52v98H0z" fill="#8a9755"/>'
            '<path d="M0 334l300-26 300 20 340-28 500 30v70H0z" fill="#5f6c33"/>'
            + tree(250, 306, '1') + tree(1010, 300, '1.25') + tree(1300, 318, '.8') + tree(640, 322, '.7') +
            '<path d="M820 84q9-9 18 0q9-9 18 0M880 112q7-7 14 0q7-7 14 0M770 124q6-6 12 0q6-6 12 0" stroke="#3d4720" stroke-width="2" fill="none" stroke-linecap="round"/></svg>')

def site_page(key, cms):
    d = dict(SITE_PAGES.get(key) or {})
    it = cms.get(key) if isinstance(cms.get(key), dict) else {}
    c = it.get('content') if isinstance(it.get('content'), dict) else {}
    for k, n in (('h1', 110), ('intro', 400), ('body', 12000)):
        if isinstance(c.get(k), str):
            d[k] = c[k].strip()[:n]
    d['title'] = clip(it.get('title'), 70) if str(it.get('title') or '').strip() else ''
    d['desc'] = clip(it.get('desc'), 170) if str(it.get('desc') or '').strip() else ''
    faq = [(str(f.get('q') or '').strip()[:140], str(f.get('a') or '').strip()[:600]) for f in (it.get('faq') if isinstance(it.get('faq'), list) else []) if isinstance(f, dict)]
    d['faq'] = [f for f in faq if f[0] and f[1]][:8]
    return d

def faq_block(d, ld):
    if not d['faq']:
        return '', ld
    return ('<h2>Questions</h2>' + ''.join('<h3>%s</h3>%s' % (e(q), paras(a)) for q, a in d['faq']),
            [ld, {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in d['faq']]}])

def legal(out):
    """The two legal pages in the site's own layout. Their wording comes, unchanged, from data/legal/, which tools/legal_pages.py writes from the app's own text."""
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'legal')
    for name, title, desc in (('privacy-policy', 'Privacy policy', 'What LIFER.AFRICA collects when you sign in, why, who can see it, and how to have it removed.'),
                              ('terms-and-conditions', 'Terms and conditions', 'The terms for using LIFER.AFRICA: your account, the free first year, what you may and may not do, and who owns what.')):
        f = os.path.join(src, name + '.html')
        if not os.path.isfile(f):
            continue
        raw = open(f, encoding='utf-8').read()
        m = re.search(r'<h1>.*?</h1>(.*?)<footer>', raw, re.S)
        if not m:
            sys.exit('refusing: %s is not in the expected shape' % f)
        inner = re.sub(r'<p><b>(.*?)</b></p>', r'<h2>\1</h2>', m.group(1))   # the section names become real headings
        body = '<h1>%s</h1><div class="prose legal">%s</div>' % (title, inner)
        open(os.path.join(out, name + '.html'), 'w', encoding='utf-8').write(shell('%s | LIFER.AFRICA' % title, desc, '/' + name, body, {'@context': 'https://schema.org', '@type': 'WebPage', 'name': title, 'url': SITE + '/' + name}))

def notfound(out):
    """The page for an address that does not exist, in birders' terms: you came for it and it was not there."""
    # the nought in 404 is a binocular lens, looking at an empty perch with a feather drifting down
    art = ('<svg class="nf-art" viewBox="0 0 560 220" role="img" aria-label="404: an empty perch seen through binoculars">'
           '<text x="96" y="168" text-anchor="middle" class="nf-n">4</text><text x="464" y="168" text-anchor="middle" class="nf-n">4</text>'
           '<circle cx="280" cy="110" r="92" fill="#dfe9ee"/><clipPath id="nf-lens"><circle cx="280" cy="110" r="92"/></clipPath>'
           '<g clip-path="url(#nf-lens)"><path d="M150 150c60-14 110-6 150 6s70 10 120-4" fill="none" stroke="#6b5a45" stroke-width="9" stroke-linecap="round"/><path d="M318 158l34-30M352 128l22-4M352 128l6-20" fill="none" stroke="#6b5a45" stroke-width="5" stroke-linecap="round"/>'
           '<path d="M262 146c-16-30 2-62 30-60 14 1 22 12 21 24l13 5-14 4c-3 18-20 30-50 27z" fill="none" stroke="#4f5b24" stroke-width="3" stroke-dasharray="5 7" stroke-linecap="round"/>'
           '<g transform="translate(214 58) rotate(28)"><path d="M0 0c10 6 15 18 13 34-11-5-16-17-13-34z" fill="#f58220"/><path d="M1 2l11 31" stroke="#fff" stroke-width="1.4"/></g></g>'
           '<circle cx="280" cy="110" r="92" fill="none" stroke="currentColor" stroke-width="12"/></svg>')
    body = ('<section class="nf">' + art + '<h1>Dipped.</h1><p class="lead">You came for this page and it was not here. Every birder knows the feeling.</p>'
            '<p>It may have flown, it may have been a vagrant that has moved on, or the address may be a misidentification. Check the spelling, or try one of these more reliable spots.</p></section>'
            '<ul class="spots"><li><a href="/"><b>Home</b><span>Start again from the hide</span></a></li><li><a href="/birding-hotspots/"><b>Birding hotspots</b><span>%d places where the birds do turn up</span></a></li><li><a href="/about/"><b>About</b><span>What LIFER.AFRICA is</span></a></li></ul>'
            '<section class="cta"><h2>Your list is safe</h2><p>Nothing has happened to your sightings. They are in the app, where you left them.</p><p><a class="btn" href="/">Open the app</a></p></section>') % len(ALL_PLACES)
    page = shell('Dipped: page not found | LIFER.AFRICA', 'That page could not be found on LIFER.AFRICA.', '/404', body, {'@context': 'https://schema.org', '@type': 'WebPage', 'name': 'Page not found'})
    page = page.replace('</style>', '.nf{text-align:center;padding:10px 0 8px}.nf-art{display:block;width:min(100%,460px);height:auto;margin:0 auto 6px;color:var(--ink)}.nf-n{font:800 190px var(--display);fill:currentColor;letter-spacing:-.04em}.nf h1{font-size:clamp(40px,8vw,64px);letter-spacing:-.02em;margin:0 0 8px}.nf p{max-width:46ch;margin-left:auto;margin-right:auto}.nf+.spots{margin-top:22px}</style>', 1)
    open(os.path.join(out, '404.html'), 'w', encoding='utf-8').write(page.replace('<link rel="canonical"', '<meta name="robots" content="noindex">\n<link rel="canonical"', 1))

def about(cms, out):
    d = site_page('_about', cms)
    ld = {'@context': 'https://schema.org', '@type': 'AboutPage', 'name': d['h1'], 'url': SITE + '/about/', 'about': {'@type': 'Organization', 'name': 'LIFER.AFRICA', 'url': SITE + '/', 'email': 'hello@lifer.africa'}}
    fq, ld = faq_block(d, ld)
    have = lambda f: os.path.isfile(os.path.join(out, 'media', 'site', f))
    # the first list becomes an icon list: each line's icon is chosen from its opening words
    body = re.sub(r'<ul>(.*?)</ul>', lambda m: '<ul class="icons">%s</ul>' % re.sub(r'<li>(.*?)</li>', lambda li: '<li>%s<span>%s</span></li>' % (icon(re.split(r'</strong>', li.group(1))[0]), li.group(1)), m.group(1), flags=re.S), rich(d['body']), count=1, flags=re.S)
    b = ['<h1>%s</h1>' % e(d['h1']), '<p class="lead">%s</p>' % e(d['intro']), '<figure class="pic hero"><img src="/media/site/about.jpg" alt="%s" width="1600" height="902"><figcaption>%s</figcaption></figure>' % (e(cap('about.jpg')[0]), e(cap('about.jpg')[1])) if have('about.jpg') else '', '<div class="prose">%s</div>' % body, fq,
         '<section class="cta"><h2>Try it</h2><p>Look up a bird, start your list, or plan a day out. Try it free for a year.</p><p><a class="btn" href="/">Open the app</a></p></section>']
    os.makedirs(os.path.join(out, 'about'), exist_ok=True)
    open(os.path.join(out, 'about', 'index.html'), 'w', encoding='utf-8').write(shell(d['title'] or 'About LIFER.AFRICA: the southern African birding app', d['desc'] or clip(d['intro'], 155), '/about/', '\n'.join(x for x in b if x), ld, SITE + '/media/site/about.jpg' if have('about.jpg') else None))
    return [('/about/', None)]

# The owner's photographs on Home: file, bird, month taken, and the hotspot to name first. The number of hotspots is counted from the guides,
# and a hotspot is named only while its published guide lists the bird as a key bird. Order matters: birds at the edges face into the page.
HOME_BIRDS = [
    ('home-malachite-kingfisher.jpg', 'Malachite Kingfisher', 'April 2019', 'intaka-island'),
    ('home-crimson-breasted-shrike.jpg', 'Crimson-breasted Shrike', 'August 2018', 'mokala-national-park'),
    ('home-southern-bald-ibis.jpg', 'Southern Bald Ibis', 'September 2018', 'golden-gate-highlands-national-park'),
    ('home-cape-rock-thrush.jpg', 'Cape Rock Thrush', 'April 2025', 'rooi-els'),
    ('home-northern-black-korhaan.jpg', 'Northern Black Korhaan', 'August 2018', 'rietvlei-nature-reserve'),
    ('home-secretarybird.jpg', 'Secretarybird', 'August 2018', 'addo-elephant-national-park-main-section'),
]

def home_birds(places, have):
    cards = []
    for f, bird, when, slug in HOME_BIRDS:
        at = [p for p in places if bird in (p.get('key') or [])]
        if not at or not have(f):
            continue
        p = next((x for x in at if x['slug'] == slug), at[0])
        more = len(at) - 1
        name = re.split(r' \u2013 |: ', p['n'])[0]
        cards.append('<li><a href="/birding-hotspots/%s/"><img src="/media/site/%s" alt="%s" width="720" height="480" loading="lazy"><b>%s</b><span>Look for it at <u>%s</u>%s</span></a><small>Photo: Jarrod Cross, %s</small></li>' % (
            p['slug'], f, e(bird), e(bird), e(name), ' and %d other hotspot%s' % (more, '' if more == 1 else 's') if more else '', when))
    return '<section class="h-birds"><h2>Birds to look for, and where</h2><p>Each of these is a key bird at the hotspot named below it.</p><ul>%s</ul></section>' % ''.join(cards) if len(cards) >= 3 else ''

def home(cms, places, notes, out):
    """The designed home page. Until the app moves to /app it is written to /home/ as a preview and kept out of search engines."""
    d = site_page('_home', cms)
    groups = {}
    for p in places:
        groups.setdefault(p.get('prov') or 'Other', []).append(p)
    order = [g for g in PROV_ORDER if g in groups] + sorted(g for g in groups if g not in SA)
    anchor = lambda g: re.sub(r'[^a-z0-9]+', '-', g.lower()).strip('-')
    ld = {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'LIFER.AFRICA', 'url': SITE + '/', 'description': d['intro']}
    fq, ld = faq_block(d, ld)
    have = lambda f: os.path.isfile(os.path.join(out, 'media', 'site', f))   # the owner's own photographs, when they are in the site's files
    def fig(f, w, h, cls='', eager=False):
        if not have(f):
            return ''
        return '<figure class="ph %s"><img src="/media/site/%s" alt="%s" width="%d" height="%d"%s><figcaption>%s</figcaption></figure>' % (cls, f, e(cap(f)[0]), w, h, ' fetchpriority="high"' if eager else ' loading="lazy"', e(cap(f)[1]))
    feats = [x for x in re.split(r'(?=<h2>)', rich(d['body'])) if x]
    hero = fig('hero.jpg', 890, 1115, 'tall', True)
    b = ['<section class="h-hero%s"><div class="h-say"><h1>%s</h1><p class="lead">%s</p><p class="acts"><a class="btn" href="/">Open the app</a><a class="btn ghost" href="/birding-hotspots/">Browse birding hotspots</a></p><p class="small">Try it free for a year. No card needed.</p></div>%s</section>' % ('' if hero else ' solo', e(d['h1']), e(d['intro']), hero),
         '<section class="h-feats">%s</section>' % ''.join('<div class="h-feat">%s<div class="prose">%s%s</div></div>' % (icon(re.match(r'<h2>(.*?)</h2>', x).group(1)) if x.startswith('<h2>') else '', x, feat_link(re.match(r'<h2>(.*?)</h2>', x).group(1)) if x.startswith('<h2>') else '') for x in feats) if feats else '',
         home_birds(places, have),
         '<section class="h-band"><div><h2>%d birding hotspots %s</h2><p>Each one has its key birds, directions, costs, opening hours and a plain note on safety.%s</p><ul class="jump">%s</ul><p><a class="btn" href="/birding-hotspots/">See all hotspots</a></p></div>%s</section>' % (len(places), 'in South Africa' if all((p.get('prov') or '') in SA for p in places) else 'across southern Africa', ' Namibia, Botswana and the other neighbouring countries will follow.' if all((p.get('prov') or '') in SA for p in places) else '', ''.join('<li><a href="/birding-hotspots/#%s">%s (%d)</a></li>' % (anchor(g), e(g), len(groups[g])) for g in order), veld()),
         '<section class="h-notes"><h2>Latest Field Notes</h2><ul class="notes">%s</ul><p class="upd"><a href="/field-notes/">All Field Notes</a></p></section>' % ''.join(note_card(n) for n in notes[:3]) if notes else '', fq,
         '<section class="cta"><h2>Start your list today</h2><p>Use it in your browser or add it to your phone like an app. It works offline.</p><p><a class="btn" href="/">Open the app</a></p></section>']
    front = APP != '/'
    os.makedirs(os.path.join(out, 'home'), exist_ok=True)
    page = shell(d['title'] or 'LIFER.AFRICA: southern African birding app and hotspot guides', d['desc'] or clip(d['intro'], 155), '/' if front else '/home/', '\n'.join(x for x in b if x), ld)
    page = page.replace('</style>', HOME_CSS + '</style>', 1)
    if hero:
        page = page.replace('<link rel="icon"', '<link rel="preload" as="image" href="/media/site/hero.jpg">\n<link rel="icon"', 1).replace('<meta name="twitter:card" content="summary">', '<meta property="og:image" content="%s/media/site/hero.jpg">\n<meta name="twitter:card" content="summary_large_image">' % SITE, 1)
    if front:
        # People who use the app are sent straight on: an installed app, a browser that has used the app before (unless they came from another page of this site),
        # an old link to a hotspot inside the app, and anyone returning from signing in.
        page = page.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<script>' + FRONT_JS + '</script>', 1)
        open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(page)
        open(os.path.join(out, 'home', 'index.html'), 'w', encoding='utf-8').write('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>LIFER.AFRICA</title><meta name="robots" content="noindex"><link rel="canonical" href="%s/"><meta http-equiv="refresh" content="0; url=/"></head><body><p><a href="/">LIFER.AFRICA</a></p></body></html>\n' % SITE)
    else:
        open(os.path.join(out, 'home', 'index.html'), 'w', encoding='utf-8').write(page.replace('<link rel="canonical"', '<meta name="robots" content="noindex">\n<link rel="canonical"', 1))

FRONT_JS = """(function(){try{var q=location.search,h=location.hash,app=false,i;
if(/[?&]site(=|&|$)/.test(q))return;
if((window.matchMedia&&matchMedia('(display-mode: standalone)').matches)||navigator.standalone===true)app=true;
if(/[?&](hotspot|code|state|error)=/.test(q)||/(^#|&)(id_token|access_token|state|error|code)=/.test(h)||/^#(mod|home|birds|logbook|stats|updates|about)\\b/.test(h))app=true;
if(!app&&(!document.referrer||document.referrer.indexOf(location.origin+'/')!==0)){for(i=0;i<localStorage.length;i++){if(String(localStorage.key(i)).indexOf('sabirds.')===0){app=true;break}}}
if(app){location.replace('/app/'+q+h);return}
if('serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js').catch(function(){})}catch(e){}})();"""

# The home page's own layout. One wide measure (1120px) instead of the reading column; a bird, not a banner, opens the page.
HOME_CSS = """
body{overflow-x:clip}
.top div,.foot .fgrid,.foot .fine{max-width:1156px}
.wrap>.h-hero,.wrap>.h-feats,.wrap>.h-birds,.wrap>.h-notes,.wrap>.cta{width:min(1120px,100vw - 36px);margin-left:50%;transform:translateX(-50%)}
figure.ph{margin:0}figure.ph img{display:block;width:100%;height:auto;aspect-ratio:auto;object-fit:contain;border-radius:14px;background:var(--line)}
figure.ph figcaption{font-size:12.5px;color:var(--muted);margin-top:7px}
.h-hero{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,.8fr);gap:clamp(28px,5vw,80px);align-items:center;padding:clamp(18px,4vw,56px) 0 clamp(40px,6vw,88px)}
.h-hero.solo{grid-template-columns:1fr}
.h-hero h1{font-size:clamp(38px,5.6vw,72px);line-height:1.02;letter-spacing:-.025em;margin:0 0 22px;max-width:13ch}
.h-hero .lead{font-size:clamp(18px,1.6vw,21px);line-height:1.55;max-width:44ch;margin:0 0 26px}
.h-hero .acts{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 10px}
.h-hero figure.tall{max-width:440px;justify-self:end;width:100%}
.btn.ghost{background:transparent;border:2px solid currentColor;color:inherit;padding:11px 18px}
.h-feats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 clamp(28px,5vw,72px);padding-bottom:clamp(44px,7vw,96px)}
.h-feat{display:grid;grid-template-columns:auto minmax(0,1fr);gap:18px;align-items:start;padding:26px 0;border-top:1px solid var(--line)}
.h-feat svg.ic{width:40px;height:40px;stroke-width:1.4;padding:9px;box-sizing:content-box;border-radius:50%;background:color-mix(in srgb,var(--olive) 42%,var(--bg))}
.h-feat .prose{max-width:40ch;font-size:17.5px;line-height:1.6}
.h-feat .prose h2{font-size:clamp(22px,2.2vw,27px);line-height:1.15;letter-spacing:-.01em;margin:6px 0 8px}
.h-feat .prose p{margin:0 0 10px}
.h-birds{padding-bottom:clamp(44px,7vw,96px)}.h-birds h2{font-size:clamp(28px,3.6vw,44px);line-height:1.08;letter-spacing:-.02em;margin:0 0 10px}.h-birds>p{font-size:18px;margin:0 0 24px}
.h-birds ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:32px 22px}
.h-birds a{display:block;text-decoration:none;border-radius:14px}.h-birds img{display:block;width:100%;height:auto;aspect-ratio:3/2;border-radius:14px;background:var(--line)}
.h-birds b{display:block;font:750 20px/1.25 var(--display);margin:12px 0 2px}.h-birds span{display:block;font-size:16px;line-height:1.45}.h-birds u{text-underline-offset:3px;text-decoration-color:var(--accent);text-decoration-thickness:2px}
.h-birds small{display:block;font-size:12.5px;color:var(--muted);margin-top:4px}
.h-band{position:relative;margin:0 calc(50% - 50vw);padding:clamp(40px,6vw,76px) 18px clamp(200px,24vw,330px);background:#efe9d6;color:#151614;overflow:hidden}
.h-band>div{max-width:1120px;margin:0 auto;position:relative;z-index:1}
.h-band h2{font-size:clamp(28px,3.6vw,44px);line-height:1.08;letter-spacing:-.02em;margin:0 0 10px;max-width:18ch}
.h-band p{max-width:52ch;font-size:18px}
.h-band .jump{margin:20px 0 24px;max-width:760px}
.h-band .jump a{background:rgba(255,255,255,.72);border-color:rgba(21,22,20,.16);color:#151614}
.h-band svg.veld{position:absolute;left:0;right:0;bottom:0;width:100%;height:clamp(190px,25vw,360px);display:block}
.h-notes{padding-top:clamp(36px,6vw,72px)}.h-notes h2{font-size:clamp(26px,3vw,36px);margin:0 0 18px}
.wrap>.cta{margin-top:clamp(36px,6vw,72px)}
@media(max-width:760px){
.wrap>.h-birds{width:100vw;padding-left:18px}.h-birds ul{display:flex;gap:14px;overflow-x:auto;scroll-snap-type:x proximity;scroll-padding-left:3px;padding:3px 18px 10px 3px;margin-left:-3px}.h-birds li{flex:0 0 min(78vw,340px);scroll-snap-align:start}.h-birds>p{padding-right:18px}
.h-hero{grid-template-columns:1fr;gap:26px;padding-top:6px}
.h-hero figure.tall{max-width:none;justify-self:stretch}
.h-hero .acts .btn{flex:1 1 100%;text-align:center}
.h-feats{grid-template-columns:1fr}
.h-feat{padding:20px 0;gap:14px}.h-feat svg.ic{width:30px;height:30px;padding:8px}
}
"""

# The hotspots list narrows in steps: all provinces, then one province, then one region of it, with a Back button at each step.
# The address keeps the step (#western-cape, #western-cape/overberg-and-cape-whale-coast), so links, the browser's Back button and reloads all work.
# With scripts off, the province links simply jump down the full list.
FILTER_JS = """(function(){var nav=document.querySelector('.filt');if(!nav)return;var jump=nav.querySelector('.jump'),back=nav.querySelector('.back'),bw=nav.querySelector('.fback'),now=nav.querySelector('.fnow'),none=document.querySelector('.fnone'),find=nav.querySelector('.find'),
secs=[].slice.call(document.querySelectorAll('section.prov')),home=jump.innerHTML,first=true;
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function hit(li,q){return !q||(li.querySelector('b').textContent+' '+li.querySelector('span').textContent).toLowerCase().indexOf(q)>=0}
function draw(ev){var h=decodeURIComponent(location.hash.slice(1)).split('/'),pk=h[0]||'',rk=h[1]||'',sec=null,i,q=find.value.trim().toLowerCase(),typing=ev&&ev.type==='input';
for(i=0;i<secs.length;i++)if(secs[i].id===pk)sec=secs[i];
if(!sec){var all=0;secs.forEach(function(s){var n=0;[].forEach.call(s.querySelectorAll('li'),function(li){var on=hit(li,q);li.hidden=!on;if(on)n++});s.hidden=!n;all+=n});jump.innerHTML=home;bw.hidden=true;now.hidden=!q;now.textContent=all+(all===1?' hotspot matches':' hotspots match');none.hidden=all>0;first=false;return}
var lis=[].slice.call(sec.querySelectorAll('li')),regs={},names=[],shown=0,rname='';
lis.forEach(function(li){var k=li.getAttribute('data-rk'),n=li.getAttribute('data-reg');if(!k)return;if(!regs[k]){regs[k]={n:n,c:0};names.push(k)}regs[k].c++});
if(rk&&!regs[rk])rk='';
secs.forEach(function(s){s.hidden=s!==sec});
lis.forEach(function(li){var on=(!rk||li.getAttribute('data-rk')===rk)&&hit(li,q);li.hidden=!on;if(on)shown++});
names.sort(function(a,b){return regs[a].n<regs[b].n?-1:1});if(rk)rname=regs[rk].n;
var pname=sec.getAttribute('data-name');
jump.innerHTML=names.length>1?names.map(function(k){return '<li><a href="#'+pk+'/'+k+'"'+(k===rk?' aria-current="true"':'')+'>'+esc(regs[k].n)+' ('+regs[k].c+')</a></li>'}).join(''):'';
bw.hidden=false;back.textContent=rk?'Back to '+pname:'Back to all provinces';back.setAttribute('data-to',rk?'#'+pk:'#');
now.hidden=false;now.textContent=shown+(shown===1?' hotspot':' hotspots')+(q?' matching in ':' in ')+(rk?rname+', ':'')+pname+(rk||q||names.length<2?'':'. Choose a region to narrow it down.');
none.hidden=shown>0;
if(!typing&&(!first||location.hash)){var top=nav.getBoundingClientRect().top+window.pageYOffset-90;window.scrollTo(0,Math.max(0,top))}first=false}
function all(){find.value='';history.pushState(null,'',location.pathname+location.search);draw()}
back.addEventListener('click',function(){var to=back.getAttribute('data-to');if(to==='#')all();else location.hash=to;back.focus()});
document.querySelector('.fnone a').addEventListener('click',function(ev){ev.preventDefault();all();find.focus()});
find.hidden=false;find.addEventListener('input',draw);
window.addEventListener('hashchange',draw);window.addEventListener('popstate',draw);draw()})();"""

def index(places, out, cms=None):
    d = site_page('_hotspots', cms or {})
    groups = {}
    for p in places:
        groups.setdefault(p.get('prov') or 'Other', []).append(p)
    order = [g for g in PROV_ORDER if g in groups] + sorted(g for g in groups if g not in SA)
    anchor = lambda g: re.sub(r'[^a-z0-9]+', '-', g.lower()).strip('-')
    b = ['<h1>%s</h1>' % e(d.get('h1') or 'Birding hotspots in southern Africa'),
         '<p class="intro">%s</p>' % e((d.get('intro') or '').replace('{n}', str(len(places)))),
         '<nav class="filt" aria-label="Filter hotspots"><label class="vh" for="find">Search hotspots by name or town</label><input class="find" id="find" type="search" placeholder="Search hotspots by name or town" autocomplete="off" hidden><p class="fback" hidden><button type="button" class="back"></button></p><p class="fnow" aria-live="polite" hidden></p><ul class="jump">%s</ul></nav>' % ''.join('<li><a href="#%s">%s (%d)</a></li>' % (anchor(g), e(g), len(groups[g])) for g in order)]
    for g in order:
        # one section per province (or country); each hotspot carries its region so the page can narrow the list without reloading
        b.append('<section class="prov" id="%s" data-name="%s"><h2>%s</h2><ul class="spots">%s</ul></section>' % (anchor(g), e(g), e(g), ''.join(
            '<li data-reg="%s" data-rk="%s"><a href="/birding-hotspots/%s/"><b>%s</b><span>%s</span><i>%s</i></a></li>' % (e(p.get('reg') or ''), anchor(p.get('reg') or ''), e(p['slug']), e(p['n']), e(' \u00b7 '.join(x for x in [p.get('town'), p.get('hab')] if x)), e(clip(p.get('sum'), 150)))
            for p in sorted(groups[g], key=lambda x: x['n']))))
    b.append('<p class="fnone" hidden>No hotspots match. <a href="#">Show all hotspots</a></p>')
    b.append('<script>' + FILTER_JS + '</script>')
    fq, _ = faq_block(d, None) if d.get('faq') else ('', None)
    if fq:
        b.append(fq)
    b.append('<section class="cta"><h2>Take them with you</h2><p>Every hotspot here is also in the LIFER.AFRICA app, where you can log your sightings and keep your life list. Try it free for a year.</p><p><a class="btn" href="/">Open the app</a></p></section>')
    ld = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'Birding hotspots in southern Africa', 'numberOfItems': len(places),
          'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': p['n'], 'url': SITE + '/birding-hotspots/%s/' % p['slug']} for i, p in enumerate(sorted(places, key=lambda x: x['n']))]}
    if d.get('faq'):
        ld = faq_block(d, ld)[1]
    os.makedirs(os.path.join(out, 'birding-hotspots'), exist_ok=True)
    open(os.path.join(out, 'birding-hotspots', 'index.html'), 'w', encoding='utf-8').write(
        shell(d.get('title') or 'Birding hotspots in %s: %d guides | LIFER.AFRICA' % ('South Africa' if all((p.get('prov') or '') in SA for p in places) else 'southern Africa', len(places)), d.get('desc') or 'Guides to %d birding hotspots across South Africa and its neighbours: key birds, directions, costs, opening hours and safety notes for each site.' % len(places), '/birding-hotspots/', '\n'.join(b), ld))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--places', help='a finished public places file to build pages from')
    ap.add_argument('--base', help='the hotspots as LIFER.AFRICA wrote them; with --cms, the owner\'s edits are laid over them and <out>/places.json is written for the app')
    ap.add_argument('--cms', help='what the owner wrote in Manage (cms.json); optional')
    ap.add_argument('--out', required=True)
    ap.add_argument('--seo', help='titles, descriptions and questions written in the content editor (seo.json); optional')
    a = ap.parse_args()
    if not (a.places or a.base):
        sys.exit('give --places or --base')
    data = json.load(open(a.base or a.places, encoding='utf-8'))
    places = data['places']
    seo, notes, track = {}, [], None
    cmsfile = a.cms or a.seo
    if cmsfile and os.path.isfile(cmsfile):
        try:
            cms = json.load(open(cmsfile, encoding='utf-8'))
            seo = cms.get('pages') or {}
            raw = cms.get('notes') or []
            track = cms.get('tracking')
        except Exception as x:
            sys.exit('refusing: the edits file could not be read: %s' % x)
        if not isinstance(seo, dict) or not isinstance(raw, list):
            sys.exit('refusing: the edits file is not in the expected shape')
        D = r'\d{4}-\d{2}-\d{2}'
        for n in raw[:500]:
            if not isinstance(n, dict) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', str(n.get('slug') or '')) or len(n['slug']) > 80 or n['slug'] in [x['slug'] for x in notes]:
                continue
            t, sm, bd = (str(n.get(k) or '').strip() for k in ('title', 'summary', 'body'))
            if t and sm and bd and re.fullmatch(D, str(n.get('day') or '')):
                notes.append({'slug': n['slug'], 'title': t[:110], 'summary': sm[:300], 'body': bd[:20000], 'day': n['day'], 'upd': n['upd'] if re.fullmatch(D, str(n.get('upd') or '')) else '',
                              'cover': n['cover'] if re.fullmatch(PIC, str(n.get('cover') or '')) else '', 'alt': str(n.get('alt') or '').strip()[:200], 'cat': str(n.get('cat') or '').strip()[:40], 'author': str(n.get('author') or '').strip()[:60],
                              'seot': str(n.get('seot') or '').strip()[:70], 'seod': str(n.get('seod') or '').strip()[:170],
                              'faq': [(q, a2) for q, a2 in ((str(f.get('q') or '').strip()[:140], str(f.get('a') or '').strip()[:600]) for f in (n.get('faq') if isinstance(n.get('faq'), list) else []) if isinstance(f, dict)) if q and a2][:8]})
        notes.sort(key=lambda n: (n['day'], n['upd']), reverse=True)
    if a.base:
        # lay the owner's wording over the hotspots, then write the file the app reads
        LIMIT = {'sum': 400, 'best': 300, 'hab': 80, 'town': 120, 'fac': 1500, 'acc': 2500, 'cost': 1500, 'safe': 1200}
        for p in places:
            it = seo.get(p['slug'])
            c = it.get('content') if isinstance(it, dict) else None
            if not isinstance(c, dict) or not c:
                continue
            for k, n in LIMIT.items():
                if isinstance(c.get(k), str):
                    p[k] = c[k].strip()[:n]
            if isinstance(c.get('key'), list):
                p['key'] = [str(x).strip()[:60] for x in c['key'] if str(x).strip()][:16]
            if isinstance(c.get('cost'), str):
                p.pop('vr', None)      # the checked visitor note gives way to the owner's own wording
            if re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(it.get('upd') or '')):
                p['upd'] = max(str(p.get('upd') or ''), it['upd'])
    bad = [p['slug'] for p in places if p.get('st') != 'Published']
    if bad:
        sys.exit('refusing: unpublished hotspots in the input: ' + ', '.join(bad[:5]))
    slugs = [p['slug'] for p in places]
    if len(set(slugs)) != len(slugs) or any(not re.fullmatch(r'[a-z0-9-]+', s) for s in slugs):
        sys.exit('refusing: a hotspot address is repeated or not plain letters, digits and dashes')
    global APP
    moved = os.path.isfile(os.path.join(a.out, 'app', 'index.html'))   # the app has moved to /app/
    APP = '/app/' if moved else '/'
    if a.base:
        os.makedirs(a.out, exist_ok=True)
        json.dump(data, open(os.path.join(a.out, 'app' if moved else '', 'places.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    pol = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'legal', 'privacy-policy.html')
    set_tracking(track, open(pol, encoding='utf-8').read() if os.path.isfile(pol) else '')
    global HAS_NOTES, FOOT_PROV, OUT, OG_DEFAULT, ALL_PLACES
    OUT = a.out; ALL_PLACES = places
    OG_DEFAULT = SITE + '/media/site/hero.jpg' if os.path.isfile(os.path.join(a.out, 'media', 'site', 'hero.jpg')) else ''
    HAS_NOTES = bool(notes)
    by = {}
    for p in places:
        by[p.get('prov') or 'Other'] = by.get(p.get('prov') or 'Other', 0) + 1
    FOOT_PROV = [(g, by[g]) for g in PROV_ORDER if g in by] + [(g, by[g]) for g in sorted(by) if g not in PROV_ORDER]
    root = os.path.join(a.out, 'birding-hotspots')
    if os.path.isdir(root):
        shutil.rmtree(root)   # so a hotspot that is unpublished later loses its page
    global SITE_PAGES
    sb = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'site.base.json')
    SITE_PAGES = json.load(open(sb, encoding='utf-8')) if os.path.isfile(sb) else {}
    index(places, a.out, seo)
    home(seo, places, notes, a.out)
    if a.base:   # only when building the website itself
        legal(a.out)
        notfound(a.out)
    urls = [('/', data.get('made')), ('/birding-hotspots/', data.get('made'))] + [(hotspot(p, a.out, seo.get(p['slug']) if isinstance(seo.get(p['slug']), dict) else None), p.get('upd')) for p in places] + field_notes(notes, a.out, seo) + about(seo, a.out) + [('/privacy-policy', None), ('/terms-and-conditions', None)]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
        '  <url><loc>%s%s</loc>%s</url>\n' % (SITE, e(u), '<lastmod>%s</lastmod>' % e(d) if re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(d or '')) else '') for u, d in urls) + '</urlset>\n'
    open(os.path.join(a.out, 'sitemap.xml'), 'w', encoding='utf-8').write(sm)
    open(os.path.join(a.out, 'robots.txt'), 'w', encoding='utf-8').write('User-agent: *\nAllow: /\nDisallow: /manage/\nDisallow: /crm/\n\nSitemap: %s/sitemap.xml\n' % SITE)
    print('%d hotspot pages, 1 list page, %d field notes, sitemap with %d addresses' % (len(places), len(notes), len(urls)))

if __name__ == '__main__':
    main()
