"""Разовая задача: крупные исходники фото с Wikimedia Commons и с сайта Минфина Японии для текстур 1024 px.
Читает tools/hi/commons_titles.json (имена файлов) и tools/hi/urls.json (адреса на www.mof.go.jp), кладёт hi_src/<хэш>.webp (до 1200 px) и hi_src/index.json.
Запросы идут по одному, с паузой; при 429/503 — ждём столько, сколько просит сервер."""
import hashlib, io, json, os, sys, time
import requests
from PIL import Image, ImageCms
API = 'https://commons.wikimedia.org/w/api.php'
S = requests.Session(); S.headers['User-Agent'] = 'JadigerCatalogBot/1.0 (https://jadiger.com; coin catalog; one-off hi-res fetch)'
titles = json.load(open('tools/hi/commons_titles.json')); os.makedirs('hi_src', exist_ok=True)
MAXN = int(os.environ.get('HI_MAX') or 0) or len(titles)
def get(url, **kw):
    for k in range(6):
        r = S.get(url, timeout=60, **kw)
        if r.status_code in (429, 503): time.sleep(min(120, int(r.headers.get('retry-after') or 0) or 10 * (k + 1))); continue
        r.raise_for_status(); return r
    raise RuntimeError('too many retries: ' + url[:80])
index, bad = {}, []
for i in range(0, min(MAXN, len(titles)), 20):
    part = titles[i:i + 20]
    try:   # POST: длинные кириллические имена не помещаются в адрес запроса
        r = S.post(API, data={'action': 'query', 'format': 'json', 'prop': 'imageinfo', 'iiprop': 'url|size', 'iiurlwidth': 1200, 'titles': '|'.join('File:' + t for t in part)}, timeout=60)
        r.raise_for_status(); j = r.json()
    except Exception as e:
        bad += part; print('  ! batch', i, type(e).__name__, str(e)[:100], flush=True); time.sleep(10); continue
    norm = {n['to']: n['from'] for n in j['query'].get('normalized', [])}
    for p in j['query']['pages'].values():
        t = norm.get(p['title'], p['title'])[5:]; ii = (p.get('imageinfo') or [None])[0]
        if not ii: bad.append(t); continue
        url = ii['url'] if ii['width'] <= 1200 else ii.get('thumburl') or ii['url']
        try:
            im = None
            for k, u in enumerate((url, url, ii['url'], ii['url'])):   # миниатюра иногда отдаётся пустой — повтор, затем оригинал
                try: im = Image.open(io.BytesIO(get(u).content)); im.load(); break
                except Exception:
                    im = None; time.sleep(4 + 4 * k)
            if im is None: raise RuntimeError('not an image')
            im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')
            if max(im.size) > 1200: im.thumbnail((1200, 1200), Image.LANCZOS)
            name = hashlib.sha1(t.encode()).hexdigest()[:12] + '.webp'; im.save('hi_src/' + name, 'WEBP', quality=90, method=4)
            index[t] = [name, ii['width'], ii['height']]
        except Exception as e: bad.append(t); print('  !', t[:60], type(e).__name__, str(e)[:80], flush=True)
        time.sleep(1.0)
    print(min(i + 20, len(titles)), '/', len(titles), 'ok', len(index), 'bad', len(bad), flush=True)
urls = [u for u in json.load(open('tools/hi/urls.json')) if u.startswith('https://www.mof.go.jp/')] if os.path.exists('tools/hi/urls.json') else []
for n, u in enumerate(urls[:MAXN] if os.environ.get('HI_MAX') not in (None, '', '0') else urls):
    try:
        im = Image.open(io.BytesIO(get(u).content)); im.load(); w, h = im.size
        icc = im.info.get('icc_profile'); print(u.split('/')[-1], im.mode, w, h, 'профиль', len(icc or b''), flush=True)
        if im.mode == 'CMYK':   # печатный профиль: цвета переводятся по нему, а не напрямую
            open('hi_src/' + hashlib.sha1(u.encode()).hexdigest()[:12] + '.icc', 'wb').write(icc or b'')
            if icc: im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile('sRGB'), renderingIntent=1, outputMode='RGB', flags=0x2000)
        im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')
        if max(im.size) > 1200: im.thumbnail((1200, 1200), Image.LANCZOS)
        name = hashlib.sha1(u.encode()).hexdigest()[:12] + '.webp'; im.save('hi_src/' + name, 'WEBP', quality=92, method=4); index[u] = [name, w, h]
    except Exception as e: bad.append(u); print('  !', u[-60:], type(e).__name__, str(e)[:80], flush=True)
    time.sleep(1.0)
    if n % 20 == 19: print('mof', n + 1, '/', len(urls), 'ok', len(index), 'bad', len(bad), flush=True)
json.dump({'files': index, 'bad': bad}, open('hi_src/index.json', 'w'), ensure_ascii=False)
print('done', len(index), 'bad', len(bad))
