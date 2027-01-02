"""Разовая задача (03.01.2027): снимки памятных монет Чехословакии (26) и США 1892–1954 годов (51 выпуск) с Wikimedia Commons.
Берутся только файлы в общественном достоянии или со свободной лицензией, автор указывается.
STEP=pages: список файлов категорий с размерами и лицензиями → wc_src/list.json.gz; STEP=images: файлы из tools/hi/wc_images.json → wc_src/img/*.webp.
Один поток, пауза между запросами; при отказе (401/429 или два 403 подряд) останавливается."""
import gzip, hashlib, io, json, os, re, sys, time
import requests
UA = 'JadigerCatalogBot/1.0 (https://jadiger.com; coin catalog; one-off fetch)'
API = 'https://commons.wikimedia.org/w/api.php'
S = requests.Session(); S.headers['User-Agent'] = UA
step = os.environ.get('STEP', 'pages'); T0 = time.time(); no = 0; bad = {}; index = {}; F = {}; cats = {}
os.makedirs('wc_src/img', exist_ok=True)
def finish():
    if F: gzip.open('wc_src/list.json.gz', 'wb').write(json.dumps({'files': F, 'cats': cats}, ensure_ascii=False).encode())
    json.dump({'files': index, 'bad': bad}, open('wc_src/index.json', 'w'), ensure_ascii=False, indent=0)
    print('готово: файлов', len(F), 'снимков', len(index), 'не взято', len(bad), round(time.time() - T0), 'с', flush=True)
def req(u, **p):
    global no
    r = S.get(u, params=p or None, timeout=(10, 90)); time.sleep(1.0)
    if r.status_code == 403: no += 1
    if r.status_code in (401, 429) or no >= 2: print('отказ', r.status_code, u, flush=True); bad['отказ'] = f'{r.status_code} {u}'; finish(); sys.exit(0)
    if r.status_code == 200: no = 0
    if r.status_code != 200: raise RuntimeError(f'HTTP {r.status_code}')
    return r
def api(**p):
    out = []; c = {}; k = 0
    while True:
        j = req(API, action='query', format='json', formatversion=2, maxlag=5, **p, **c).json()
        if 'error' in j:
            k += 1; print('  api', j['error'].get('code'), flush=True)
            if k > 2: raise RuntimeError('api ' + str(j['error'].get('code')))
            time.sleep(20); continue
        out.append(j.get('query', {})); c = j.get('continue')
        if not c: return out
II = dict(prop='imageinfo', iiprop='url|size|mime|extmetadata', iiextmetadatafilter='LicenseShortName|Artist|Credit|ImageDescription|UsageTerms|Permission')
def keep(qs, tag):
    for q in qs:
        for p in q.get('pages', []):
            i = (p.get('imageinfo') or [{}])[0]
            if not i.get('url'): continue
            F.setdefault(p['title'], {'url': i['url'], 'w': i['width'], 'h': i['height'], 'mime': i['mime'], 'cat': [],
                'm': {k: re.sub(r'<[^>]+>', ' ', str(v.get('value', '')))[:300] for k, v in i.get('extmetadata', {}).items()}})['cat'].append(tag)
if step == 'pages':
    todo = ['Category:Early United States commemorative coins', 'Category:Commemorative coins of Czechoslovakia', 'Category:Silver coins of Czechoslovakia', 'Category:Coins of Czechoslovakia']; seen = set()
    for q in api(generator='search', gsrnamespace=6, gsrlimit=50, gsrsearch='intitle:"Kcs Ag"', **II): keep([q], 'поиск Kcs Ag')
    while todo and len(seen) < 150:
        c = todo.pop(0)
        if c in seen: continue
        seen.add(c); n = len(F)
        keep(api(generator='categorymembers', gcmtitle=c, gcmtype='file', gcmlimit=100, **II), c)
        sub = [x['title'] for q in api(list='categorymembers', cmtitle=c, cmtype='subcat', cmlimit=200) for x in q.get('categorymembers', [])]
        cats[c] = sub; print(f'  {len(F) - n:4d} {c} → {len(sub)}', flush=True)
        todo += sub
else:
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = 400_000_000
    N = json.load(open('tools/hi/wc_images.json')); U = list(N.values()); print('снимков', len(U), flush=True); W = {}
    for i in range(0, len(N), 25):   # описания и лицензии выбранных файлов
        for q in api(titles='|'.join('File:' + t for t in list(N)[i:i + 25]), prop='revisions', rvprop='content', rvslots='main'):
            for p in q.get('pages', []):
                if p.get('revisions'): W[p['title'][5:]] = p['revisions'][0]['slots']['main']['content']
    json.dump(W, open('wc_src/text.json', 'w'), ensure_ascii=False, indent=0); print('описаний', len(W), flush=True)
    for u in U:
        if not u.startswith('https://upload.wikimedia.org/'): bad[u] = 'чужой сайт'; continue
        if time.time() - T0 > 4000: bad['время'] = 'остановка'; break
        try:
            im = Image.open(io.BytesIO(req(u).content)); im.load(); w, h = im.size; m = im.mode; k = hashlib.sha1(u.encode()).hexdigest()[:12]
            im = im.convert('RGBA' if m in ('RGBA', 'LA', 'P', 'PA') else 'RGB')
            q = 3200 if w > 1.6 * h else 1600   # обе стороны на одном снимке
            if max(im.size) > q: im.thumbnail((q, q), Image.LANCZOS)
            im.save(f'wc_src/img/{k}.webp', 'WEBP', quality=92, method=4); index[u] = [k, w, h, m]
        except Exception as e: bad[u] = f'{type(e).__name__} {str(e)[:90]}'; print('  !', u, bad[u], flush=True)
finish()
