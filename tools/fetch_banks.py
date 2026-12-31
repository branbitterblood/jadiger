"""Разовая задача (30.12.2026): официальные снимки новых монет 2025–2026 годов с сайтов центробанков-эмитентов.
Читает tools/hi/banks.json, кладёт bank_src/<хэш>.webp (до 1600 px; PDF — как есть) и bank_src/index.json.
Каждый адрес — один запрос, с паузой. Сайты читаются параллельно, но каждый — последовательно; отказавший или молчащий сайт пропускается."""
import hashlib, io, json, os, re, time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
import requests
from PIL import Image, ImageCms
HOSTS = {'bank.gov.ua', 'www.nbrb.by', 'www.erdenesiinsan.mn', 'www.ecb.europa.eu', 'www.cbr.ru', 'nationalbank.kz', 'moneymuseum.nbg.gov.ge', 'uploads.cbar.az', 'www.cbpmr.net',
         'cdn.emonetas.lv', 'mint.bankofgreece.gr', 'nbp.pl', 'www.collectorcoins.ie', 'www.mnb.hu', 'nbt.tj', 'www.cba.am', 'www.hnb.hr', 'www.centralbank.ie', 'cbu.uz'}
S = requests.Session(); S.headers['User-Agent'] = 'JadigerCatalogBot/1.0 (https://jadiger.com; coin catalog; one-off fetch)'
urls = [u for u in json.load(open('tools/hi/banks.json')) if u.startswith('https://') and urlsplit(u).hostname in HOSTS]
os.makedirs('bank_src', exist_ok=True); index, bad = {}, {}
def one(u):
    r = S.get(u, timeout=(10, 25), allow_redirects=False)
    if r.status_code != 200: raise RuntimeError(f'HTTP {r.status_code}')
    k = hashlib.sha1(u.encode()).hexdigest()[:12]
    if r.content[:4] == b'%PDF': open(f'bank_src/{k}.pdf', 'wb').write(r.content); return [k + '.pdf', 0, 0]
    im = Image.open(io.BytesIO(r.content)); im.load(); w, h = im.size; m = im.mode
    if m == 'CMYK' and im.info.get('icc_profile'):
        im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(im.info['icc_profile'])), ImageCms.createProfile('sRGB'), renderingIntent=1, outputMode='RGB', flags=0x2000)
    im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P', 'PA') else 'RGB')
    if max(im.size) > 1600: im.thumbnail((1600, 1600), Image.LANCZOS)
    im.save(f'bank_src/{k}.webp', 'WEBP', quality=93, method=4); return [k + '.webp', w, h, m]
def host(h, us):   # один сайт — по одному запросу с паузой; после отказа или двух молчаний подряд сайт больше не трогаем
    mute = 0; t0 = time.time()
    for u in us:
        if mute >= 2 or time.time() - t0 > 900: bad[u] = 'пропущен: сайт не отвечает или отказал'; continue
        try: index[u] = one(u); mute = 0
        except Exception as e:
            t = f'{type(e).__name__} {str(e)[:90]}'; bad[u] = t; print('  !', u[:110], t, flush=True)
            mute = 9 if re.search(r'HTTP (401|403|429)', t) else mute + 1 if 'HTTP' not in t else mute
        time.sleep(1.0)
    print(h, 'взято', sum(u in index for u in us), 'из', len(us), round(time.time() - t0), 'с', flush=True)
by = {}
for u in urls: by.setdefault(urlsplit(u).hostname, []).append(u)
with ThreadPoolExecutor(len(by)) as ex: list(ex.map(lambda a: host(*a), by.items()))
json.dump({'files': index, 'bad': bad}, open('bank_src/index.json', 'w'), ensure_ascii=False)
print('готово', len(index), 'не взято', len(bad))
