const ROUTE = '/dsh-account-balance';

function toAmount(snapshot) {
  if (!snapshot) return { error: 'no snapshot' };
  if (snapshot.status !== 'ready') return { error: 'status=' + String(snapshot.status) };
  const wallets = Array.isArray(snapshot.value) ? snapshot.value : [];
  const pick = wallets.find((w) => w && w.balance !== undefined);
  if (!pick) return { error: 'no wallet', sample: JSON.stringify(snapshot).slice(0, 300) };
  const n = Number(pick.balance);
  if (!Number.isFinite(n)) return { error: 'bad number', raw: String(pick.balance) };
  const rawTier = pick.tier || snapshot.tier;
  const tier = rawTier === 'peak' || rawTier === 'idle' ? rawTier : undefined;
  return tier ? { amount: n, currency: pick.currency || 'CNY', tier } : { amount: n, currency: pick.currency || 'CNY' };
}

export const inject = ['webServer'];

export function apply(ctx) {
  let cache = { at: 0, data: null };
  const load = async () => {
    if (Date.now() - cache.at < 30000) return cache.data;
    const account = ctx.get('deepseekAccount', false);
    if (!account) return { error: 'no deepseekAccount service' };
    try {
      const snapshot = await account.getBalance({
        version: '0.2.0',
        locale: 'zh-CN',
        timezoneOffsetSeconds: -new Date().getTimezoneOffset() * 60,
      });
      const value = toAmount(snapshot);
      cache = { at: Date.now(), data: value };
      return value;
    } catch (err) {
      return { error: String((err && err.message) || err) };
    }
  };
  ctx.effect(() => ctx.webServer.register({
    kind: 'prefix',
    path: ROUTE,
    handler: async (req, res) => {
      const value = await load();
      res.setHeader('content-type', 'application/json; charset=utf-8');
      const ok = value && value.amount !== undefined;
      res.end(JSON.stringify(ok ? { ok: true, ...value } : { ok: false, ...value }));
    },
  }));
}
