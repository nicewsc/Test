"""与游戏内注入脚本的 IPC：请求一次精确求值。"""

import os
import threading
import time
import uuid

LOCAL = os.environ.get('LOCALAPPDATA') or os.environ.get('TEMP') or '.'
IPC = os.path.join(LOCAL, 'rebirth-helper')
REQ = os.path.join(IPC, 'dsh_req.txt')
RESP = os.path.join(IPC, 'dsh_resp.txt')

# 求值是单槽位的（游戏端一次只处理一个 job），必须串行；
# 以前并发调用会互相覆盖请求、并删掉对方刚写好的响应。
_LOCK = threading.Lock()


def eval_once(eid, slots, cands, tags=None, timeout=6.0, evid=0):
    """返回 [(arr_str, dmg), ...]；失败返回 []。

    tags 与 cands 一一对应，形如 'k3_229'（把技能 229 放进第 3 槽）或 ''（不带技能）。
    evid 是可选的刷新点 id：同一 eid 可能有多个刷新点，光环/猎手参数各不相同，
    必须按面板显示的那个事件求值，否则会拿 A 点的结果去比 B 点的红字。
    """
    jid = uuid.uuid4().hex[:8]
    _tags = list(tags or [])
    if len(_tags) < len(cands):
        _tags += [''] * (len(cands) - len(_tags))
    _tags = _tags[:len(cands)]
    body = '%s|%s|%d|%d|%s' % (jid, ';'.join(_tags), eid, slots, ';'.join(cands))
    if evid:
        body += '|%d' % int(evid)

    with _LOCK:
        try:
            os.makedirs(IPC, exist_ok=True)
            with open(REQ, 'w', encoding='ascii') as f:
                f.write(body)
        except OSError:
            return []
        t0 = time.time()
        while time.time() - t0 < timeout:
            time.sleep(0.1)
            try:
                with open(RESP, encoding='utf-8', errors='replace') as f:
                    lines = [ln.rstrip('\n') for ln in f]
            except OSError:
                continue
            # 响应里可能还是上一轮的（游戏端写文件有先后），按 jid 区分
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
