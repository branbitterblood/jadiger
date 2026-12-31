// Фото монет в R2 (бакет jadiger-img, публичный адрес img.jadiger.com).
// Загрузка без ключей: GitHub Actions присылает файлы, а сайт пишет в R2 только те, чей SHA-256
// совпадает с шардом манифеста (img/m/N.json) в публичном репозитории на указанном коммите.
// Коммит принимается, только если он стоял на вершине ветки main: по адресу репозитория GitHub отдаёт
// и коммиты из чужих форков, поэтому одного SHA мало.
// Хранилищ два: r=1 — основной репозиторий, r=2 — фото новых стран (монеты с id от min).
const REPOS = {
  1: { repo: 'branbitterblood/jadiger', min: 0 },
  2: { repo: 'branbitterblood/jadiger-img', min: 11093 },
};
const PATH_RE = /^(i\/[tfhn]\/\d+[ab]\.webp|og\/\d+\.jpg)$/;
const json = (d, s = 200) => new Response(JSON.stringify(d), { status: s, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' } });
const hex = buf => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');

const ensure = env => env.DB.batch([
  env.DB.prepare('CREATE TABLE IF NOT EXISTS img_sync (path TEXT PRIMARY KEY, h TEXT NOT NULL)'),
  env.DB.prepare('CREATE TABLE IF NOT EXISTS img_sha (repo TEXT NOT NULL, sha TEXT NOT NULL, at INTEGER NOT NULL, PRIMARY KEY (repo, sha))'),
]);

/* Вершина main: список веток, который GitHub отдаёт для git fetch; запасной путь — API. */
async function mainHead(repo) {
  const ua = { 'user-agent': 'jadiger.com' };
  try {
    const r = await fetch(`https://github.com/${repo}.git/info/refs?service=git-upload-pack`, { headers: ua, cf: { cacheTtl: 0 } });
    if (r.ok) { const m = /([0-9a-f]{40}) refs\/heads\/main\n/.exec(await r.text()); if (m) return m[1]; }
  } catch (e) { /* пробуем API */ }
  try {
    const r = await fetch(`https://api.github.com/repos/${repo}/commits/main`, { headers: { ...ua, accept: 'application/vnd.github.sha' }, cf: { cacheTtl: 0 } });
    if (r.ok) { const t = (await r.text()).trim(); if (/^[0-9a-f]{40}$/.test(t)) return t; }
  } catch (e) { /* ниже вернём null */ }
  return null;
}
/* Коммит, однажды увиденный на вершине main, запоминаем: пока идёт заливка, ветка может уйти вперёд. */
async function trusted(env, repo, sha) {
  if (await env.DB.prepare('SELECT 1 AS ok FROM img_sha WHERE repo = ?1 AND sha = ?2').bind(repo, sha).first()) return 'ok';
  const head = await mainHead(repo);
  if (!head) return 'no_refs';
  if (head !== sha) return 'not_main';
  await env.DB.prepare('INSERT OR IGNORE INTO img_sha (repo, sha, at) VALUES (?1, ?2, ?3)').bind(repo, sha, Math.floor(Date.now() / 1000)).run();
  return 'ok';
}

export async function imgRoutes(ctx, path, m) {
  if (path !== 'img/state' && path !== 'img/pin' && path !== 'img/put') return null;
  const { env, request } = ctx;
  if (!env.IMG) return json({ error: 'no_bucket' }, 503);
  await ensure(env);
  if (path === 'img/state' && m === 'GET') {
    const rows = (await env.DB.prepare('SELECT path, h FROM img_sync').all()).results;
    return json(Object.fromEntries(rows.map(r => [r.path, r.h])));
  }
  // img/pin — запомнить коммит сразу после отправки, пока он на вершине main; img/put — залить файлы
  if ((path === 'img/pin' || path === 'img/put') && m === 'POST') {
    const q = new URL(request.url).searchParams, src = Object.hasOwn(REPOS, q.get('r') || '1') ? REPOS[q.get('r') || '1'] : null;
    if (!src) return json({ error: 'bad_repo' }, 400);
    const sha = q.get('sha') || '';
    if (!/^[0-9a-f]{40}$/.test(sha)) return json({ error: 'bad_sha' }, 400);
    const t = await trusted(env, src.repo, sha);
    if (t !== 'ok') return json({ error: t }, t === 'no_refs' ? 503 : 403);
    if (path === 'img/pin') return json({ ok: true });
    const shard = q.get('m') || '';
    if (!/^\d{1,4}$/.test(shard)) return json({ error: 'bad_shard' }, 400);
    const mr = await fetch(`https://raw.githubusercontent.com/${src.repo}/${sha}/img/m/${shard}.json`, { cf: { cacheTtl: 86400 } });
    if (!mr.ok) return json({ error: 'no_manifest', status: mr.status }, 400);
    const man = await mr.json();   // шард манифеста: файлы монет с id от shard*100 до shard*100+99
    const form = await request.formData();
    const done = [], bad = [], stmts = [];
    for (const [p, file] of form.entries()) {
      if (!PATH_RE.test(p) || typeof file === 'string' || !Object.hasOwn(man, p) || +/(\d+)[ab]?\.\w+$/.exec(p)[1] < src.min) { bad.push(p); continue; }
      const buf = await file.arrayBuffer();
      const h = hex(await crypto.subtle.digest('SHA-256', buf)).slice(0, 20);
      if (h !== man[p]) { bad.push(p); continue; }
      const og = p.startsWith('og/');
      await env.IMG.put(p, buf, { httpMetadata: { contentType: og ? 'image/jpeg' : 'image/webp', cacheControl: og ? 'public, max-age=86400' : 'public, max-age=31536000, immutable' } });
      stmts.push(env.DB.prepare('INSERT INTO img_sync (path, h) VALUES (?1, ?2) ON CONFLICT(path) DO UPDATE SET h = ?2').bind(p, h));
      done.push(p);
    }
    if (stmts.length) await env.DB.batch(stmts);
    return json({ ok: true, done: done.length, bad });
  }
  return null;
}
