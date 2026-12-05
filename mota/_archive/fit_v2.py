import json
import os
from collections import defaultdict

import numpy as np

HERE = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
DB = json.load(open(os.path.join(HERE, 'out', 'database.json'), encoding='utf-8'))
TRAIN = os.path.join(HERE, 'out', 'train.jsonl')

weapons, armors, enemies = DB['Weapons'], DB['Armors'], DB['Enemies']


def item_stats(i):
    w = weapons[i] if i < len(weapons) else None
    a = armors[i] if i < len(armors) else None
    row = w or a
    if not row:
        return 0.0, 0.0, 0.0
    return (float(row.get('atk') or 0), float(row.get('pdef') or 0),
            float(row.get('mdef') or 0))


def feats(r):
    atk = pdef = mdef = 0.0
    for i in r['ids']:
        a, p, m = item_stats(i)
        atk += a
        pdef += p
        mdef += m
    has = 1.0 if r.get('tag') else 0.0
    return [atk, pdef, mdef,
            float(r.get('atk') or 0), float(r.get('dfn') or 0),
            float(r.get('maxhp') or 0), float(r.get('lv') or 0), has, 1.0]


rows = [json.loads(l) for l in open(TRAIN, encoding='utf-8') if l.strip()]
rows = [r for r in rows if -1e6 < r['dmg'] < 1e12]
by = defaultdict(list)
for r in rows:
    by[r['eid']].append(r)
print('total', len(rows), 'eids', len(by))

models = {}
summary = []
for eid, rs in by.items():
    if len(rs) < 30:
        continue
    X = np.array([feats(r) for r in rs], dtype=float)
    y = np.array([r['dmg'] for r in rs], dtype=float)
    mu = X.mean(axis=0)
    sd = X.std(axis=0)
    sd[sd == 0] = 1.0
    Xs = (X - mu) / sd
    coef, *_ = np.linalg.lstsq(Xs, y, rcond=None)
    pred = Xs @ coef
    ss_res = float(((y - pred) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0
    corr = float(np.corrcoef(pred, y)[0, 1]) if len(y) > 2 else 0
    summary.append((eid, len(rs), round(r2, 3), round(corr, 3)))
    models[str(eid)] = {'mu': mu.tolist(), 'sd': sd.tolist(), 'coef': coef.tolist()}

summary.sort(key=lambda x: x[0])
for s in summary:
    print('eid %-3s n=%-5s R2=%-6s corr=%s' % s)
print('mean R2', round(float(np.mean([s[2] for s in summary])), 3) if summary else 0)
json.dump(models, open(os.path.join(HERE, 'out', 'formula_by_eid.json'), 'w',
                       encoding='utf-8'))
print('saved out/formula_by_eid.json')
