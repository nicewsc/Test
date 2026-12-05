"""离线批量采集：对当前快照的怪物枚举装备/技能组合，记录精确伤害样本。

用法（游戏可开着，也可关着；建议不玩时跑）：
    python collect.py            # 默认最多 800 次评估
    python collect.py 3000       # 指定上限
"""

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import gear_calc
import live

MAX_DEFAULT = 800


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else MAX_DEFAULT
    if not gear_calc.acquire_lock(wait=5.0):
        print('另一个计算正在进行，稍后再试')
        return 1
    try:
        st = live.read_state()
        events = gear_calc.monster_events(st)
        if not events:
            print('没有找到怪物事件')
            return 1
        slots = int(st.get('slots') or 2)
        cur = [int(x) if x else 0 for x in (st.get('equips') or [])][:slots]
        while len(cur) < slots:
            cur.append(0)
        owned = list(st.get('weapons') or []) + list(st.get('armors') or []) + [g for g in cur if g]
        items = [0] + sorted(set(int(g) for g in owned))
        combos = [cur[:]]
        for slot in range(slots):
            for g in items:
                if g == cur[slot]:
                    continue
                c = cur[:]
                c[slot] = g
                if c not in combos:
                    combos.append(c)
        combos = combos[:60]
        # 追加随机组合（覆盖两格以上同时变化的情况）
        import random
        rnd = random.Random(20251122)
        for _ in range(160):
            c = []
            for slot in range(slots):
                c.append(rnd.choice(items))
            if c not in combos:
                combos.append(c)
        costs = gear_calc._load_costs()
        skills = gear_calc.active_skills(st, costs)
        tags = ['']
        for sid in skills:
            for slot in range(2):
                tags.append('k%d_%d' % (slot, sid))
        payload = ','.join(str(x) for x in cur)

        jobs = []
        for eid, evid in events:
            for arr in combos:
                jobs.append((eid, arr, evid, ''))
        # 技能只配当前装备，避免组合过多
        for eid, evid in events:
            if combos:
                for tg in tags[1:]:
                    jobs.append((eid, combos[0], evid, tg))

        if len(jobs) > limit:
            jobs = jobs[:limit]
        print('计划采集 %d 条（怪物 %d 只，装备组合 %d 组，技能 tag %d 个）'
              % (len(jobs), len(events), len(combos), len(tags) - 1))

        import calc_server
        done = 0
        for i in range(0, len(jobs), 40):
            chunk = jobs[i:i + 40]
            lines = []
            for eid, arr, evid, tg in chunk:
                line = '%d|%s|%d|%d' % (eid, ','.join(str(x) for x in arr), slots, evid)
                if tg:
                    line += '|' + tg
                lines.append(line)
            if os.path.exists(gear_calc.RESP):
                os.remove(gear_calc.RESP)
            with open(gear_calc.REQ, 'w', encoding='ascii') as f:
                f.write('SEQ %d\n' % time.time_ns() + '\n'.join(lines))
            calc_server.resume()
            calc_server.ensure()
            t0 = time.time()
            while time.time() - t0 < 30:
                if os.path.exists(gear_calc.RESP):
                    break
                time.sleep(0.05)
            if not os.path.exists(gear_calc.RESP):
                print('计算实例无响应，停止')
                break
            try:
                with open(gear_calc.RESP, encoding='utf-8', errors='replace') as f:
                    for line in f:
                        parts = line.strip().split('|')
                        if len(parts) < 4:
                            continue
                        try:
                            eid = int(parts[0])
                            ids = [int(x) for x in parts[2].split(',') if x]
                            dmg = int(parts[3])
                        except ValueError:
                            continue
                        tg = parts[4] if len(parts) > 4 else ''
                        gear_calc._log_sample(st, eid, ids, tg, dmg)
                        done += 1
            except OSError:
                break
            print('已采集 %d / %d' % (done, len(jobs)), flush=True)
        print('完成，共 %d 条' % done)
        return 0
    finally:
        gear_calc.release_lock()


if __name__ == '__main__':
    sys.exit(main())
