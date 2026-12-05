"""对相邻地图的怪物做「跨图精确」计算，写 helper/io/dsh_cross.txt（eid|dmg）。"""
import json
import os
import re
import time

import live
import macro
import gear_calc

IO = gear_calc.IO
IO_DIR = IO
OUT = os.path.join(IO, 'dsh_cross.txt')
GATES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'gates.json')


def adjacent(mid):
    try:
        with open(GATES, encoding='utf-8') as f:
            g = json.load(f)
        tr = g.get('transfers') if isinstance(g, dict) else g
    except Exception:
        return []
    out = []
    for t in tr or []:
        try:
            if int(t.get('from')) == mid:
                to = int(t.get('to'))
                if to and to != mid:
                    out.append(to)
        except (TypeError, ValueError):
            continue
    return sorted(set(out))


def targets(mid):
    d = macro.load(mid)
    ev = d.get('events') or {}
    out = []
    for eid_ev, e in ev.items():
        nm = str(e.get('name') or '')
        m = re.match(r'^怪物(\d+)', nm)
        if m:
            out.append((int(m.group(1)), int(eid_ev)))
    return out


def main():
    st = live.read_state()
    if not st:
        print('no state')
        return
    mid = int(st.get('map') or 0)
    cur = [int(x) for x in (st.get('equips') or [])]
    slots = int(st.get('slots') or 2)
    maps = adjacent(mid)
    if not maps:
        print('no adjacent maps')
        return
    maps = maps[:6]
    lines = []
    payload = ','.join(str(x) for x in cur)
    for m2 in maps:
        try:
            tg = targets(m2)
        except Exception:
            continue
        for eid, evid in tg:
            lines.append('%d|%s|%d|%d||%d' % (eid, payload, slots, evid, m2))
    if not lines:
        print('no targets')
        return
    print('maps', maps, 'lines', len(lines))
    seq = 'SEQ %d' % time.time_ns()
    with open(os.path.join(IO, 'calc_req.txt'), 'w', encoding='ascii') as f:
        f.write(seq + '\n' + '\n'.join(lines))
    try:
        os.remove(os.path.join(IO, 'calc_resp.txt'))
    except OSError:
        pass
    import calc_server
    calc_server.ensure()
    t0 = time.time()
    while time.time() - t0 < 60:
        if os.path.exists(os.path.join(IO, 'calc_resp.txt')):
            break
        time.sleep(0.1)
    if not os.path.exists(os.path.join(IO, 'calc_resp.txt')):
        print('timeout')
        return
    best = {}
    with open(os.path.join(IO, 'calc_resp.txt'), encoding='utf-8', errors='replace') as f:
        for line in f:
            p = line.strip().split('|')
            if len(p) < 4:
                continue
            try:
                eid = int(p[0])
                dmg = int(p[3])
            except ValueError:
                continue
            if dmg == -1:
                continue
            if eid not in best or dmg < best[eid]:
                best[eid] = dmg
    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write('\n'.join('%d|%d' % (e, d) for e, d in sorted(best.items())))
    os.replace(tmp, OUT)
    print('cross results', len(best), '->', OUT)


if __name__ == '__main__':
    main()
