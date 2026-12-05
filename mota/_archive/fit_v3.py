import json
import os
from collections import defaultdict

import numpy as np

HERE = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
DB = json.load(open(os.path.join(HERE, 'out', 'database.json'), encoding='utf-8'))
TRAIN = os.path.join(HERE, 'out', 'train.jsonl')

rows = [json.loads(l) for l in open(TRAIN, encoding='utf-8') if l.strip()]
rows = [r for r in rows if -1e6 < r['dmg'] < 1e12]
print('samples', len(rows))

items = sorted({i for r in rows for i in r['ids'] if i})
idx = {g: k for k, g in enumerate(items)}
print('items', len(items))

by = defaultdict(list)
for r in rows:
    by[r['eid']].append(r)

report = []
models = {}
for eid, rs in by.items():
    if len(rs) < 40:
        continue
    X = np.zeros((len(rs), len(items) + 3), dtype=float)
    y = np.zeros(len(rs), dtype=float)
    for k, r in enumerate(rs):
        for g in r['ids']:
            if g in idx:
                X[k, idx[g]] = 1.0
        X[k, -3] = float(r.get('lv') or 0)
        X[k, -2] = float(r.get('maxhp') or 0) / 1000.0
        X[k, -1] = 1.0
        y[k] = r['dmg']
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    pred = X @ coef
    ss_res = float(((y - pred) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0
    corr = float(np.corrcoef(pred, y)[0, 1]) if len(y) > 2 else 0
    report.append((eid, len(rs), round(r2, 3), round(corr, 3)))
    models[str(eid)] = {'coef': coef.tolist(), 'items': items}

report.sort(key=lambda x: x[0])
for r in report:
    print('eid %-3s n=%-5s R2=%-7s corr=%s' % r)
if report:
    print('mean R2', round(float(np.mean([r[2] for r in report])), 3))
json.dump(models, open(os.path.join(HERE, 'out', 'formula_items.json'), 'w',
                       encoding='utf-8'))
print('saved out/formula_items.json')
