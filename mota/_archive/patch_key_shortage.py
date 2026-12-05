p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    try:
        if time.time() - os.path.getmtime(os.path.join(GAME, 'dsh_state.json')) > 30:
            lines[0] = lines[0] + '  [暂停]'
    except Exception:
        pass"""
new = """    try:
        if time.time() - os.path.getmtime(os.path.join(GAME, 'dsh_state.json')) > 30:
            lines[0] = lines[0] + '  [暂停]'
    except Exception:
        pass
    # 钥匙缺口：本图还有上锁的门，但对应颜色钥匙不够
    try:
        _d = macro.load(mid)
        _doors, _color, _m2, _i2, _p2 = macro.scan(_d)
        _keys = dict(st.get('keys') or {})
        _need = {}
        for _pos, _c in _color.items():
            if _pos in OPEN_DOORS:
                continue
            if _keys.get(_c, 0) <= 0:
                _need[_c] = _need.get(_c, 0) + 1
        if _need:
            _names = {'yellow': '黄钥匙', 'blue': '蓝钥匙', 'red': '红钥匙',
                      'green': '绿钥匙', 'Y': '黄钥匙', 'B': '蓝钥匙',
                      'R': '红钥匙', 'G': '绿钥匙'}
            _txt = '  '.join('%s×%d' % (_names.get(str(k), str(k)), v)
                             for k, v in sorted(_need.items(), key=lambda kv: str(kv[0])))
            lines.append('D|钥匙不足: ' + _txt)
    except Exception:
        pass"""
assert old in s, 'paused marker block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('key shortage line added')
