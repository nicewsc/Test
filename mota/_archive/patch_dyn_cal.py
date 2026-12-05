p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

# 全局动态系数
anchor = "_CONFLICT_CACHE = {'mtime': None, 'pairs': []}"
assert anchor in s
s = s.replace(anchor, "_DYN_CAL = {}\n\n" + anchor, 1)

# A 阶段后计算动态系数
old = """    # 普攻打不动的怪（伤害 ≤0）也参与技能搜索：技能可能是固定伤害/破防"""
assert old in s, 'A tail anchor'
new = """    # 用游戏内求值校准当前装备（避免模型与实战偏差）
    try:
        _DYN_CAL.clear()
        import ingame as _ig
        _cur_csv = ','.join(str(x) for x in cur)
        for _e, _ev in [(x, y) for x, y in events if x in near]:
            _b = base.get(_e)
            if not _b or _b <= 0 or _b >= 100000000:
                continue
            _r = _ig.eval_once(_e, slots, [_cur_csv], timeout=4.0)
            if not _r:
                continue
            _g = _r[0][1]
            if 0 < _g < 100000000:
                _f = float(_g) / float(_b)
                if 0.2 <= _f <= 5.0:
                    _DYN_CAL[_e] = _f
    except Exception:
        pass

    # 普攻打不动的怪（伤害 ≤0）也参与技能搜索：技能可能是固定伤害/破防"""
s = s.replace(old, new, 1)

# 两个写入点都合并动态系数
for marker in ("_cal = _json2.load(_cf).get('factors') or {}", "_cal3 = _json3.load(_cf3).get('factors') or {}"):
    assert marker in s, marker
s = s.replace("_cal = _json2.load(_cf).get('factors') or {}",
              "_cal = _json2.load(_cf).get('factors') or {}\n            _cal.update({str(k): v for k, v in _DYN_CAL.items()})", 1)
s = s.replace("_cal3 = _json3.load(_cf3).get('factors') or {}",
              "_cal3 = _json3.load(_cf3).get('factors') or {}\n                    _cal3.update({str(k): v for k, v in _DYN_CAL.items()})", 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('dynamic in-game calibration wired')
