"""逐只探测当前地图怪物，找出会卡死的 eid 并写入黑名单。"""
import os
import time

import live
import gear_calc

IO = gear_calc.IO
RESP = os.path.join(IO, 'calc_resp.txt')
REQ = os.path.join(IO, 'calc_req.txt')


def ask_one(eid, evid, arr, slots, timeout=8.0):
    line = '%d|%s|%d|%d' % (eid, ','.join(str(x) for x in arr), slots, evid)
    if os.path.exists(RESP):
        os.remove(RESP)
    with open(REQ, 'w', encoding='ascii') as f:
        f.write('SEQ %d\n%s' % (time.time_ns(), line))
    import calc_server
    calc_server.ensure()
    t0 = time.time()
    while time.time() - t0 < timeout:
        if os.path.exists(RESP):
            return True
        time.sleep(0.05)
    return False


def main():
    st = live.read_state()
    if not st:
        print('no state')
        return
    slots, cur, _combos, _items = gear_calc.build_combos(st)
    events = gear_calc.monster_events(st)
    print('map', st.get('map'), 'events', len(events))
    bad = []
    for eid, evid in events:
        ok = ask_one(eid, evid, cur, slots)
        print('%3d %s' % (eid, 'ok' if ok else 'HANG'))
        if not ok:
            bad.append((eid, evid))
            try:
                import calc_server
                calc_server.stop()
                calc_server.ensure()
            except Exception:
                pass
    if bad:
        path = os.path.join(IO, 'dsh_blacklist.txt')
        with open(path, 'a', encoding='utf-8') as f:
            for eid, evid in bad:
                f.write('%d|%d|%s\n' % (eid, evid, ','.join(str(x) for x in cur)))
        print('blacklisted', bad)
    else:
        print('no hang')


if __name__ == '__main__':
    main()
