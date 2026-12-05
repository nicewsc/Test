import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

# 1) 读取哪些怪有技能类推荐
helper = '''
def gear_skill_eids():
    """返回结果文件里带技能 tag 的怪物 eid 集合。"""
    out = set()
    try:
        with open(os.path.join(IO, "dsh_gear.txt"), encoding="utf-8") as f:
            for line in f:
                parts = line.strip().split("|")
                if len(parts) >= 5 and parts[4]:
                    try:
                        out.add(int(parts[0]))
                    except ValueError:
                        continue
    except OSError:
        pass
    return out

'''
if 'def gear_skill_eids' not in s:
    anchor = 'def gear_file_line('
    s = s.replace(anchor, helper + '\n' + anchor, 1)

# 2) 详细行判定：普攻失效但有技能解
old = """        v, dt, ci = (verdict_of(dmg, hp, maxhp) if eid in exact
                       else verdict_of(dmg, hp, maxhp, (DB["Enemies"][eid] or {}).get("atk"), dfn))"""
new = """        if isinstance(dmg, int) and dmg >= 100000000 and eid in _skill_eids:
            v, dt, ci = ("普攻失效·技能可解", "????", 3)
        else:
            v, dt, ci = (verdict_of(dmg, hp, maxhp) if eid in exact
                           else verdict_of(dmg, hp, maxhp, (DB["Enemies"][eid] or {}).get("atk"), dfn))"""
assert old in s, 'detail verdict block missing'
s = s.replace(old, new, 1)

# 3) 在函数内准备集合
old2 = """    found = monster_lines(mid, pos, mons, dist, keys, atk, dfn, armor, miss, hp, maxhp, regen, hitrate)"""
new2 = """    found = monster_lines(mid, pos, mons, dist, keys, atk, dfn, armor, miss, hp, maxhp, regen, hitrate)
    _skill_eids = gear_skill_eids()"""
assert old2 in s, 'found line missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('attack-speed failure label added')
