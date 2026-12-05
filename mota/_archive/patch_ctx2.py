p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

helpers = '''
CTX = os.path.join(IO, 'last_full.json')


def _ctx_sig(st, events):
    keys = ('map', 'equips', 'skills', 'combo', 'slots', 'weapons', 'armors',
            'atk', 'defv', 'armor', 'miss', 'atkspeed', 'hprecover', 'sprecover',
            'vampire', 'skilldam', 'armorbreak', 'prshield', 'rshield', 'level')
    parts = []
    for k in keys:
        parts.append('%s=%s' % (k, st.get(k)))
    hp = int(st.get('hp') or 0)
    maxhp = int(st.get('maxhp') or 1)
    parts.append('hp=%d' % ((hp * 50) // max(1, maxhp)))
    parts.append('ev=' + ','.join('%d:%d' % (e, v) for e, v in sorted(events)))
    return '|'.join(parts)


def _load_ctx():
    try:
        with open(CTX, encoding='utf-8') as f:
            d = json.load(f)
        return d.get('sig'), float(d.get('at') or 0)
    except Exception:
        return None, 0.0


def _save_ctx(sig):
    try:
        _atomic_write(CTX, json.dumps({'sig': sig, 'at': time.time()}, ensure_ascii=False))
    except Exception:
        pass


def _read_rows():
    rows = []
    try:
        with open(OUT, encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.strip().split('|')
                if len(parts) < 4:
                    continue
                try:
                    rows.append((int(parts[0]), int(parts[1]),
                                 [int(x) for x in parts[2].split(',') if x != ''],
                                 int(parts[3])))
                except ValueError:
                    continue
    except OSError:
        return []
    return rows

'''
anchor = 'def refresh(quiet=False):'
assert anchor in s
s = s.replace(anchor, helpers + '\n' + anchor, 1)

old = """    try:
        return _refresh_locked(quiet)"""
new = """    try:
        try:
            st = live.read_state()
            events = monster_events(st) if st else []
            if st and events:
                _sig = _ctx_sig(st, events)
                _old, _at = _load_ctx()
                if _old == _sig and time.time() - _at < 600:
                    try:
                        _emit_current(st, events,
                                      [int(x) for x in (st.get('equips') or [])],
                                      int(st.get('slots') or 2))
                    except Exception:
                        pass
                    _rows = _read_rows()
                    if _rows:
                        return _rows
                _res = _refresh_locked(quiet)
                if _res:
                    _save_ctx(_sig)
                return _res
        except Exception:
            pass
        return _refresh_locked(quiet)"""
assert old in s, 'refresh try block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('context reuse added')
