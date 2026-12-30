"""Разовая задача (30.12.2026): памятные монеты Румынии с сайта Нацбанка (bnr.ro, условия сайта: воспроизведение с указанием источника).
STEP=pages: список и страницы монет → ro_src/pages.json.gz; STEP=images: снимки из tools/hi/ro_images.json → ro_src/img/*.webp.
Один поток, пауза между запросами; robots.txt соблюдается; при отказе (401/429 или два 403 подряд) останавливается."""
import gzip, hashlib, io, json, os, re, sys, time
from urllib.parse import quote, urlsplit
from urllib.robotparser import RobotFileParser
import requests
UA = 'JadigerCatalogBot/1.0 (https://jadiger.com; coin catalog; one-off fetch)'
B = 'https://www.bnr.ro/'; OK = {'bnr.ro', 'www.bnr.ro'}
S = requests.Session(); S.headers['User-Agent'] = UA
step = os.environ.get('STEP', 'pages'); T0 = time.time(); no = 0; bad = {}; index = {}; D = {'ro': {}, 'en': {}, 'coins': {}}
os.makedirs('ro_src/img', exist_ok=True)
rp = RobotFileParser(); r = S.get(B + 'robots.txt', timeout=(10, 30)); rp.parse(r.text.splitlines() if r.status_code == 200 else [])
open('ro_src/robots.txt', 'w').write(f'{r.status_code}\n{r.text}')
pause = min(10, max(1.0, float(rp.crawl_delay(UA) or 0))); print('robots', r.status_code, 'пауза', pause, flush=True)
def finish():
    if D['coins']: gzip.open('ro_src/pages.json.gz', 'wb').write(json.dumps(D, ensure_ascii=False).encode())
    json.dump({'files': index, 'bad': bad}, open('ro_src/index.json', 'w'), ensure_ascii=False, indent=0)
    print('готово', len(D['coins']) or len(index), 'не взято', len(bad), round(time.time() - T0), 'с', flush=True)
def req(u, data=None):
    global no
    if urlsplit(u).hostname not in OK: raise RuntimeError('чужой сайт')
    if not rp.can_fetch(UA, u): raise RuntimeError('robots.txt не разрешает')
    r = S.post(u, data=data, headers={'X-Requested-With': 'XMLHttpRequest'}, timeout=(10, 90)) if data else S.get(u, timeout=(10, 60))
    time.sleep(pause)
    if r.status_code == 403: no += 1; print('  403', u, flush=True)
    if r.status_code in (401, 429) or no >= 2: print('отказ', r.status_code, u, flush=True); finish(); sys.exit(0)
    if r.status_code == 200: no = 0
    if r.status_code != 200: raise RuntimeError(f'HTTP {r.status_code}')
    if urlsplit(r.url).hostname not in OK: raise RuntimeError('переадресация на чужой сайт')
    return r
def safe(k, f):
    try: return f()
    except RuntimeError as e: bad[k] = str(e)
    except Exception as e: bad[k] = f'{type(e).__name__} {str(e)[:90]}'
    print('  !', k, bad[k], flush=True)
def coin(s):
    t = req(B + quote(s)).text; e = re.search(r'href="(en/\d+-[^"]+)"', t); ti = re.search(r'<title>([^<]*)', t)
    c = {'title': ti[1] if ti else '', 'en': e[1] if e else '', 'b': []}
    for bid in re.findall(r'class="block-wrapper" id="(\d+)"', t): c['b'].append(req(B + '/blocks', {'bid': bid, 'currentSlug': s, 'cat_id': ''}).text)
    D['coins'][s] = c
if step == 'pages':
    def lists(l, slug):
        t = req(B + slug).text; ids = re.findall(r'class="block-wrapper" id="(\d+)"', t); tail = slug.split('/')[-1]; print(l, 'блоки', ids, flush=True)
        for bid in ids:
            x = req(B + '/blocks', {'bid': bid, 'currentSlug': tail, 'cat_id': ''}).text; D[l][bid + '-1'] = x
            m = re.search(r'data-total-pages=\\?"(\d+)', x)
            for p in range(2, int(m[1]) + 1 if m else 0):
                y = safe(f'{l} {p}', lambda: req(B + 'getpaginare', {'bid': bid, 'pagina': p}).text)
                if y: D[l][f'{bid}-{p}'] = y
    safe('ro', lambda: lists('ro', '2271-monede-si-medalii')); safe('en', lambda: lists('en', 'en/2472-coins-and-medals'))
    L = []
    for x in D['ro'].values():
        for h in re.findall(r'href=\\"\\?/?([^"\\]*?\d{4,}-[^"\\]*)\\"', x):
            if h not in L: L.append(h)
    print('страниц монет', len(L), flush=True)
    for n, s in enumerate(L[:450]):
        safe(s, lambda: coin(s))
        if n % 50 == 0: print(n, round(time.time() - T0), 'с', flush=True)
        if time.time() - T0 > 4000: bad['время'] = f'остановка на {n}'; break
else:
    from PIL import Image
    U = json.load(open('tools/hi/ro_images.json'))
    for s in json.load(open('tools/hi/ro_pages.json')):   # первая страница списка, пропущенная в прошлый раз
        safe(s, lambda: coin(s))
    for c in D['coins'].values():
        for b in c['b']:
            U += ['https://www.bnr.ro' + i for i in re.findall(r'<img[^>]+src="(/uploads/[^"]+)"', b) if 'https://www.bnr.ro' + i not in U]
    print('снимков', len(U), flush=True)
    for u in U:
        if time.time() - T0 > 4000: bad['время'] = 'остановка'; break
        try:
            r = req(quote(u, safe=":/%?=&()',+@!~*;")); k = hashlib.sha1(u.encode()).hexdigest()[:12]
            im = Image.open(io.BytesIO(r.content)); im.load(); w, h = im.size; m = im.mode
            im = im.convert('RGBA' if m in ('RGBA', 'LA', 'P', 'PA') else 'RGB')
            if max(im.size) > 1600: im.thumbnail((1600, 1600), Image.LANCZOS)
            im.save(f'ro_src/img/{k}.webp', 'WEBP', quality=90, method=4); index[u] = [k, w, h, m]
        except Exception as e: bad[u] = f'{type(e).__name__} {str(e)[:90]}'; print('  !', u, bad[u], flush=True)
finish()
