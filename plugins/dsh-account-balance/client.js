window.__ModuleLoader__.load({
  id: 'dsh-account-balance',
  factory(require) {
    const React = require('react');
    const h = React.createElement;
    const ROUTE = '/dsh-account-balance';

    // DeepSeek 峰谷：北京时间 00:30–08:30 为谷时（优惠），其余峰时
    function priceTier() {
      const now = new Date();
      const minutes = (now.getUTCHours() * 60 + now.getUTCMinutes() + 8 * 60) % 1440;
      const offPeak = minutes >= 30 && minutes < 510;
      return offPeak ? 'idle' : 'peak';
    }

    function Balance() {
      const [text, setText] = React.useState('余额 …');
      const [tier, setTier] = React.useState(undefined);
      const [busy, setBusy] = React.useState(false);
      const load = React.useCallback(async () => {
        setBusy(true);
        try {
          const res = await fetch(ROUTE + '?t=' + Date.now(), { cache: 'no-store' });
          const data = await res.json();
          if (data && data.ok) {
            const symbol = data.currency === 'USD' ? '$' : '¥';
            setText('余额 ' + symbol + Number(data.amount).toFixed(2));
            let t = undefined;
            try {
              const ps = await fetch('/dsh-pet-7340/state', { cache: 'no-store' });
              if (ps.ok) {
                const pj = await ps.json();
                const raw = pj && pj.sections && pj.sections.balance && pj.sections.balance.data
                  && pj.sections.balance.data.data && pj.sections.balance.data.data.tier;
                if (raw === 'peak' || raw === 'idle') t = raw;
              }
            } catch (e) { /* ignore */ }
            setTier(t || priceTier());
          } else if (data && data.error) {
            setText('余额不可用：' + data.error);
          } else {
            setText('余额 —');
          }
        } catch (err) {
          setText('余额不可用：' + String(err && err.message ? err.message : err));
        } finally {
          setBusy(false);
        }
      }, []);
      React.useEffect(() => {
        let alive = true;
        let timer = null;
        const tick = async () => {
          if (!alive) return;
          await load();
          if (alive) timer = setTimeout(tick, 60000);
        };
        tick();
        return () => { alive = false; if (timer) clearTimeout(timer); };
      }, [load]);
      return h('div', {
        title: '点击刷新余额',
        onClick: () => { if (!busy) load(); },
        style: {
          fontSize: '12px',
          color: tier === 'peak' ? '#e53935' : (tier === 'idle' ? '#2e9e4f' : 'inherit'),
          opacity: busy ? 0.45 : 0.65,
          padding: '2px 6px',
          textAlign: 'right',
          userSelect: 'none',
          cursor: 'pointer',
          transition: 'opacity .15s',
        },
      }, text);
    }

    return {
      inject: ['slots'],
      apply(ctx) {
        ctx.slots.inject('conversation.composer.dock', () => ctx.slots.register({
          name: 'conversation.composer.dock', id: 'account-balance', order: 90,
        }, Balance));
      },
    };
  },
});
