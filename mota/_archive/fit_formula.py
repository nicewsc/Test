import json
import os

import numpy as np

HERE = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
DB = json.load(open(os.path.join(HERE, 'out', 'database.json'), encoding='utf-8'))
TRAIN = os.path.join(HERE, 'out', 'train.jsonl')

rows = [json.loads(l) for l in open(TRAIN, encoding='utf-8') if l.strip()]
print('samples', len(rows))

weapons = DB['Weapons']
armors = DB['Armors']
enemies = DB['Enemies']


def item_stats(i):
    """装备属性：atk / pdef / mdef"""
    w = weapons[i] if i < len(weapons) else None
    a = armors[i] if i < len(armors) else None
    row = None
    if w:
        row = w
    elif a:
        row = a
    if not row:
        return 0.0, 0.0, 0.0
    return (float(row.get('atk') or 0), float(row.get('pdef') or 0),
            float(row.get('mdef') or 0))


def feats(r):
    atk_sum = pdef_sum = mdef_sum = 0.0
    for i in r['ids']:
        a, p, m = item_stats(i)
        atk_sum += a
        pdef_sum += p
        mdef_sum += m
    e = enemies[r['eid']] if r['eid'] < len(enemies) else None
    e_atk = float(e.get('atk') or 0) if e else 0.0
    e_pdef = float(e.get('pdef') or 0) if e else 0.0
    e_mdef = float(e.get('mdef') or 0) if e else 0.0
    e_hp = float(e.get('maxhp') or 0) if e else 0.0
    has_skill = 1.0 if r.get('tag') else 0.0
    return [e_atk, e_pdef, e_mdef, e_hp, atk_sum, pdef_sum, mdef_sum,
            float(r.get('atk') or 0), float(r.get('dfn') or 0),
            float(r.get('maxhp') or 0), float(r.get('lv') or 0), has_skill, 1.0]

X = np.array([feats(r) for r in rows], dtype=float)
y = np.array([r['dmg'] for r in rows], dtype=float)

mask = (y > -1e6) & (y < 1e12)
X, y = X[mask], y[mask]
print('usable', len(y))

# 标准化 + 最小二乘
mu = X.mean(axis=0)
sd = X.std(axis=0)
sd[sd == 0] = 1.0
Xs = (X - mu) / sd
coef, *_ = np.linalg.lstsq(Xs, y, rcond=None)
pred = Xs @ coef
ss_res = float(((y - pred) ** 2).sum())
ss_tot = float(((y - y.mean()) ** 2).sum())
print('R2', round(1 - ss_res / ss_tot, 4))
print('MAE', round(float(np.abs(y - pred).mean()), 2))
print('median rel err %', round(float(np.median(np.abs(y - pred) / np.maximum(np.abs(y), 1))) * 100, 2))

out = {'mu': mu.tolist(), 'sd': sd.tolist(), 'coef': coef.tolist(),
       'names': ['e_atk', 'e_pdef', 'e_mdef', 'e_hp', 'atk_sum', 'pdef_sum',
                 'mdef_sum', 'p_atk', 'p_dfn', 'p_maxhp', 'p_lv', 'has_skill', 'bias']}
json.dump(out, open(os.path.join(HERE, 'out', 'formula.json'), 'w', encoding='utf-8'))
print('saved out/formula.json')
