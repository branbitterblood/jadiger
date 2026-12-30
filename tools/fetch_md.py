"""Разовая задача (30.12.2026): памятные монеты Молдовы с сайта Нацбанка (bnm.md, условия сайта: воспроизведение с указанием источника).
step=pages: списки и страницы монет → md_src/html/*.html.gz; step=images: снимки из tools/hi/md_images.json → md_src/img/*.webp.
Один поток, пауза между запросами; robots.txt соблюдается; при отказе (401/403/429) останавливается."""
import gzip, hashlib, io, json, os, re, sys, time
from urllib.parse import urljoin, urlsplit, quote
from urllib.robotparser import RobotFileParser
import requests
UA = 'JadigerCatalogBot/1.0 (https://jadiger.com; coin catalog; one-off fetch)'
S = requests.Session(); S.headers['User-Agent'] = UA
OK = {'bnm.md', 'www.bnm.md'}
step = os.environ.get('STEP', 'pages'); T0 = time.time(); no = 0; bad = {}; index = {}
os.makedirs('md_src/html', exist_ok=True); os.makedirs('md_src/img', exist_ok=True)
rp = RobotFileParser(); r = S.get('https://www.bnm.md/robots.txt', timeout=(10, 30)); rp.parse(r.text.splitlines() if r.status_code == 200 else [])
open('md_src/robots.txt', 'w').write(f'{r.status_code}\n{r.text}')
pause = max(1.0, float(rp.crawl_delay(UA) or 0)); print('robots', r.status_code, 'пауза', pause, flush=True)
if pause > 6: pause = min(pause, 10)
def get(u):
    u = re.sub(r'^http://', 'https://', u); u = re.sub(r'^https://bnm\.md', 'https://www.bnm.md', u)
    if urlsplit(u).hostname not in OK: raise RuntimeError('чужой сайт')
    if not rp.can_fetch(UA, u): raise RuntimeError('robots.txt не разрешает')
    r = S.get(u, timeout=(10, 40))
    time.sleep(pause)
    global no
    if r.status_code == 403: no += 1; print('  403', u, flush=True)   # отдельный закрытый файл пропускаем, два отказа подряд — останавливаемся
    if r.status_code in (401, 429) or no >= 2: print('отказ', r.status_code, u, flush=True); finish(); sys.exit(0)
    if r.status_code == 200: no = 0
    if r.status_code != 200: raise RuntimeError(f'HTTP {r.status_code}')
    if urlsplit(r.url).hostname not in OK: raise RuntimeError('переадресация на чужой сайт')
    return r
def finish(): json.dump({'files': index, 'bad': bad}, open('md_src/index.json', 'w'), ensure_ascii=False, indent=0); print('готово', len(index), 'не взято', len(bad), round(time.time() - T0), 'с', flush=True)
def page(u, name=None):
    try:
        r = get(u); k = name or hashlib.sha1(u.encode()).hexdigest()[:12]
        gzip.open(f'md_src/html/{k}.html.gz', 'wb').write(r.content); index[u] = [k, r.url]; return r.text
    except RuntimeError as e: bad[u] = str(e)
    except Exception as e: bad[u] = f'{type(e).__name__} {str(e)[:90]}'
    print('  !', u, bad[u], flush=True); return ''
if step == 'pages':
    ro = page('https://www.bnm.md/ro/content/lista-monedelor-comemorative-si-jubiliare-grupate-ordine-cronologica', 'list_ro')
    page('https://www.bnm.md/ro/content/lista-monedelor-comemorative-si-jubiliare-grupate-dupa-serii', 'series_ro')
    page('https://www.bnm.md/en/content/commemorative-coins-grouped-chronological-order', 'list_en')
    page('https://www.bnm.md/en/content/commemorative-coins-grouped-series', 'series_en')
    # тело списка: от заголовка списка до подвала
    i = ro.find('Lista monedelor comemorative'); i = ro.rfind('<h1', 0, i) if ro.rfind('<h1', 0, i) > 0 else i
    body = ro[ro.rfind('grupate în ordine cronologic'):] if ro.count('grupate în ordine cronologic') else ro[i:]
    links = []
    for h in re.findall(r'<a[^>]+href="([^"#]+)"', body):
        u = urljoin('https://www.bnm.md/ro/', h.replace('&amp;', '&'))
        if urlsplit(u).hostname in OK and re.search(r'/ro/(content|node)/', u) and u not in links: links.append(u)
    print('ссылок', len(links), flush=True)
    for u in links[:330]: page(u)
else:
    from PIL import Image
    pause = max(pause, 1.3)
    for u in json.load(open('tools/hi/md_images.json')):
        try:
            r = get(quote(u, safe=":/%?=&()',+@!~*;")); k = hashlib.sha1(u.encode()).hexdigest()[:12]
            im = Image.open(io.BytesIO(r.content)); im.load(); w, h = im.size; m = im.mode
            im = im.convert('RGBA' if m in ('RGBA', 'LA', 'P', 'PA') else 'RGB')
            if max(im.size) > 1600: im.thumbnail((1600, 1600), Image.LANCZOS)
            im.save(f'md_src/img/{k}.webp', 'WEBP', quality=90, method=4); index[u] = [k, w, h, m]
        except Exception as e: bad[u] = f'{type(e).__name__} {str(e)[:90]}'; print('  !', u, bad[u], flush=True)
finish()
