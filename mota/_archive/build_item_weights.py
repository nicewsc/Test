import json
import os
from collections import defaultdict

import numpy as np

HERE = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
TRAIN = os.path.join(HERE, 'out', 'train.jsonl')
DB = json.load(open(os.path.join(HERE, 'out', 'database.json'), encoding='utf-8'))

rows = [json.loads(l) for l in open(TRAIN, encoding='utf-8') if l.strip()]
rows = [r for r in rows if -1e6 < r['dmg'] < 1e12]
items = sorted({i for r in rows for i in r['ids'] if i})
idx = {g: k for k, g in enumerate(items)}

by = defaultdict(list)
for r in rows:
    by[r['eid']].append(r)

out = {}
for eid, rs in by.items():
    if len(rs) < 50:
        continue
    X = np.zeros((len(rs), len(items) + 1))
    y = np.zeros(len(rs))
    for k, r in enumerate(rs):
        for g in r['ids']:
            if g in idx:
                X[k, idx[g]] = 1.0
        X[k, -1] = 1.0
        y[k] = r['dmg']
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    w = {str(g): round(float(coef[idx[g]]), 1) for g in items}
    out[str(eid)] = w

json.dump(out, open(os.path.join(HERE, 'out', 'item_weights.json'), 'w',
                    encoding='utf-8'), ensure_ascii=False, indent=1)
print('eids with weights:', len(out))
for eid in list(out)[:3]:
    ws = sorted(out[eid].items(), key=lambda kv: kv[1])
    print('eid', eid, 'best items:', ws[:4])
