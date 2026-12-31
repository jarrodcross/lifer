#!/usr/bin/env python3
"""Builds the stand-alone hotspot pages for search engines and AI assistants.

    python3 tools/build_pages.py --places <public places.json> --out <site folder>

Reads ONLY the public places file (Published hotspots), so drafts can never reach a page.
Writes  <out>/birding-hotspots/index.html, one <out>/birding-hotspots/<slug>/index.html per hotspot,
<out>/sitemap.xml and <out>/robots.txt. Pages carry no links off the site except the photo credit,
which a Creative Commons licence requires.
"""
import argparse, html, json, os, re, shutil, sys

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
.top{border-bottom:1px solid var(--line);background:var(--surface)}
.top div,.wrap,.foot div{max-width:820px;margin:0 auto;padding:0 18px}
.top div{display:flex;align-items:center;gap:14px;min-height:60px}
.brand{font:800 20px var(--display);text-decoration:none;letter-spacing:.2px;margin-right:auto;display:inline-block;padding:16px 0}
.top a.nav{font-weight:650;font-size:15px;padding:12px 0;display:inline-block;white-space:nowrap}
.wrap{padding-top:22px;padding-bottom:40px}
.crumb{font-size:14.5px;color:var(--muted);margin:0 0 10px}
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
.foot{border-top:1px solid var(--line);margin-top:20px}
.foot div{padding-top:18px;padding-bottom:28px;font-size:14.5px;color:var(--muted);display:flex;flex-wrap:wrap;gap:6px 18px}
.intro{font-size:18.5px;max-width:62ch}
.jump{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 4px;padding:0;list-style:none}
.jump a{display:inline-block;border:1px solid var(--line);background:var(--surface);border-radius:999px;padding:8px 14px;font-weight:650;font-size:15px;text-decoration:none}
ul.spots{list-style:none;margin:0;padding:0;display:grid;gap:10px}
ul.spots li{background:var(--surface);border:1px solid var(--line);border-radius:14px}
ul.spots a{display:block;padding:14px 16px;text-decoration:none}
ul.spots b{display:block;font:750 18.5px/1.25 var(--display)}
ul.spots span{display:block;color:var(--muted);font-size:14.5px;font-weight:600;margin:2px 0 4px}
ul.spots i{font-style:normal;font-size:15.5px}
a:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
""".strip()

def shell(title, desc, path, body, ld, image=None):
    url = SITE + path
    og = ('<meta property="og:image" content="%s">' % e(image)) if image else ''
    return """<!DOCTYPE html>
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
<header class="top"><div><a class="brand" href="/">LIFER.AFRICA</a><a class="nav" href="/birding-hotspots/">Hotspots</a>%s<a class="nav" href="/">Open app</a></div></header>
<main class="wrap">
%s
</main>
<footer class="foot"><div><span>LIFER.AFRICA: Southern African Birding</span><a href="/birding-hotspots/">All birding hotspots</a>%s<a href="/privacy-policy">Privacy</a><a href="/terms-and-conditions">Terms</a></div></footer>
</body>
</html>
""" % (e(title), e(desc), e(url), e(title), e(desc), e(url), og, 'summary_large_image' if image else 'summary', CSS,
       json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026'),
       '<a class="nav" href="/field-notes/">Field Notes</a>' if HAS_NOTES else '', body, '<a href="/field-notes/">Field Notes</a>' if HAS_NOTES else '')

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
    image = SITE + '/' + p['cover'] if p.get('cover') else None
    b = ['<p class="crumb"><a href="/birding-hotspots/">Birding hotspots</a> \u203a %s</p>' % e(prov or country), '<h1>%s</h1>' % e(name), '<p class="where">%s</p>' % e(where)]
    if p.get('cover'):
        b.append('<figure><img src="/%s" alt="%s" width="1200" height="800" fetchpriority="high"><figcaption>%s</figcaption></figure>' % (e(p['cover']), e((p.get('ph') or {}).get('caption') or name), credit(p)))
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

HAS_NOTES = False   # set once the owner has a note live; adds Field Notes to every page's menu

def rich(s):
    """The owner's plain writing as page markup. Blank lines part paragraphs, a line starting '## ' is a heading,
    lines starting '- ' are a list. Everything is escaped: nothing the owner types can become markup or script."""
    out, para, items = [], [], []
    def flush():
        if para:
            out.append('<p>%s</p>' % '<br>'.join(e(x) for x in para)); para[:] = []
        if items:
            out.append('<ul class="birds">%s</ul>' % ''.join('<li>%s</li>' % e(x) for x in items)); items[:] = []
    for line in str(s or '').replace('\r', '').split('\n'):
        t = line.strip()
        if not t:
            flush()
        elif t.startswith('## ') and t[3:].strip():
            flush(); out.append('<h2>%s</h2>' % e(t[3:].strip()))
        elif t.startswith('- ') and t[2:].strip():
            if para:
                flush()
            items.append(t[2:].strip())
        else:
            if items:
                flush()
            para.append(t)
    flush()
    return ''.join(out)

def field_notes(notes, out):
    """Writes /field-notes/ and one page per note. Returns their sitemap entries."""
    root = os.path.join(out, 'field-notes')
    if os.path.isdir(root):
        shutil.rmtree(root)   # so a note the owner removes loses its page
    if not notes:
        return []
    os.makedirs(root)
    urls = [('/field-notes/', max(n['upd'] or n['day'] for n in notes))]
    for n in notes:
        path = '/field-notes/%s/' % n['slug']
        b = ['<nav class="crumbs"><a href="/">LIFER.AFRICA</a> \u203a <a href="/field-notes/">Field Notes</a></nav>',
             '<h1>%s</h1>' % e(n['title']), '<p class="where">%s</p>' % e(nice_date(n['day'])), '<p class="intro">%s</p>' % e(n['summary']), rich(n['body']),
             '<section class="cta"><h2>Keep your own list</h2><p>LIFER.AFRICA lists the birds of southern Africa and keeps your sightings, photos and life list. Try it free for a year.</p><p><a class="btn" href="/">Open LIFER.AFRICA</a></p></section>',
             '<p class="upd"><a href="/field-notes/">More Field Notes</a></p>']
        ld = {'@context': 'https://schema.org', '@type': 'BlogPosting', 'headline': n['title'], 'description': n['summary'], 'datePublished': n['day'], 'dateModified': n['upd'] or n['day'],
              'mainEntityOfPage': SITE + path, 'author': {'@type': 'Organization', 'name': 'LIFER.AFRICA', 'url': SITE + '/'}, 'publisher': {'@type': 'Organization', 'name': 'LIFER.AFRICA', 'url': SITE + '/'}}
        os.makedirs(os.path.join(root, n['slug']))
        open(os.path.join(root, n['slug'], 'index.html'), 'w', encoding='utf-8').write(shell(clip(n['title'], 48) + ' | LIFER.AFRICA', clip(n['summary'], 155), path, '\n'.join(b), ld))
        urls.append((path, n['upd'] or n['day']))
    b = ['<h1>Field Notes</h1>', '<p class="intro">Stories, trip reports and birding advice from southern Africa, by LIFER.AFRICA.</p>',
         '<ul class="spots">%s</ul>' % ''.join('<li><a href="/field-notes/%s/"><b>%s</b><span>%s</span><i>%s</i></a></li>' % (e(n['slug']), e(n['title']), e(nice_date(n['day'])), e(clip(n['summary'], 200))) for n in notes)]
    ld = {'@context': 'https://schema.org', '@type': 'Blog', 'name': 'LIFER.AFRICA Field Notes', 'url': SITE + '/field-notes/',
          'blogPost': [{'@type': 'BlogPosting', 'headline': n['title'], 'url': SITE + '/field-notes/%s/' % n['slug'], 'datePublished': n['day']} for n in notes]}
    open(os.path.join(root, 'index.html'), 'w', encoding='utf-8').write(shell('Field Notes: birding stories from southern Africa | LIFER.AFRICA', 'Stories, trip reports and birding advice from southern Africa, written by LIFER.AFRICA.', '/field-notes/', '\n'.join(b), ld))
    return urls

def index(places, out):
    groups = {}
    for p in places:
        groups.setdefault(p.get('prov') or 'Other', []).append(p)
    order = [g for g in PROV_ORDER if g in groups] + sorted(g for g in groups if g not in SA)
    anchor = lambda g: re.sub(r'[^a-z0-9]+', '-', g.lower()).strip('-')
    b = ['<h1>Birding hotspots in southern Africa</h1>',
         '<p class="intro">%d birding sites, each with its key birds, how to get there, what it costs, opening hours and a plain note on safety. Written for birders planning a day out or a trip.</p>' % len(places),
         '<ul class="jump">%s</ul>' % ''.join('<li><a href="#%s">%s (%d)</a></li>' % (anchor(g), e(g), len(groups[g])) for g in order)]
    for g in order:
        b.append('<h2 id="%s">%s</h2><ul class="spots">%s</ul>' % (anchor(g), e(g), ''.join(
            '<li><a href="/birding-hotspots/%s/"><b>%s</b><span>%s</span><i>%s</i></a></li>' % (e(p['slug']), e(p['n']), e(' \u00b7 '.join(x for x in [p.get('town'), p.get('hab')] if x)), e(clip(p.get('sum'), 150)))
            for p in sorted(groups[g], key=lambda x: x['n']))))
    b.append('<section class="cta"><h2>Take them with you</h2><p>Every hotspot here is also in the LIFER.AFRICA app, where you can log your sightings and keep your life list. Try it free for a year.</p><p><a class="btn" href="/">Open LIFER.AFRICA</a></p></section>')
    ld = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'Birding hotspots in southern Africa', 'numberOfItems': len(places),
          'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': p['n'], 'url': SITE + '/birding-hotspots/%s/' % p['slug']} for i, p in enumerate(sorted(places, key=lambda x: x['n']))]}
    os.makedirs(os.path.join(out, 'birding-hotspots'), exist_ok=True)
    open(os.path.join(out, 'birding-hotspots', 'index.html'), 'w', encoding='utf-8').write(
        shell('Birding hotspots in southern Africa: %d site guides | LIFER.AFRICA' % len(places), 'Guides to %d birding hotspots across South Africa and its neighbours: key birds, directions, costs, opening hours and safety notes for each site.' % len(places), '/birding-hotspots/', '\n'.join(b), ld))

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
    seo, notes = {}, []
    cmsfile = a.cms or a.seo
    if cmsfile and os.path.isfile(cmsfile):
        try:
            cms = json.load(open(cmsfile, encoding='utf-8'))
            seo = cms.get('pages') or {}
            raw = cms.get('notes') or []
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
                notes.append({'slug': n['slug'], 'title': t[:110], 'summary': sm[:300], 'body': bd[:20000], 'day': n['day'], 'upd': n['upd'] if re.fullmatch(D, str(n.get('upd') or '')) else ''})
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
    if a.base:
        os.makedirs(a.out, exist_ok=True)
        json.dump(data, open(os.path.join(a.out, 'places.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    global HAS_NOTES
    HAS_NOTES = bool(notes)
    root = os.path.join(a.out, 'birding-hotspots')
    if os.path.isdir(root):
        shutil.rmtree(root)   # so a hotspot that is unpublished later loses its page
    index(places, a.out)
    urls = [('/', data.get('made')), ('/birding-hotspots/', data.get('made'))] + [(hotspot(p, a.out, seo.get(p['slug']) if isinstance(seo.get(p['slug']), dict) else None), p.get('upd')) for p in places] + field_notes(notes, a.out) + [('/privacy-policy', None), ('/terms-and-conditions', None)]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
        '  <url><loc>%s%s</loc>%s</url>\n' % (SITE, e(u), '<lastmod>%s</lastmod>' % e(d) if re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(d or '')) else '') for u, d in urls) + '</urlset>\n'
    open(os.path.join(a.out, 'sitemap.xml'), 'w', encoding='utf-8').write(sm)
    open(os.path.join(a.out, 'robots.txt'), 'w', encoding='utf-8').write('User-agent: *\nAllow: /\nDisallow: /manage/\nDisallow: /crm/\n\nSitemap: %s/sitemap.xml\n' % SITE)
    print('%d hotspot pages, 1 list page, %d field notes, sitemap with %d addresses' % (len(places), len(notes), len(urls)))

if __name__ == '__main__':
    main()
