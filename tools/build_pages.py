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
.prose figure.side{float:right;width:min(42%,260px);margin:6px 0 14px 22px}.prose figure.side img{aspect-ratio:4/5;object-fit:cover;border-radius:14px}figure.pic.hero img{border-radius:14px;aspect-ratio:2/1}@media(max-width:520px){.prose figure.side{display:none}figure.pic.hero img{aspect-ratio:3/2}}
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
<footer class="foot"><div><span>LIFER.AFRICA: Southern African Birding</span><a href="/birding-hotspots/">All birding hotspots</a>%s<a href="/about/">About</a><a href="/privacy-policy">Privacy</a><a href="/terms-and-conditions">Terms</a></div></footer>
</body>
</html>
""" % (e(title), e(desc), e(url), e(title), e(desc), e(url), og, 'summary_large_image' if image else 'summary', CSS + ('@media(max-width:480px){.top div{flex-wrap:wrap;row-gap:0;padding-bottom:4px}.brand{width:100%;padding:12px 0 0}}' if HAS_NOTES else ''),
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
            flush(); out.append('<figure class="pic"><img src="%s" alt="%s" loading="lazy">%s</figure>' % (pic.group(2), e(pic.group(1)), '<figcaption>%s</figcaption>' % inline(pic.group(3)) if pic.group(3) else ''))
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

def note_card(n):
    return '<li><a href="/field-notes/%s/">%s<div>%s<b>%s</b><span>%s</span><i>%s</i></div></a></li>' % (
        e(n['slug']), '<img src="%s" alt="" loading="lazy">' % n['cover'] if n['cover'] else '', '<em>%s</em>' % e(n['cat']) if n['cat'] else '', e(n['title']), e(nice_date(n['day'])), e(clip(n['summary'], 170)))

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
             '<figure class="pic hero"><img src="%s" alt="%s"></figure>' % (n['cover'], e(n['alt'])) if n['cover'] else '',
             '<div class="prose">%s</div>' % rich(n['body']),
             '<h2>Questions</h2>' + ''.join('<h3>%s</h3>%s' % (e(q), paras(a2)) for q, a2 in n['faq']) if n['faq'] else '', '</article>',
             '<section class="cta"><h2>Keep your own list</h2><p>LIFER.AFRICA lists the birds of southern Africa and keeps your sightings, photos and life list. Try it free for a year.</p><p><a class="btn" href="/">Open LIFER.AFRICA</a></p></section>',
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

def about(cms, out):
    d = site_page('_about', cms)
    ld = {'@context': 'https://schema.org', '@type': 'AboutPage', 'name': d['h1'], 'url': SITE + '/about/', 'about': {'@type': 'Organization', 'name': 'LIFER.AFRICA', 'url': SITE + '/', 'email': 'hello@lifer.africa'}}
    fq, ld = faq_block(d, ld)
    have = lambda f: os.path.isfile(os.path.join(out, 'media', 'site', f))
    body = rich(d['body'])
    if have('about-side.jpg'):
        body = body.replace('<h2>', '<figure class="side"><img src="/media/site/about-side.jpg" alt="%s" width="760" height="761" loading="lazy"><figcaption>%s</figcaption></figure><h2>' % (e(cap('about-side.jpg')[0]), e(cap('about-side.jpg')[1])), 1)
    b = ['<h1>%s</h1>' % e(d['h1']), '<p class="lead">%s</p>' % e(d['intro']), '<figure class="pic hero"><img src="/media/site/about.jpg" alt="%s" width="1600" height="902"><figcaption>%s</figcaption></figure>' % (e(cap('about.jpg')[0]), e(cap('about.jpg')[1])) if have('about.jpg') else '', '<div class="prose">%s</div>' % body, fq,
         '<section class="cta"><h2>Try it</h2><p>Look up a bird, start your list, or plan a day out. Try it free for a year.</p><p><a class="btn" href="/">Open LIFER.AFRICA</a></p></section>']
    os.makedirs(os.path.join(out, 'about'), exist_ok=True)
    open(os.path.join(out, 'about', 'index.html'), 'w', encoding='utf-8').write(shell(d['title'] or 'About LIFER.AFRICA: the southern African birding app', d['desc'] or clip(d['intro'], 155), '/about/', '\n'.join(x for x in b if x), ld, SITE + '/media/site/about.jpg' if have('about.jpg') else None))
    return [('/about/', None)]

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
    rows = ['row-know.jpg', 'row-list.jpg', 'row-find.jpg', 'row-plan.jpg']
    feats = [x for x in re.split(r'(?=<h2>)', rich(d['body'])) if x]
    hero = fig('hero.jpg', 890, 1115, 'tall', True)
    b = ['<section class="h-hero%s"><div class="h-say"><h1>%s</h1><p class="lead">%s</p><p class="acts"><a class="btn" href="/">Open the app</a><a class="btn ghost" href="/birding-hotspots/">Browse birding hotspots</a></p><p class="small">Try it free for a year. No card needed.</p></div>%s</section>' % ('' if hero else ' solo', e(d['h1']), e(d['intro']), hero),
         '<div class="h-rows">%s</div>' % ''.join('<section class="h-row%s">%s<div class="prose">%s</div></section>' % ('' if (i < len(rows) and x.startswith('<h2>') and have(rows[i])) else ' plain', fig(rows[i], 1400, 933) if i < len(rows) and x.startswith('<h2>') else '', x) for i, x in enumerate(feats)) if feats else '',
         '<section class="h-band%s"><div><h2>%d birding hotspots %s</h2><p>Each one has its key birds, directions, costs, opening hours and a plain note on safety.%s</p><ul class="jump">%s</ul><p><a class="btn" href="/birding-hotspots/">See all hotspots</a></p>%s</div></section>' % (' pic' if have('band.jpg') else '', len(places), 'in South Africa' if all((p.get('prov') or '') in SA for p in places) else 'across southern Africa', ' Namibia, Botswana and the other neighbouring countries will follow.' if all((p.get('prov') or '') in SA for p in places) else '', ''.join('<li><a href="/birding-hotspots/#%s">%s (%d)</a></li>' % (anchor(g), e(g), len(groups[g])) for g in order), '<small class="cap">%s</small>' % e(cap('band.jpg')[1]) if have('band.jpg') else ''),
         '<section class="h-notes"><h2>Latest Field Notes</h2><ul class="notes">%s</ul><p class="upd"><a href="/field-notes/">All Field Notes</a></p></section>' % ''.join(note_card(n) for n in notes[:3]) if notes else '', fq,
         '<section class="cta"><h2>Start your list today</h2><p>Use it in your browser or add it to your phone like an app. It works offline.</p><p><a class="btn" href="/">Open LIFER.AFRICA</a></p></section>']
    os.makedirs(os.path.join(out, 'home'), exist_ok=True)
    page = shell(d['title'] or 'LIFER.AFRICA: southern African birding app, life list and hotspot guides', d['desc'] or clip(d['intro'], 155), '/home/', '\n'.join(x for x in b if x), ld)
    page = page.replace('</style>', HOME_CSS + '</style>', 1)
    if hero:
        page = page.replace('<link rel="icon"', '<link rel="preload" as="image" href="/media/site/hero.jpg">\n<link rel="icon"', 1).replace('<meta name="twitter:card" content="summary">', '<meta property="og:image" content="%s/media/site/hero.jpg">\n<meta name="twitter:card" content="summary_large_image">' % SITE, 1)
    open(os.path.join(out, 'home', 'index.html'), 'w', encoding='utf-8').write(page.replace('<link rel="canonical"', '<meta name="robots" content="noindex">\n<link rel="canonical"', 1))

# The home page's own layout. One wide measure (1120px) instead of the reading column; a bird, not a banner, opens the page.
HOME_CSS = """
body{overflow-x:clip}
.top div,.foot div{max-width:1156px}
.wrap>.h-hero,.wrap>.h-rows,.wrap>.h-notes,.wrap>.cta{width:min(1120px,100vw - 36px);margin-left:50%;transform:translateX(-50%)}
figure.ph{margin:0}figure.ph img{display:block;width:100%;height:auto;aspect-ratio:3/2;object-fit:cover;border-radius:14px;background:var(--line)}
figure.ph figcaption{font-size:12.5px;color:var(--muted);margin-top:7px}
.h-hero{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,.85fr);gap:clamp(28px,5vw,72px);align-items:center;padding:clamp(18px,4vw,56px) 0 clamp(36px,6vw,84px)}
.h-hero.solo{grid-template-columns:1fr}
.h-hero h1{font-size:clamp(38px,5.6vw,72px);line-height:1.02;letter-spacing:-.025em;margin:0 0 22px;max-width:13ch}
.h-hero .lead{font-size:clamp(18px,1.6vw,21px);line-height:1.55;max-width:44ch;margin:0 0 26px}
.h-hero .acts{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 10px}
.h-hero figure.tall img{aspect-ratio:4/5;object-position:50% 30%}
.btn.ghost{background:transparent;border:2px solid currentColor;color:inherit;padding:11px 18px}
.h-rows{display:grid;gap:clamp(44px,7vw,104px);padding-bottom:clamp(44px,7vw,96px)}
.h-row{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:clamp(22px,4.5vw,64px);align-items:center}
.h-row:nth-child(even)>figure{order:2}.h-row:nth-child(even){grid-template-columns:minmax(0,1fr) minmax(0,1.25fr)}
.h-row.plain{grid-template-columns:1fr}
.h-row .prose{max-width:38ch;font-size:19px;line-height:1.6}
.h-row .prose h2{font-size:clamp(26px,3vw,38px);line-height:1.1;letter-spacing:-.015em;margin:0 0 14px}
.h-row .prose p{margin:0 0 14px}
.h-band{margin:0 calc(50% - 50vw);padding:clamp(44px,7vw,88px) 18px;background:color-mix(in srgb,var(--olive) 38%,var(--bg))}
.h-band>div{max-width:1120px;margin:0 auto;position:relative}
.h-band h2{font-size:clamp(28px,3.6vw,44px);line-height:1.08;letter-spacing:-.02em;margin:0 0 10px;max-width:18ch}
.h-band p{max-width:52ch;font-size:18px}
.h-band .jump{margin:22px 0 26px}
.h-band.pic{background:#17140f url(/media/site/band.jpg) center 58%/cover;color:#fff;position:relative}
.h-band.pic::before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(12,10,8,.82),rgba(12,10,8,.55) 55%,rgba(12,10,8,.15))}
.h-band.pic .jump a{background:rgba(255,255,255,.14);border-color:rgba(255,255,255,.45);color:#fff;backdrop-filter:blur(3px)}
.h-band.pic .cap{position:absolute;right:0;bottom:-34px;font-size:12.5px;color:#eee6da}
.h-notes{padding-top:clamp(36px,6vw,72px)}.h-notes h2{font-size:clamp(26px,3vw,36px);margin:0 0 18px}
.wrap>.cta{margin-top:clamp(36px,6vw,72px)}
@media(max-width:760px){
.h-hero{grid-template-columns:1fr;gap:22px;padding-top:6px}
.h-hero figure.tall{order:-1}.h-hero figure.tall img{aspect-ratio:3/2;object-position:50% 20%}
.h-hero .acts .btn{flex:1 1 100%;text-align:center}
.h-row,.h-row:nth-child(even){grid-template-columns:1fr;gap:16px}.h-row:nth-child(even)>figure{order:0}
.h-row .prose{max-width:none;font-size:18px}
.h-band.pic::before{background:linear-gradient(180deg,rgba(12,10,8,.72),rgba(12,10,8,.6))}
.h-band.pic .cap{position:static;display:block;margin-top:8px}
}
"""

def index(places, out, cms=None):
    d = site_page('_hotspots', cms or {})
    groups = {}
    for p in places:
        groups.setdefault(p.get('prov') or 'Other', []).append(p)
    order = [g for g in PROV_ORDER if g in groups] + sorted(g for g in groups if g not in SA)
    anchor = lambda g: re.sub(r'[^a-z0-9]+', '-', g.lower()).strip('-')
    b = ['<h1>%s</h1>' % e(d.get('h1') or 'Birding hotspots in southern Africa'),
         '<p class="intro">%s</p>' % e((d.get('intro') or '').replace('{n}', str(len(places)))),
         '<ul class="jump">%s</ul>' % ''.join('<li><a href="#%s">%s (%d)</a></li>' % (anchor(g), e(g), len(groups[g])) for g in order)]
    for g in order:
        b.append('<h2 id="%s">%s</h2><ul class="spots">%s</ul>' % (anchor(g), e(g), ''.join(
            '<li><a href="/birding-hotspots/%s/"><b>%s</b><span>%s</span><i>%s</i></a></li>' % (e(p['slug']), e(p['n']), e(' \u00b7 '.join(x for x in [p.get('town'), p.get('hab')] if x)), e(clip(p.get('sum'), 150)))
            for p in sorted(groups[g], key=lambda x: x['n']))))
    fq, _ = faq_block(d, None) if d.get('faq') else ('', None)
    if fq:
        b.append(fq)
    b.append('<section class="cta"><h2>Take them with you</h2><p>Every hotspot here is also in the LIFER.AFRICA app, where you can log your sightings and keep your life list. Try it free for a year.</p><p><a class="btn" href="/">Open LIFER.AFRICA</a></p></section>')
    ld = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'Birding hotspots in southern Africa', 'numberOfItems': len(places),
          'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': p['n'], 'url': SITE + '/birding-hotspots/%s/' % p['slug']} for i, p in enumerate(sorted(places, key=lambda x: x['n']))]}
    if d.get('faq'):
        ld = faq_block(d, ld)[1]
    os.makedirs(os.path.join(out, 'birding-hotspots'), exist_ok=True)
    open(os.path.join(out, 'birding-hotspots', 'index.html'), 'w', encoding='utf-8').write(
        shell(d.get('title') or 'Birding hotspots in southern Africa: %d site guides | LIFER.AFRICA' % len(places), d.get('desc') or 'Guides to %d birding hotspots across South Africa and its neighbours: key birds, directions, costs, opening hours and safety notes for each site.' % len(places), '/birding-hotspots/', '\n'.join(b), ld))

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
    if a.base:
        os.makedirs(a.out, exist_ok=True)
        json.dump(data, open(os.path.join(a.out, 'places.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    global HAS_NOTES
    HAS_NOTES = bool(notes)
    root = os.path.join(a.out, 'birding-hotspots')
    if os.path.isdir(root):
        shutil.rmtree(root)   # so a hotspot that is unpublished later loses its page
    global SITE_PAGES
    sb = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'site.base.json')
    SITE_PAGES = json.load(open(sb, encoding='utf-8')) if os.path.isfile(sb) else {}
    index(places, a.out, seo)
    home(seo, places, notes, a.out)
    urls = [('/', data.get('made')), ('/birding-hotspots/', data.get('made'))] + [(hotspot(p, a.out, seo.get(p['slug']) if isinstance(seo.get(p['slug']), dict) else None), p.get('upd')) for p in places] + field_notes(notes, a.out, seo) + about(seo, a.out) + [('/privacy-policy', None), ('/terms-and-conditions', None)]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
        '  <url><loc>%s%s</loc>%s</url>\n' % (SITE, e(u), '<lastmod>%s</lastmod>' % e(d) if re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(d or '')) else '') for u, d in urls) + '</urlset>\n'
    open(os.path.join(a.out, 'sitemap.xml'), 'w', encoding='utf-8').write(sm)
    open(os.path.join(a.out, 'robots.txt'), 'w', encoding='utf-8').write('User-agent: *\nAllow: /\nDisallow: /manage/\nDisallow: /crm/\n\nSitemap: %s/sitemap.xml\n' % SITE)
    print('%d hotspot pages, 1 list page, %d field notes, sitemap with %d addresses' % (len(places), len(notes), len(urls)))

if __name__ == '__main__':
    main()
