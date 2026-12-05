p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """            payload = ';'.join(','.join(str(x) for x in c) for c in equip_candidates(eid, evid))
            lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, tag[0]))"""
new = """            # 只对 A 阶段的前几名装备复验技能，避免重复全枚举
            _eqs = list((topA.get(eid) or [cur])[:5])
            if cur not in _eqs:
                _eqs.append(cur)
            payload = ';'.join(','.join(str(x) for x in c) for c in _eqs)
            lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, tag[0]))"""
assert old in s, 'phase C payload line missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('phase C limited to topA[:5]')
