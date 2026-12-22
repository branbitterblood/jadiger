// Запасной путь для автообновления: страница монеты и фото из магазина Нацбанка РК (kazcoins),
// когда он не отвечает серверам GitHub. Только чтение, только эти два вида адресов; ответ хранится в кэше час.
const SHOP = 'https://kazcoins.nationalbank.kz';
export async function onRequestGet({ params }) {
  const p = [].concat(params.path || []).join('/'); let url;
  const a = p.match(/^page\/(\d{1,5})$/), b = p.match(/^img\/(\d{1,5})\/([\w-]{8,80}\.(?:png|jpe?g|webp))$/i);
  if (a) url = `${SHOP}/ru/catalog/${a[1]}`;
  else if (b) url = `${SHOP}/_next/image?url=${encodeURIComponent(`https://api-kazcoins.nationalbank.kz/media/img/coin/${b[1]}/${b[2]}`)}&w=1920&q=75`;
  else return new Response('not found', { status: 404 });
  try {
    const r = await fetch(url, { headers: { 'user-agent': 'Mozilla/5.0 (Jadiger catalog updater; +https://jadiger.com)' }, signal: AbortSignal.timeout(20000), cf: { cacheTtl: 3600, cacheEverything: true } });
    const t = r.headers.get('content-type') || '';
    if (!r.ok || !(a ? /text\/html/ : /^image\//).test(t)) return new Response('upstream ' + r.status, { status: r.status === 404 ? 404 : 502 });
    return new Response(r.body, { headers: { 'content-type': a ? 'text/plain; charset=utf-8' : t, 'cache-control': 'public, max-age=3600', 'x-robots-tag': 'noindex', 'x-content-type-options': 'nosniff' } });
  } catch (e) { return new Response('upstream error', { status: 504 }); }
}
