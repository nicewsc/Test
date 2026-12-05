window.__ModuleLoader__.load({
  id: 'dsh-pet-watch',
  factory(require) {
    const React = require('react');
    const h = React.createElement;

    // The host half owns this endpoint, so the form does not depend on the
    // Plugins page handing a ConfigPageForm down through the slot.
    const ENDPOINT = '/dsh-pet-watch/config';

    // `tip` renders behind the "?" affordance; `hint` stays under the control
    // only when the value changes what the hint says (the cost estimate).
    // Anchor: 12s at 100% ≈ 5 fen/hour, so one call ≈ 0.000167 yuan.
    // Reasoning length dominates the variance, so the UI shows a range.
    const YUAN_PER_CALL = 0.000167;

    function estimateHour(config, memory, saved) {
      // An empty input box reads as 0 through Number(), which would silently
      // drop the estimate to a default. Fall back to the saved value instead,
      // so clearing a field while typing does not make the total jump.
      const pick = (key, min, def) => {
        const raw = config[key];
        const num =
          typeof raw === 'string' ? (raw.trim() === '' ? NaN : Number(raw)) : Number(raw);
        if (Number.isFinite(num) && num >= min) return num;
        const base = saved ? Number(saved[key]) : NaN;
        if (Number.isFinite(base) && base >= min) return base;
        return def;
      };

      const interval = pick('intervalSec', 1, 12);
      const chance = Math.min(100, pick('speakChance', 0, 45));
      const rounds = Math.max(0, pick('memoryRounds', 0, 5));
      const calls = (3600 / interval) * (chance / 100);
      const memoryTokens = (Number(memory) >= 0 ? Number(memory) : rounds) * 30;
      const fen =
        calls * YUAN_PER_CALL * 100 + (calls * memoryTokens * YUAN_PER_CALL * 100) / 790;
      return { calls, fen, memoryTokens };
    }

    function fmtFen(fen) {
      if (!Number.isFinite(fen) || fen <= 0) return '0 分';
      if (fen < 0.1) return '<0.1 分';
      if (fen < 10) return (Math.round(fen * 10) / 10).toFixed(1) + ' 分';
      return Math.round(fen) + ' 分';
    }

    const FIELDS = [
      {
        key: 'enable',
        label: '启用陪看',
        kind: 'boolean',
        tip: '总开关。关掉后不再截屏，也不会请求模型；勾回来会重新启动采样。',
      },
      {
        key: 'intervalSec',
        label: '采样间隔',
        kind: 'number',
        unit: '秒',
        min: 2,
        max: 600,
        step: 1,
        tip: '多久截一次屏。越小越跟得上剧情，也越费钱；下面会按当前值算出每小时大概花多少。常用 10–30 秒。',
        // Cost follows requests/hour: 12s ≈ 5 fen/hour is the anchor, so
        // fen/hour = 60 / seconds.
        hintOf: (value, config) => {
          const seconds = Number(value);
          if (!Number.isFinite(seconds) || seconds <= 0) return '';
          const est = estimateHour(
            Object.assign({}, config, { intervalSec: seconds }),
            config.memoryRounds,
            config,
          );
          return (
            '按当前设置约每小时 ' + fmtFen(est.fen) + '，约 ' + Math.round(est.calls) + ' 次调用'
            + '（含开口概率与记忆）。'
          );
        },
      },
      {
        key: 'animCooldownSec',
        label: '动作避让',
        kind: 'number',
        unit: '秒',
        min: 0,
        max: 600,
        step: 5,
        tipOf: (value) => {
          const seconds = Number(value);
          if (seconds === 0) {
            return '不避让：你点播动作时陪看照常投喂，但吐槽会立刻把那一段动作顶掉。';
          }
          const shown =
            Number.isFinite(seconds) && seconds > 0 ? seconds + ' 秒' : '这段时间';
          return (
            '你在 dsh-pet 里点播动作后，陪看暂停 ' +
            shown +
            ' 不打扰——否则吐槽会立刻把那一段动作顶掉。常用 20–40 秒；0 = 不避让。'
          );
        },
      },
      {
        key: 'speakChance',
        label: '开口概率',
        kind: 'range',
        unit: '%',
        min: 0,
        max: 100,
        step: 5,
        tip: '每个采样点有多大比例真的说话。没抽中的那轮直接跳过，不截屏也不调模型，所以调低还能省钱。常用 30–70；100 = 每次都说。',
      },
      {
        key: 'maxSilenceSec',
        label: '最长沉默',
        kind: 'number',
        unit: '秒',
        min: 0,
        max: 3600,
        step: 10,
        tip: '连续随机跳过时，最多沉默这么久就强制说一次，防止冷场。常用 45–120 秒；0 = 不限制。',
      },
      {
        key: 'sceneAnims',
        label: '场景动作',
        kind: 'boolean',
        tip: '识别到场景后，让桌宠顺手播一段对应的动作：玩游戏→「玩游戏气急败坏」、写代码→「写代码」、看视频→「悠闲哼歌」。觉得吵可以关掉。',
      },
      {
        key: 'gameAnims',
        label: '游戏时做动作',
        kind: 'boolean',
        tip: '只针对「玩游戏」这一种场景。关掉后打游戏时它只说话、不跳舞，看视频和写代码不受影响。',
      },
      {
        key: 'memoryRounds',
        label: '记忆句数',
        kind: 'number',
        unit: '句',
        min: 0,
        max: 20,
        step: 1,
        tip: '让桌宠记住最近说过的几句话，避免重复、或用不同说法讲同一件事。0 = 不记忆；每句约 30 token，5 句大约每小时多花 1 分钱。',
        hintOf: (value) => {
          const rounds = Number(value);
          if (!Number.isFinite(rounds) || rounds <= 0) return '不记忆：最省，但更容易说重复的话。';
          return rounds + ' 句约多带 ' + rounds * 30 + ' token/次，按当前频率约多 0.5–1 分/小时。';
        },
      },
      {
        key: 'petId',
        label: '目标桌宠',
        kind: 'text',
        tip: '把吐槽投给哪只宠物。填 dsh-pet 配置里 pets[].id 的值，默认 main。',
      },
      {
        key: 'persona',
        label: '风格提示词',
        kind: 'textarea',
        tip: '决定它怎么说话、说什么。留空则使用内置的「桌面小鲸鱼」人设；想让它更毒舌或更温柔，改这里。',
      },
      {
        key: 'maxSide',
        label: '截图长边',
        kind: 'number',
        unit: 'px',
        min: 480,
        max: 3840,
        step: 80,
        tip: '截图缩到长边多少像素再发给模型。越小越省 token，但太小时画面上的文字会看不清。常用 1024–1600。',
      },
      {
        key: 'model',
        label: '看图模型',
        kind: 'text',
        tip: '用哪个模型看图，必须支持图片输入。默认 deepseek-flash。',
      },
    ];

    const inputStyle = {
      width: '100%',
      boxSizing: 'border-box',
      padding: '6px 8px',
      borderRadius: 6,
      border: '1px solid rgba(128,128,128,0.35)',
      background: 'rgba(128,128,128,0.08)',
      color: 'inherit',
      font: 'inherit',
      fontSize: 13,
    };

    function Row(props) {
      const [tipOpen, setTipOpen] = React.useState(false);
      return h(
        'div',
        {
          style: {
            display: 'flex',
            alignItems: 'flex-start',
            gap: 16,
            padding: '12px 0',
            borderBottom: '1px solid rgba(128,128,128,0.15)',
            position: 'relative',
          },
        },
        h(
          'div',
          {
            style: {
              flex: '0 0 104px',
              fontSize: 13,
              lineHeight: '22px',
              opacity: 0.85,
              display: 'flex',
              alignItems: 'center',
              gap: 5,
            },
          },
          h('span', null, props.label),
          props.tip
            ? h(
                'span',
                {
                  onMouseEnter: () => setTipOpen(true),
                  onMouseLeave: () => setTipOpen(false),
                  style: {
                    width: 14,
                    height: 14,
                    minWidth: 14,
                    borderRadius: '50%',
                    border: '1px solid rgba(128,128,128,0.6)',
                    fontSize: 10,
                    lineHeight: '12px',
                    textAlign: 'center',
                    cursor: 'help',
                    opacity: 0.7,
                    userSelect: 'none',
                  },
                },
                '?',
              )
            : null,
        ),
        tipOpen && props.tip
          ? h(
              'div',
              {
                style: {
                  position: 'absolute',
                  left: 118,
                  top: 8,
                  zIndex: 30,
                  maxWidth: 340,
                  padding: '10px 12px',
                  borderRadius: 8,
                  background: 'rgba(28,30,34,0.97)',
                  color: '#f2f2f2',
                  fontSize: 12,
                  lineHeight: 1.65,
                  boxShadow: '0 8px 24px rgba(0,0,0,0.45)',
                  pointerEvents: 'none',
                },
              },
              props.tip,
            )
          : null,
        h(
          'div',
          { style: { flex: 1, display: 'flex', flexDirection: 'column', gap: 4, minWidth: 0 } },
          props.children,
          props.hint ? h('div', { style: { fontSize: 12, opacity: 0.5, lineHeight: 1.5 } }, props.hint) : null,
        ),
      );
    }

    function ConfigPanel(props) {
      const [config, setConfig] = React.useState(null);
      const [draft, setDraft] = React.useState({});
      const [busy, setBusy] = React.useState(false);
      const [note, setNote] = React.useState('');
      const [health, setHealth] = React.useState(null);

      // settings.section passes no `view` at all; only the bundle page's summary cell is skipped.
      const isPage = props.view !== 'summary';

      React.useEffect(() => {
        if (!isPage) return undefined;
        let alive = true;
        fetch(ENDPOINT, { headers: { accept: 'application/json' } })
          .then((response) => response.json())
          .then((payload) => {
            if (alive) setConfig((payload && payload.config) || {});
          })
          .catch((error) => {
            if (alive) setNote('读取配置失败：' + ((error && error.message) || String(error)));
          });
        return () => {
          alive = false;
        };
      }, [isPage]);

      // dsh-pet's endpoint is private; surface a broken link instead of a
      // process that keeps capturing and silently drops every line.
      React.useEffect(() => {
        if (!isPage) return undefined;
        let alive = true;
        fetch('/dsh-pet-watch/health')
          .then((response) => response.json())
          .then((payload) => {
            if (alive) setHealth(payload && typeof payload === 'object' ? payload : { ok: false });
          })
          .catch(() => {
            if (alive) setHealth({ ok: false, reason: '健康检查失败' });
          });
        return () => {
          alive = false;
        };
      }, [isPage]);

      if (!isPage) return null;

      if (!config) {
        return h(
          'div',
          { style: { fontSize: 13, opacity: 0.65, padding: '8px 0' } },
          note || '正在读取配置…',
        );
      }

      const merged = Object.assign({}, config, draft);
      const dirty = Object.keys(draft).length > 0;
      const est = estimateHour(merged, merged.memoryRounds, config);
      const edit = (key, next) => setDraft((prev) => Object.assign({}, prev, { [key]: next }));

      const save = async () => {
        if (!dirty || busy) return;
        setBusy(true);
        setNote('');
        try {
          const response = await fetch(ENDPOINT, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(draft),
          });
          const payload = await response.json();
          if (payload && payload.ok) {
            setConfig(payload.config || merged);
            setDraft({});
            setNote('已保存，下一轮采样生效');
          } else {
            setNote('保存失败：' + JSON.stringify(payload));
          }
        } catch (error) {
          setNote('保存失败：' + ((error && error.message) || String(error)));
        } finally {
          setBusy(false);
        }
      };

      const rows = FIELDS.map((field) => {
        const current = merged[field.key];
        const hint = field.hintOf ? field.hintOf(current, merged) : null;
        const tip = field.tipOf ? field.tipOf(current) : field.tip;

        if (field.kind === 'boolean') {
          return h(
            Row,
            { key: field.key, label: field.label, hint, tip },
            h(
              'label',
              { style: { display: 'flex', alignItems: 'center', gap: 8, fontSize: 13 } },
              h('input', {
                type: 'checkbox',
                checked: current !== false,
                onChange: (event) => edit(field.key, event.target.checked),
              }),
              h('span', null, current !== false ? '开启' : '关闭'),
            ),
          );
        }

        if (field.kind === 'textarea') {
          return h(
            Row,
            { key: field.key, label: field.label, hint, tip },
            h('textarea', {
              rows: 3,
              value: current == null ? '' : String(current),
              placeholder: '留空则使用内置人设',
              style: Object.assign({}, inputStyle, { resize: 'vertical', lineHeight: 1.6 }),
              onChange: (event) => edit(field.key, event.target.value),
            }),
          );
        }

        // Range: a feel parameter, so a slider beats typing. The value stays
        // visible next to it so the exact number is never hidden.
        if (field.kind === 'range') {
          const numeric = Number(current);
          const safe = Number.isFinite(numeric) ? numeric : field.min != null ? field.min : 0;
          return h(
            Row,
            { key: field.key, label: field.label, hint, tip },
            h(
              'div',
              { style: { display: 'flex', alignItems: 'center', gap: 12 } },
              h('input', {
                type: 'range',
                min: field.min,
                max: field.max,
                step: field.step,
                value: String(safe),
                style: { flex: 1, accentColor: '#4d9fff', cursor: 'pointer' },
                onChange: (event) => edit(field.key, Number(event.target.value)),
              }),
              h(
                'span',
                {
                  style: {
                    flex: '0 0 44px',
                    textAlign: 'right',
                    fontSize: 13,
                    opacity: 0.85,
                    fontVariantNumeric: 'tabular-nums',
                  },
                },
                String(safe) + (field.unit || ''),
              ),
            ),
            h(
              'div',
              {
                style: {
                  display: 'flex',
                  justifyContent: 'space-between',
                  fontSize: 11,
                  opacity: 0.35,
                  marginTop: -2,
                  fontVariantNumeric: 'tabular-nums',
                },
              },
              h('span', null, '0'),
              h('span', null, String(Math.round((field.min + field.max) / 2))),
              h('span', null, '100'),
            ),
          );
        }

        const control = h('input', {
          type: field.kind === 'number' ? 'number' : 'text',
          min: field.min,
          max: field.max,
          step: field.step,
          value: current == null ? '' : String(current),
          style: field.unit ? Object.assign({}, inputStyle, { paddingRight: 44 }) : inputStyle,
          onChange: (event) => {
            const raw = event.target.value;
            if (field.kind === 'number') {
              const parsed = Number(raw);
              edit(field.key, raw === '' || Number.isNaN(parsed) ? raw : parsed);
            } else {
              edit(field.key, raw);
            }
          },
        });

        return h(
          Row,
          { key: field.key, label: field.label, hint, tip },
          field.unit
            ? h(
                'div',
                { style: { position: 'relative', display: 'flex', width: '100%' } },
                control,
                h(
                  'span',
                  {
                    style: {
                      position: 'absolute',
                      right: 10,
                      top: '50%',
                      transform: 'translateY(-50%)',
                      fontSize: 12,
                      opacity: 0.45,
                      pointerEvents: 'none',
                      userSelect: 'none',
                    },
                  },
                  field.unit,
                ),
              )
            : control,
        );
      });

      return h(
        'div',
        { style: { padding: '4px 0 8px' } },
        h(
          'div',
          {
            style: {
              display: 'flex',
              alignItems: 'baseline',
              justifyContent: 'space-between',
              gap: 12,
              marginBottom: 4,
            },
          },
          h('div', { style: { fontSize: 13, fontWeight: 600 } }, '桌宠陪看设置'),
          h(
            'div',
            { style: { fontSize: 12, opacity: 0.6, fontVariantNumeric: 'tabular-nums' } },
            '估算 ' + fmtFen(est.fen * 0.75) + '–' + fmtFen(est.fen * 1.5) + ' / 小时',
          ),
        ),
        health && health.ok === false
          ? h(
              'div',
              {
                style: {
                  margin: '4px 0 10px',
                  padding: '8px 10px',
                  borderRadius: 8,
                  border: '1px solid rgba(255,120,90,0.45)',
                  background: 'rgba(255,120,90,0.10)',
                  fontSize: 12,
                  lineHeight: 1.6,
                },
              },
              '⚠ dsh-pet 没连上：' +
                (health.reason || '未知原因') +
                '。陪看仍会截图和调用模型，但气泡不会出现——先确认 dsh-pet 已安装且版本兼容。',
            )
          : null,
        rows,
        h(
          'div',
          { style: { display: 'flex', alignItems: 'center', gap: 12, marginTop: 14 } },
          h(
            'button',
            {
              type: 'button',
              disabled: !dirty || busy,
              onClick: save,
              style: {
                padding: '6px 16px',
                borderRadius: 6,
                border: '1px solid rgba(128,128,128,0.4)',
                background: dirty && !busy ? 'rgba(80,140,255,0.25)' : 'transparent',
                color: 'inherit',
                fontSize: 13,
                cursor: dirty && !busy ? 'pointer' : 'default',
                opacity: dirty && !busy ? 1 : 0.5,
              },
            },
            busy ? '保存中…' : '保存',
          ),
          note
            ? h('span', { style: { fontSize: 12, opacity: 0.7 } }, note)
            : dirty
              ? h('span', { style: { fontSize: 12, opacity: 0.5 } }, '有未保存的修改')
              : null,
        ),
      );
    }

    return {
      inject: ['slots'],
      apply(ctx) {
        // Settings: a page of its own in the settings sidebar, like dsh-pet does.
        // The bundle page's inline block is intentionally not registered: one
        // editable surface per setting avoids two views of the same state.
        ctx.slots.inject('settings.section', function* () {
          yield ctx.slots.register(
            {
              name: 'settings.section',
              id: 'dsh-pet-watch-config',
              order: 40,
              label: () => '桌宠陪看',
            },
            ConfigPanel,
          );
        });
      },
    };
  },
});
