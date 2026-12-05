import json
from collections import defaultdict

import numpy as np

TRAIN = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\out\train.jsonl'
rows = [json.loads(l) for l in open(TRAIN, encoding='utf-8') if l.strip()]
rows = [r for r in rows if -1e6 < r['dmg'] < 1e12]
items = sorted({i for r in rows for i in r['ids'] if i})
idx = {g: k for k, g in enumerate(items)}
print('samples', len(rows), 'items', len(items))


def feats(r):
    v = np.zeros(len(items) + 4)
    for g in r['ids']:
        if g in idx:
            v[idx[g]] = 1.0
    v[-4] = float(r.get('lv') or 0)
    v[-3] = float(r.get('atk') or 0) / 100.0
    v[-2] = float(r.get('maxhp') or 0) / 1000.0
    v[-1] = 1.0
    return v


# 按「怪物 + 状态」分组
groups = defaultdict(list)
for r in rows:
    key = (r['eid'], r.get('lv'), r.get('atk'), r.get('maxhp'))
    groups[key].append(r)
print('groups', len(groups), 'groups>=6', sum(1 for g in groups.values() if len(g) >= 6))

hits1 = hits3 = hits5 = total = 0
for key, rs in groups.items():
    if len(rs) < 6:
        continue
    # 用其它组训练、本组测试不现实；改为组内交叉：用一半训练一半打分
    rs = sorted(rs, key=lambda r: r['dmg'])
    train = rs[::2]
    test = rs[1::2]
    X = np.array([feats(r) for r in train])
    y = np.array([r['dmg'] for r in train], dtype=float)
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    Xt = np.array([feats(r) for r in test])
    yt = np.array([r['dmg'] for r in test], dtype=float)
    pred = Xt @ coef
    order = list(np.argsort(pred))
    best = int(np.argmin(yt))
    hits1 += order[0] == best
    hits3 += best in order[:3]
    hits5 += best in order[:5]
    total += 1

if total:
    print('groups evaluated', total)
    print('top1 %.1f%%  top3 %.1f%%  top5 %.1f%%' %
          (hits1 / total * 100, hits3 / total * 100, hits5 / total * 100))
