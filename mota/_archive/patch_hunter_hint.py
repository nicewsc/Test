p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

# 1) 收集带「猎手天赋」的怪物位置（在 mons 构建之后）
old1 = """    found = monster_lines(mid, pos, mons, dist, keys, atk, dfn, armor, miss, hp, maxhp, regen, hitrate)"""
new1 = """    hunter_pos = []
    try:
        for _p, _e in mons.items():
            _sk = SKILLS.get(str(_e)) or []
            if any('猎手天赋' == _n for _n, _t in _sk):
                hunter_pos.append((_p, _e))
    except Exception:
        hunter_pos = []
    found = monster_lines(mid, pos, mons, dist, keys, atk, dfn, armor, miss, hp, maxhp, regen, hitrate)"""
assert old1 in s, 'found anchor'
s = s.replace(old1, new1, 1)

# 2) 在被动行之后加一行提醒（G 行之前）
old2 = """        _ev = ev_pos.get(tuple(mpos)) if isinstance(mpos, (tuple, list)) else None"""
new2 = """        try:
            _hunt = 0
            for _hp, _he in hunter_pos:
                if _hp == tuple(mpos):
                    continue
                _dx = abs(int(_hp[0]) - int(mpos[0]))
                _dy = abs(int(_hp[1]) - int(mpos[1]))
                if max(_dx, _dy) <= 6:
                    _hunt += 1
            if _hunt > 0:
                lines.append("D|⚠ 猎手参战：附近 %d 只（受击会加入）" % _hunt)
        except Exception:
            pass
        _ev = ev_pos.get(tuple(mpos)) if isinstance(mpos, (tuple, list)) else None"""
assert old2 in s, 'G anchor'
s = s.replace(old2, new2, 1)

open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('hunter-join hint added')
