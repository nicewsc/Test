import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def patch(name, pairs):
    p = os.path.join(P, name)
    s = open(p, encoding='utf-8').read()
    for old, new in pairs:
        if old not in s:
            print('skip', name, old[:40])
            continue
        s = s.replace(old, new)
    open(p, 'w', encoding='utf-8').write(s)
    print('updated', name)


# 1) 显示改回：负数就是负数
patch('live.py', [
    ('''    _dtxt = ("+%d" % (-d)) if d < 0 else str(d)
    return (1, _prefix + ": " + _label, _dtxt, "", ci_for(st, d), tag)''',
     '''    return (1, _prefix + ": " + _label, str(d), "", ci_for(st, d), tag)'''),
])

# 2) 技能阶段只对「装备伤害 > 0」的怪
patch('gear_calc.py', [
    ("""    # 阶段 B：技能（当前装备），只看会受伤的怪""",
     """    near_pos = set(e for e in near if bestA.get(e, (None, 0))[1] > 0)

    # 阶段 B：技能（当前装备），只看会受伤的怪"""),
])

p = os.path.join(P, 'gear_calc.py')
s = open(p, encoding='utf-8').read()
n = s.count('if eid not in near:')
s = s.replace('if eid not in near:', 'if eid not in near_pos:')
open(p, 'w', encoding='utf-8').write(s)
print('replaced near->near_pos:', n)
