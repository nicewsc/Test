"""流水线回归测试：跑一次完整计算并校验输出结构。

用法：python test_pipeline.py
"""
import os
import re
import sys

import live
import gear_calc

IO = gear_calc.IO
OUT = os.path.join(IO, 'dsh_gear.txt')


def main():
    st = live.read_state()
    if not st:
        print('SKIP: 读不到游戏状态')
        return 0
    events = gear_calc.monster_events(st)
    if not events:
        print('SKIP: 当前地图没有怪物')
        return 0

    rows = gear_calc.refresh(quiet=True)
    if not rows:
        print('FAIL: 计算结果为空')
        return 1
    if len(rows) < len(events) // 2:
        print('FAIL: 结果数量异常 %d/%d' % (len(rows), len(events)))
        return 1

    slots = int(st.get('slots') or 2)
    for row in rows:
        if len(row) != 4:
            print('FAIL: 行结构异常', row)
            return 1
        eid, base, ids, dmg = row
        if not isinstance(eid, int) or eid <= 0:
            print('FAIL: eid 异常', row)
            return 1
        if not isinstance(dmg, int) or not isinstance(base, int):
            print('FAIL: 伤害不是整数', row)
            return 1
        if len(ids) > slots:
            print('FAIL: 装备数量超过槽位', row)
            return 1

    bad_tag = []
    try:
        with open(OUT, encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.strip().split('|')
                if len(parts) >= 5 and parts[4]:
                    if not re.match(r'^k\d+_\d+$', parts[4]):
                        bad_tag.append(parts[4])
    except OSError:
        print('FAIL: 没有输出文件')
        return 1
    if bad_tag:
        print('FAIL: 技能 tag 异常', bad_tag[:3])
        return 1

    print('响应行数', len(rows))
    print('PASS')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
