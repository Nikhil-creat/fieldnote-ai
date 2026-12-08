import test from 'node:test';
import assert from 'node:assert/strict';
import { onRequestGet, onRequestPost } from '../functions/api/rag/[[path]].js';
const env = { BACKEND_URL: 'https://be.example/', BACKEND_API_KEY: 'k' };

test('media proxy forwards range and blocks other paths', async () => {
  let seen;
  globalThis.fetch = async (url, init) => { seen = { url, init }; return new Response('abc', { status: 206, headers: { 'content-type': 'audio/mpeg', 'content-range': 'bytes 0-2/10' } }); };
  const ok = await onRequestGet({ request: new Request('http://x/api/rag/media/audio/call.mp3', { headers: { range: 'bytes=0-2' } }), env, params: { path: ['media', 'audio', 'call.mp3'] } });
  assert.equal(ok.status, 206); assert.equal(seen.url, 'https://be.example/media/audio/call.mp3'); assert.equal(seen.init.headers.range, 'bytes=0-2');
  for (const path of [['media', 'secrets', 'a.png'], ['media', 'pages', '..'], ['media', 'pages'], ['health']]) {
    assert.equal((await onRequestGet({ request: new Request('http://x/'), env, params: { path } })).status, 404);
  }
  assert.equal((await onRequestGet({ request: new Request('http://x/'), env: {}, params: { path: ['media', 'pages', 'a.png'] } })).status, 503);
});
test('ask proxy adds the service key and rejects unknown routes', async () => {
  let seen;
  globalThis.fetch = async (url, init) => { seen = { url, init }; return new Response('{"ok":true}'); };
  const r = await onRequestPost({ request: new Request('http://x/api/rag/ask', { method: 'POST', body: '{"query":"q"}' }), env, params: { path: ['ask'] } });
  assert.equal(r.status, 200); assert.equal(seen.url, 'https://be.example/api/ask'); assert.equal(seen.init.headers['x-api-key'], 'k');
  assert.equal((await onRequestPost({ request: new Request('http://x/', { method: 'POST', body: '{}' }), env, params: { path: ['ingest'] } })).status, 404);
});
