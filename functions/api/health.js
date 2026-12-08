export function onRequestGet({ env }) {
  const providers = [['gemini', 'GEMINI_API_KEY'], ['groq', 'GROQ_API_KEY'], ['cloudflare', 'AI'], ['anthropic', 'ANTHROPIC_API_KEY']].filter(([, k]) => env[k]).map(([n]) => n);
  return new Response(JSON.stringify({ ok: true, providers }), { headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });
}
