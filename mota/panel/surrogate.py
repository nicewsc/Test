"""装备权重代理模型：从缓存里的真实战斗结果拟合「每件装备的加分」。

用法：
    import surrogate
    w = surrogate.item_weights()      # {item_id: weight}
    surrogate.weighted_combo(slots, items, rnd, w)

权重按缓存文件 mtime 缓存，最多每 5 分钟重算一次。
"""

import json
import os
import random

import paths
CACHE = os.path.join(paths.io_dir(), 'calc_cache.txt')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'equip_weights.json')

_cache = {'key': None, 'weights': {}}


def _fit():
    import collections

    import numpy as np

    combos = None
    try:
        import cache_db
        combos = cache_db.iter_combos(max_items=5, min_group=20)
    except Exception:
        combos = None

    groups = collections.defaultdict(list)
    if combos:
        for (map_id, eid, evid), arr, val in combos:
            groups[(map_id, eid, evid)].append((arr, val))
    else:
        with open(CACHE, encoding='utf-8', errors='replace') as f:
            for ln in f:
                p = ln.rstrip('\n').split('|')
                if len(p) < 10 or p[0] != 'V4':
                    continue
                try:
                    arr = tuple(int(x) for x in p[7].split(',') if x and int(x) > 0)
                    sig = p[8]
                    val = int(float(p[-1]))
                    map_id, eid, evid = int(p[1]), int(p[5]), int(p[6])
                except ValueError:
                    continue
                if not arr or len(arr) > 4 or sig != '' or val >= 1e8 or val <= -1e8:
                    continue
                groups[(map_id, eid, evid)].append((arr, val))

    groups = {k: v for k, v in groups.items() if len(v) >= 20}
    if not groups:
        return {}

    ids = sorted({i for items in groups.values() for arr, _ in items for i in arr})
    idx = {v: k for k, v in enumerate(ids)}
    n = len(ids)
    A = np.zeros((n, n))
    b = np.zeros(n)
    for items in groups.values():
        mean = np.mean([v for _, v in items])
        for arr, val in items:
            x = np.zeros(n)
            for i in arr:
                x[idx[i]] += 1
            A += np.outer(x, x)
            b += x * (val - mean)
    lam = 1e-3 * np.trace(A) / max(n, 1)
    try:
        w = np.linalg.solve(A + lam * np.eye(n), b)
    except Exception:
        return {}
    return {int(i): float(v) for i, v in zip(ids, w)}


def item_weights(force=False):
    try:
        st = os.stat(CACHE)
        key = (st.st_mtime_ns, st.st_size)
    except OSError:
        return {}
    if not force and _cache['key'] == key:
        return _cache['weights']
    w = _fit()
    _cache['key'] = key
    _cache['weights'] = w
    try:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        json.dump({str(k): v for k, v in w.items()}, open(OUT, 'w', encoding='utf-8'))
    except OSError:
        pass
    return w


def weighted_combo(slots, items, rnd, weights=None):
    """按权重不放回抽样一个组合（权重可为负）。"""
    if weights is None:
        weights = item_weights()
    pool = [i for i in items if i != 0]
    if not pool:
        return [0] * slots
    vals = [max(-weights.get(i, 0.0), 0.0) + 1.0 for i in pool]
    chosen = []
    for _ in range(min(slots, len(pool))):
        total = sum(vals)
        r = rnd.random() * total
        acc = 0.0
        pick = len(pool) - 1
        for k, v in enumerate(vals):
            acc += v
            if r <= acc:
                pick = k
                break
        chosen.append(pool.pop(pick))
        vals.pop(pick)
    while len(chosen) < slots:
        chosen.append(0)
    return chosen


def greedy_combo(slots, items, weights=None):
    if weights is None:
        weights = item_weights()
    pool = sorted([i for i in items if i != 0], key=lambda i: weights.get(i, 0.0))
    out = pool[:slots]
    while len(out) < slots:
        out.append(0)
    return out
