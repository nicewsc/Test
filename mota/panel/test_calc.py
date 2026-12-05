"""计算器冒烟测试：固定请求两次，校验格式与结果稳定。"""
import os
import time

import live

IO = os.environ.get('DSH_IO_DIR') or r'C:\Users\wsc\Desktop\MagicTower\helper\io'
REQ = os.path.join(IO, 'calc_req.txt')
RESP = os.path.join(IO, 'calc_resp.txt')
LOG = os.path.join(IO, 'calc_log.txt')


def _ask(lines, timeout=30.0):
    seq = 'SEQ %d' % time.time_ns()
    if os.path.exists(RESP):
        os.remove(RESP)
    with open(REQ, 'w', encoding='ascii') as f:
        f.write(seq + '\n' + '\n'.join(lines))
    import calc_server
    calc_server.ensure()
    t0 = time.time()
    while time.time() - t0 < timeout:
        if os.path.exists(RESP):
            break
        time.sleep(0.05)
    if not os.path.exists(RESP):
        return None
    with open(RESP, encoding='utf-8', errors='replace') as f:
        return [ln for ln in f.read().splitlines() if ln.strip()]


def main():
    st = live.read_state()
    if not st:
        print('FAIL: 读不到状态')
        return 1
    events = []
    for m in (st.get('allmobs') or []):
        nm = str(m.get('n', ''))
        if nm.startswith('怪物'):
            eid = live.monster_id(nm)
            if eid is not None:
                events.append((eid, int(m.get('ev') or 0)))
    if not events:
        print('SKIP: 当前地图没有怪物')
        return 0
    eid, evid = events[0]
    cur = [int(x) for x in (st.get('equips') or [])][:2] or [0, 0]
    slots = int(st.get('slots') or 2)
    line = '%d|%s|%d|%d' % (eid, ','.join(str(x) for x in cur), slots, evid)
    line2 = '%d|6,7;0,0;59,18|%d|%d' % (eid, slots, evid)

    r1 = _ask([line, line2])
    if not r1:
        print('FAIL: 无响应')
        return 1
    bad = [ln for ln in r1 if len(ln.split('|')) < 4]
    if bad:
        print('FAIL: 响应格式异常', bad[:2])
        return 1
    print('响应行数', len(r1))

    r2 = _ask([line, line2])
    if r2 != r1:
        print('FAIL: 两次结果不一致')
        print(' 1:', r1)
        print(' 2:', r2)
        return 1
    print('两次结果一致')

    try:
        tail = open(LOG, encoding='utf-8', errors='replace').read()[-2000:]
        if 'FATAL' in tail:
            print('FAIL: 日志出现 FATAL')
            return 1
    except OSError:
        pass
    print('PASS')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
