p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

anchor = "    # 普攻打不动的怪（伤害 ≤0）也参与技能搜索：技能可能是固定伤害/破防"
assert anchor in s, 'anchor'

block = '''    # 阶段 A2：从 A 的最优出发再扩一圈（多轮单格替换）
    try:
        _pool = sorted({g for c in combos_all for g in c if g})
        _lock = first_locked()
        _lines2 = []
        for _eid, _evid in [(e, v) for e, v in events if e in near]:
            _b = bestA.get(_eid)
            if not _b:
                continue
            _arr = list(_b[0][:slots])
            for _slot in range(slots):
                if _lock and _slot == 0:
                    continue
                for _g in _pool + [0]:
                    if _g == _arr[_slot]:
                        continue
                    _c = _arr[:]
                    _c[_slot] = _g
                    _nz = [x for x in _c if x]
                    if len(_nz) != len(set(_nz)):
                        continue
                    _lines2.append('%d|%s|%d|%d' % (
                        _eid, ','.join(str(x) for x in _c), slots, _evid))
        if _lines2:
            for _eid, _tag, _ids, _dmg in ask(_lines2, 45.0, 'A2'):
                if _dmg == -1:
                    continue
                if _eid not in bestA or _dmg < bestA[_eid][1]:
                    bestA[_eid] = (_ids, _dmg)
    except Exception:
        pass

'''
s = s.replace(anchor, block + anchor, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('A2 multi-round refinement added')
