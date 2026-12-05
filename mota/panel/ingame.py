"""与游戏内注入脚本的 IPC：请求一次精确求值。"""

import os
import time
import uuid

LOCAL = os.environ.get('LOCALAPPDATA') or os.environ.get('TEMP') or '.'
IPC = os.path.join(LOCAL, 'rebirth-helper')
REQ = os.path.join(IPC, 'dsh_req.txt')
RESP = os.path.join(IPC, 'dsh_resp.txt')


def eval_once(eid, slots, cands, timeout=6.0):
    """返回 [(arr_str, dmg), ...]；失败返回 []。"""
    jid = uuid.uuid4().hex[:8]
    body = '%s|0|%d|%d|%s' % (jid, eid, slots, ';'.join(cands))
    try:
        os.makedirs(IPC, exist_ok=True)
        try:
            os.remove(RESP)
        except OSError:
            pass
        with open(REQ, 'w', encoding='ascii') as f:
            f.write(body)
    except OSError:
        return []
    t0 = time.time()
    while time.time() - t0 < timeout:
        time.sleep(0.15)
        try:
            with open(RESP, encoding='utf-8', errors='replace') as f:
                lines = [ln.rstrip('\n') for ln in f]
        except OSError:
            continue
        if not lines or not lines[0].startswith(jid):
            continue
        out = []
        for ln in lines[1:]:
            p = ln.split('|')
            if len(p) >= 2:
                try:
                    out.append((p[0], int(p[1])))
                except ValueError:
                    continue
        return out
    return []
