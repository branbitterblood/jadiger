"""Разовая задача (31.12.2026): снимки 96 памятных монет США (четвертаки штатов и территорий, президентские доллары) с Wikimedia Commons.
Снимки Монетного двора США, подпись «United States Mint image».
STEP=pages: список файлов категорий с размерами и лицензиями → us_src/list.json.gz; STEP=images: файлы из tools/hi/us_images.json → us_src/img/*.webp.
Один поток, пауза между запросами; при отказе (401/429 или два 403 подряд) останавливается."""
import gzip, hashlib, io, json, os, re, sys, time
import requests
UA = 'JadigerCatalogBot/1.0 (https://jadiger.com; coin catalog; one-off fetch)'
API = 'https://commons.wikimedia.org/w/api.php'
S = requests.Session(); S.headers['User-Agent'] = UA
step = os.environ.get('STEP', 'pages'); T0 = time.time(); no = 0; bad = {}; index = {}; F = {}; cats = {}
os.makedirs('us_src/img', exist_ok=True)
def finish():
    if F: gzip.open('us_src/list.json.gz', 'wb').write(json.dumps({'files': F, 'cats': cats}, ensure_ascii=False).encode())
    json.dump({'files': index, 'bad': bad}, open('us_src/index.json', 'w'), ensure_ascii=False, indent=0)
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
    todo = ['Category:50 State Quarters', 'Category:2009 United States quarters']
    for pre in ['Presidential dollar', 'Presidential $1', 'Presidential Dollar', 'Presidential coins', 'District of Columbia and U', 'D.C. and U.S. Terr', '50 State quarter', '2009 United States']:
        for q in api(list='allcategories', acprefix=pre, aclimit=100): todo += ['Category:' + x['category'] for x in q.get('allcategories', [])]
    for q in api(titles='File:Andrew Jackson Presidential $1 Coin obverse.jpg|File:Presidential dollar coin reverse.png|File:Bush unc.jpg|File:Ronald Reagan Presidential $1 Coin.jpg|File:Nevada quarter, reverse side, 2006.jpg', prop='categories', cllimit=100):
        for x in q.get('pages', []): todo += [c['title'] for c in x.get('categories', []) if re.search(r'quarter|presidential|dollar coin', c['title'], re.I)]
    todo = list(dict.fromkeys(todo))[:120]
    print('категории', todo, flush=True); seen = set()
    while todo and len(seen) < 130:
        c = todo.pop(0)
        if c in seen: continue
        seen.add(c); n = len(F)
        keep(api(generator='categorymembers', gcmtitle=c, gcmtype='file', gcmlimit=100, **II), c)
        sub = [x['title'] for q in api(list='categorymembers', cmtitle=c, cmtype='subcat', cmlimit=100) for x in q.get('categorymembers', [])]
        cats[c] = sub; print(f'  {len(F) - n:4d} {c} → {len(sub)}', flush=True)
        todo += [x for x in sub if re.search(r'quarter|presidential', x, re.I)]
    for w in ['50 State Quarters', 'Presidential dollar coins']:
        try: keep(api(titles=w, generator='images', gimlimit=100, **II), 'статья ' + w)
        except RuntimeError as e: print('  !', w, e, flush=True)
else:
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = 400_000_000
    U = json.load(open('tools/hi/us_images.json')); print('снимков', len(U), flush=True)
    # чего не хватает: есть ли такие файлы на Commons, а если удалены — с какой причиной
    M = ['2006 CO Proof', '2006 SD Proof', '2006 NE Proof', '2007 ID Proof', '2007 MT Proof Rev', 'Andrew Jackson Presidential $1 Coin obverse', 'Franklin Pierce $1 Presidential Coin obverse sketch', 'James K. Polk Presidential $1 Coin obverse', 'James Madison Presidential $1 Coin obverse', 'John Adams Presidential $1 Coin obverse', 'Martin Van Buren Presidential $1 Coin obverse', 'Ronald Reagan Presidential $1 Coin', 'Bush unc', '27 William Howard Taft 2000', 'Colorado quarter, reverse side, 2006', 'South Dakota quarter, reverse side, 2006', 'Idaho quarter, reverse side, 2007', 'Montana quarter, reverse side, 2007']
    T = ['File:' + m + e for m in M for e in ('.png', '.jpg')]; logs = {}
    try: keep(api(titles='|'.join(T), **II), 'недостающие')
    except RuntimeError as e: print('  !', e, flush=True)
    for t in T:
        if t in F: continue
        try: logs[t] = [[x.get('timestamp'), x.get('action'), x.get('comment')] for q in api(list='logevents', letype='delete', letitle=t, lelimit=3) for x in q.get('logevents', [])]
        except RuntimeError as e: logs[t] = str(e)
    json.dump(logs, open('us_src/logs.json', 'w'), ensure_ascii=False, indent=0)
    U += [f['url'] for f in F.values() if f['mime'].startswith('image/')]
    for u in U:
        if not u.startswith('https://upload.wikimedia.org/'): bad[u] = 'чужой сайт'; continue
        if time.time() - T0 > 4000: bad['время'] = 'остановка'; break
        try:
            im = Image.open(io.BytesIO(req(u).content)); im.load(); w, h = im.size; m = im.mode; k = hashlib.sha1(u.encode()).hexdigest()[:12]
            im = im.convert('RGBA' if m in ('RGBA', 'LA', 'P', 'PA') else 'RGB')
            if max(im.size) > 1600: im.thumbnail((1600, 1600), Image.LANCZOS)
            im.save(f'us_src/img/{k}.webp', 'WEBP', quality=92, method=4); index[u] = [k, w, h, m]
        except Exception as e: bad[u] = f'{type(e).__name__} {str(e)[:90]}'; print('  !', u, bad[u], flush=True)
finish()
