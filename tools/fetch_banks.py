"""Разовая задача (30.12.2026): официальные снимки новых монет 2025–2026 годов с сайтов центробанков-эмитентов.
Читает tools/hi/banks.json, кладёт bank_src/<хэш>.webp (до 1600 px; PDF — как есть) и bank_src/index.json.
Каждый адрес — один запрос, с паузой. Если сайт отказывает (401/403/429), остальные его адреса не запрашиваются."""
import hashlib, io, json, os, time
from urllib.parse import urlsplit
import requests
from PIL import Image, ImageCms
HOSTS = {'bank.gov.ua', 'www.nbrb.by', 'www.erdenesiinsan.mn', 'www.ecb.europa.eu', 'www.cbr.ru', 'nationalbank.kz', 'moneymuseum.nbg.gov.ge', 'uploads.cbar.az', 'www.cbpmr.net',
         'cdn.emonetas.lv', 'mint.bankofgreece.gr', 'nbp.pl', 'www.collectorcoins.ie', 'www.mnb.hu', 'nbt.tj', 'www.cba.am', 'www.hnb.hr', 'www.centralbank.ie'}
S = requests.Session(); S.headers['User-Agent'] = 'JadigerCatalogBot/1.0 (https://jadiger.com; coin catalog; one-off fetch)'
urls = [u for u in json.load(open('tools/hi/banks.json')) if u.startswith('https://') and urlsplit(u).hostname in HOSTS]
os.makedirs('bank_src', exist_ok=True); index, bad, stop = {}, {}, set()
for n, u in enumerate(urls):
    h = urlsplit(u).hostname
    if h in stop: bad[u] = 'сайт отказал'; continue
    try:
        r = S.get(u, timeout=(15, 60), allow_redirects=False)
        if r.status_code in (401, 403, 429): stop.add(h)
        if r.status_code != 200: raise RuntimeError(f'HTTP {r.status_code}')
        k = hashlib.sha1(u.encode()).hexdigest()[:12]
        if r.content[:4] == b'%PDF': open(f'bank_src/{k}.pdf', 'wb').write(r.content); index[u] = [k + '.pdf', 0, 0]
        else:
            im = Image.open(io.BytesIO(r.content)); im.load(); w, hh = im.size; m = im.mode
            if m == 'CMYK':
                icc = im.info.get('icc_profile')
                if icc: im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile('sRGB'), renderingIntent=1, outputMode='RGB', flags=0x2000)
            im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P', 'PA') else 'RGB')
            if max(im.size) > 1600: im.thumbnail((1600, 1600), Image.LANCZOS)
            im.save(f'bank_src/{k}.webp', 'WEBP', quality=93, method=4); index[u] = [k + '.webp', w, hh, m]
    except Exception as e: bad[u] = f'{type(e).__name__} {str(e)[:90]}'; print('  !', u[:110], bad[u], flush=True)
    time.sleep(1.0)
json.dump({'files': index, 'bad': bad}, open('bank_src/index.json', 'w'), ensure_ascii=False)
print('готово', len(index), 'не взято', len(bad), 'отказали', sorted(stop))
