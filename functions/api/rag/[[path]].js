// Proxies /api/rag/<path> to your FastAPI backend (BACKEND_URL). The service key stays on the server.
const ALLOWED = new Set(['ask', 'bms', 'feedback']);
const json = (o, s) => new Response(JSON.stringify(o), { status: s, headers: { 'content-type': 'application/json' } });
export async function onRequestPost({ request, env, params }) {
  if (!env.BACKEND_URL) return json({ error: 'Knowledge base not configured (BACKEND_URL missing)' }, 503);
  const origin = request.headers.get('origin');
  if (origin && new URL(origin).host !== new URL(request.url).host) return json({ error: 'Forbidden origin' }, 403);
  const path = [].concat(params.path || []).join('/');
  if (!ALLOWED.has(path)) return json({ error: 'Not found' }, 404);
  const body = await request.text();
  if (body.length > 5_000_000) return json({ error: 'Payload too large' }, 413);
  try {
    const r = await fetch(env.BACKEND_URL.replace(/\/$/, '') + '/api/' + path, {
      method: 'POST', body, signal: AbortSignal.timeout(55000),
      headers: { 'content-type': 'application/json', 'x-api-key': env.BACKEND_API_KEY || '', 'cf-connecting-ip': request.headers.get('cf-connecting-ip') || '' },
    });
    return new Response(r.body, { status: r.status, headers: { 'content-type': r.headers.get('content-type') || 'application/json' } });
  } catch { return json({ error: 'Backend unreachable' }, 502); }
}

// GET /api/rag/media/<pages|photos|audio>/<file>  streams evidence images and call audio (range requests supported)
export async function onRequestGet({ request, env, params }) {
  if (!env.BACKEND_URL) return json({ error: 'Knowledge base not configured' }, 503);
  const parts = [].concat(params.path || []);
  if (parts.length !== 3 || parts[0] !== 'media' || !['pages', 'photos', 'audio'].includes(parts[1]) || !/^[\w.-]+$/.test(parts[2]) || parts[2].startsWith('.')) return json({ error: 'Not found' }, 404);
  const headers = {};
  const range = request.headers.get('range');
  if (range) headers.range = range;
  try {
    const r = await fetch(`${env.BACKEND_URL.replace(/\/$/, '')}/media/${parts[1]}/${parts[2]}`, { headers, signal: AbortSignal.timeout(30000) });
    const h = new Headers();
    for (const k of ['content-type', 'content-length', 'content-range', 'accept-ranges']) { const v = r.headers.get(k); if (v) h.set(k, v); }
    h.set('cache-control', 'private, max-age=300');
    return new Response(r.body, { status: r.status, headers: h });
  } catch { return json({ error: 'Backend unreachable' }, 502); }
}
