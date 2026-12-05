p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    quick = {}
    try:
        quick = quick_check(st, events, cur, slots, 15.0)
    except Exception:
        quick = {}"""
new = """    # 装备/技能变化 → 必须完整枚举；只有属性/血量变化才允许快速路径
    _loadout = '%s|%s|%s' % (st.get('equips'), st.get('skills'), st.get('slots'))
    _sig_path = os.path.join(IO, 'last_loadout.txt')
    _last = ''
    try:
        with open(_sig_path, encoding='utf-8', errors='replace') as lf:
            _last = lf.read().strip()
    except OSError:
        pass
    _loadout_changed = (_loadout != _last)
    if _loadout_changed:
        try:
            with open(_sig_path, 'w', encoding='utf-8') as lf:
                lf.write(_loadout)
        except OSError:
            pass

    quick = {}
    if not _loadout_changed:
        try:
            quick = quick_check(st, events, cur, slots, 15.0)
        except Exception:
            quick = {}"""
assert old in s, 'quick block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('quick path only for non-loadout changes')
