"""Разовая задача (31.12.2026): памятные монеты США из обращения (четвертаки штатов и территорий, президентские доллары) с сайта Монетного двора США.
Правила: Design Use Policy для этих программ (usmint.gov/news/image-library), источник указывается «United States Mint image».
STEP=pages: библиотека снимков и страницы монет → us_src/pages.json.gz; STEP=images: снимки из tools/hi/us_images.json → us_src/img/*.webp.
Один поток, пауза между запросами; robots.txt соблюдается; при отказе (401/429 или два 403 подряд) останавливается."""
import gzip, hashlib, io, json, os, re, sys, time, zipfile
from urllib.parse import quote, urljoin, urlsplit
from urllib.robotparser import RobotFileParser
import requests
UA = 'JadigerCatalogBot/1.0 (https://jadiger.com; coin catalog; one-off fetch)'
B = 'https://www.usmint.gov/'; OK = {'usmint.gov', 'www.usmint.gov'}
S = requests.Session(); S.headers['User-Agent'] = UA
step = os.environ.get('STEP', 'pages'); T0 = time.time(); no = 0; bad = {}; index = {}; P = {}
os.makedirs('us_src/img', exist_ok=True)
rp = RobotFileParser(); r = S.get(B + 'robots.txt', timeout=(10, 30)); rp.parse(r.text.splitlines() if r.status_code == 200 else [])
open('us_src/robots.txt', 'w').write(f'{r.status_code}\n{r.text}')
pause = min(10, max(1.0, float(rp.crawl_delay(UA) or 0))); print('robots', r.status_code, 'пауза', pause, flush=True)
def finish():
    if P: gzip.open('us_src/pages.json.gz', 'wb').write(json.dumps(P, ensure_ascii=False).encode())
    json.dump({'files': index, 'bad': bad}, open('us_src/index.json', 'w'), ensure_ascii=False, indent=0)
    print('готово: страниц', len(P), 'снимков', len(index), 'не взято', len(bad), round(time.time() - T0), 'с', flush=True)
def req(u):
    global no
    if urlsplit(u).hostname not in OK: raise RuntimeError('чужой сайт')
    if not rp.can_fetch(UA, u): raise RuntimeError('robots.txt не разрешает')
    r = S.get(u, timeout=(10, 90)); time.sleep(pause)
    if r.status_code == 403: no += 1; print('  403', u, flush=True)
    if r.status_code in (401, 429) or no >= 2: print('отказ', r.status_code, u, flush=True); bad['отказ'] = f'{r.status_code} {u}'; finish(); sys.exit(0)
    if r.status_code == 200: no = 0
    if r.status_code != 200: raise RuntimeError(f'HTTP {r.status_code}')
    if urlsplit(r.url).hostname not in OK: raise RuntimeError('переадресация на чужой сайт ' + r.url[:80])
    return r
def page(u):
    if u in P: return P[u]
    try: r = req(u); P[u] = r.text; print('  +', len(r.text), u, r.url if r.url != u else '', flush=True); return P[u]
    except Exception as e: bad[u] = f'{type(e).__name__} {str(e)[:90]}'; print('  !', u, bad[u], flush=True); return ''
def links(u, rx):
    return sorted({urljoin(u, h).split('#')[0].split('?')[0] for h in re.findall(r'href="([^"]+)"', P.get(u, '')) if re.search(rx, h)})
if step == 'pages':
    L = B + 'news/image-library'
    for u in [L, L + '/circulating', L + '/50-state-quarters', L + '/dc-and-territories-quarters', L + '/presidential-dollar-coins', L + '/presidential-1-dollar-coins', L + '/presidential-dollar']: page(u)
    for u in links(L, r'image-library/') + links(L + '/circulating', r'image-library/'):
        if re.search(r'quarter|dollar|president|circulat', u): page(u)
    C = B + 'coins/coin-medal-programs/'
    for u in [C[:-1], C + '50-state-quarters', C + 'dc-and-us-territories', C + 'presidential-dollar-coin', C + 'circulating-coins']: page(u)
    for u in links(C[:-1], r'(state-quarter|territor|president)'): page(u)
    sub = []
    for p in list(P):
        if 'coin-medal-programs' in p: sub += links(p, r'coin-medal-programs/(50-state|dc-and|presidential-dollar)[^/]*/[a-z]')
    for u in sorted(set(sub))[:140]: page(u)
    for u in [B + 'about/production-sales-figures/circulating-coins-production', B + 'learn/coin-and-medal-programs/coin-specifications']: page(u)
else:
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = 400_000_000
    U = json.load(open('tools/hi/us_images.json')); print('снимков', len(U), flush=True)
    def put(k, name, data):
        im = Image.open(io.BytesIO(data)); im.load(); w, h = im.size; m = im.mode
        if m == 'CMYK': im = im.convert('RGB')
        im = im.convert('RGBA' if m in ('RGBA', 'LA', 'P', 'PA') else 'RGB')
        if max(im.size) > 1600: im.thumbnail((1600, 1600), Image.LANCZOS)
        im.save(f'us_src/img/{k}.webp', 'WEBP', quality=90, method=4); index[name] = [k, w, h, m]
    for u in U:
        if time.time() - T0 > 4000: bad['время'] = 'остановка'; break
        try:
            d = req(quote(u, safe=":/%?=&()',+@!~*;")).content
            if d[:2] == b'PK':
                for n in zipfile.ZipFile(io.BytesIO(d)).namelist():
                    if re.search(r'\.(jpe?g|png|tiff?|webp)$', n, re.I) and '__MACOSX' not in n: put(hashlib.sha1((u + n).encode()).hexdigest()[:12], u + '#' + n, zipfile.ZipFile(io.BytesIO(d)).read(n))
            else: put(hashlib.sha1(u.encode()).hexdigest()[:12], u, d)
        except Exception as e: bad[u] = f'{type(e).__name__} {str(e)[:90]}'; print('  !', u, bad[u], flush=True)
finish()
