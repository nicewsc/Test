"""数值抽查：打印面板当前值，便于和游戏内实际伤害对比。

用法：
    python spot_check.py            # 打印本图怪物：面板当前伤害 / 最优 / 技能
    python spot_check.py 倍荷玛森    # 只查指定怪物
"""
import os
import sys

import live
import gear_calc

IO = gear_calc.IO


def load_gear():
    out = {}
    path = os.path.join(IO, 'dsh_gear.txt')
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.strip().split('|')
                if len(parts) < 4:
                    continue
                try:
                    out[int(parts[0])] = (int(parts[1]), int(parts[3]),
                                          parts[4] if len(parts) > 4 else '')
                except ValueError:
                    continue
    except OSError:
        pass
    return out


def load_cur():
    out = {}
    path = os.path.join(IO, 'dsh_mobcur.txt')
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.strip().split('|')
                if len(parts) == 4:
                    try:
                        out[int(parts[0])] = int(parts[3])
                    except ValueError:
                        pass
    except OSError:
        pass
    return out


def main():
    st = live.read_state()
    if not st:
        print('读不到游戏状态')
        return 1
    want = sys.argv[1] if len(sys.argv) > 1 else ''
    gear = load_gear()
    cur = load_cur()
    rows = []
    for eid, evid in gear_calc.monster_events(st):
        nm = str(live.DB['Enemies'][eid].get('name') or eid).split(':')[0]
        if want and want not in nm:
            continue
        base = cur.get(eid)
        g = gear.get(eid)
        rows.append((nm, eid, base, g[1] if g else None,
                     live.skill_tag_label(g[2]) if g and g[2] else ''))
    if not rows:
        print('没有匹配的怪物')
        return 0
    print('%-12s %-6s %-8s %-8s %s' % ('怪物', 'eid', '当前', '最优', '技能'))
    for nm, eid, base, best, sk in rows:
        print('%-12s %-6d %-8s %-8s %s' % (nm, eid, base if base is not None else '-',
                                           best if best is not None else '-', sk))

    gh = os.path.join(gear_calc.HERE, 'out', 'spot_check.md')
    try:
        with open(gh, 'w', encoding='utf-8') as f:
            f.write('| 怪物 | eid | 面板当前 | 面板最优 | 技能 | 游戏实际 |\n')
            f.write('|---|---|---|---|---|---|\n')
            for nm, eid, base, best, sk in rows:
                f.write('| %s | %d | %s | %s | %s |  |\n' % (nm, eid, base, best, sk))
        print('\n对照表已写出：%s' % gh)
    except OSError:
        pass
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
