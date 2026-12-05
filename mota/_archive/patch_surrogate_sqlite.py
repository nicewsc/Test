p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\surrogate.py'
s = open(p, encoding='utf-8').read()

start = s.find('def _fit():')
end = s.find('def item_weights(')
assert start >= 0 and end > start
new_fit = '''def _fit():
    import collections

    import numpy as np

    combos = None
    try:
        import cache_db
        combos = cache_db.iter_combos(max_items=4, min_group=20)
    except Exception:
        combos = None

    groups = collections.defaultdict(list)
    if combos:
        for (map_id, eid, evid), arr, val in combos:
            groups[(map_id, eid, evid)].append((arr, val))
    else:
        with open(CACHE, encoding='utf-8', errors='replace') as f:
            for ln in f:
                p = ln.rstrip('\\n').split('|')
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


'''
s = s[:start] + new_fit + s[end:]
open(p, 'w', encoding='utf-8').write(s)
print('surrogate uses sqlite mirror')
