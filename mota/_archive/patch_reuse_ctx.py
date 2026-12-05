p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

helper = '''
CTX = os.path.join(IO, 'last_full.json')


def _ctx_sig(st, events):
    """完整结果依赖的上下文指纹：任何一项变化都必须重算。"""
    keys = ('map', 'equips', 'skills', 'combo', 'slots', 'weapons', 'armors',
            'atk', 'defv', 'armor', 'miss', 'atkspeed', 'hprecover', 'sprecover',
            'vampire', 'skilldam', 'armorbreak', 'prshield', 'rshield', 'level')
    parts = []
    for k in keys:
        parts.append('%s=%s' % (k, st.get(k)))
    hp = int(st.get('hp') or 0)
    maxhp = int(st.get('maxhp') or 1)
    parts.append('hp_bucket=%d' % ((hp * 50) // max(1, maxhp)))
    parts.append('events=' + ','.join('%d:%d' % (e, v) for e, v in sorted(events)))
    return '|'.join(parts)


def _load_ctx():
    try:
        with open(CTX, encoding='utf-8') as f:
            d = json.load(f)
        return d.get('sig'), d.get('at', 0)
    except Exception:
        return None, 0


def _save_ctx(sig):
    try:
        _atomic_write(CTX, json.dumps({'sig': sig, 'at': time.time()}, ensure_ascii=False))
    except Exception:
        pass

'''
anchor = 'def _three_phase('
assert anchor in s
s = s.replace(anchor, helper + '\n' + anchor, 1)

# 在 refresh 里：上下文未变则复用
old = """    events = monster_events(st)
    if not events:
        return []
    _mid = int(st.get('map') or 0)"""
new = """    events = monster_events(st)
    if not events:
        return []
    _sig = _ctx_sig(st, events)
    _old_sig, _old_at = _load_ctx()
    if _old_sig == _sig and time.time() - _old_at < 600:
        try:
            _cur = [int(x) for x in (st.get('equips') or [])]
            _slots = int(st.get('slots') or 2)
            _emit_current(st, events, _cur, _slots)
        except Exception:
            pass
        _rows = []
        try:
            with open(OUT, encoding='utf-8', errors='replace') as _f:
                for _ln in _f:
                    _p = _ln.strip().split('|')
                    if len(_p) < 4:
                        continue
                    try:
                        _rows.append((int(_p[0]), int(_p[1]),
                                      [int(x) for x in _p[2].split(',') if x != ''],
                                      int(_p[3])))
                    except ValueError:
                        continue
        except OSError:
            _rows = []
        if _rows:
            return _rows
    _mid = int(st.get('map') or 0)"""
assert old in s, 'refresh events block missing'
s = s.replace(old, new, 1)

# 完整计算成功后保存指纹
old2 = """    try:
        json.dump({'at': time.strftime('%H:%M:%S'), 'timings': _timings},"""
new2 = """    try:
        _save_ctx(_sig)
    except Exception:
        pass

    try:
        json.dump({'at': time.strftime('%H:%M:%S'), 'timings': _timings},"""
assert old2 in s, 'timings anchor missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('reuse when context unchanged')
