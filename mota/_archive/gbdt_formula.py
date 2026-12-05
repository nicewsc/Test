import json
import sys
from collections import defaultdict

import numpy as np

TRAIN = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\out\train.jsonl'
rows = [json.loads(l) for l in open(TRAIN, encoding='utf-8') if l.strip()]
rows = [r for r in rows if -1e6 < r['dmg'] < 1e12]
items = sorted({i for r in rows for i in r['ids'] if i})
idx = {g: k for k, g in enumerate(items)}
eids = sorted({r['eid'] for r in rows})
eidx = {e: k for k, e in enumerate(eids)}
print('samples', len(rows), 'items', len(items))


def feats(r):
    v = np.zeros(len(items) + len(eids) + 5)
    for g in r['ids']:
        if g in idx:
            v[idx[g]] = 1.0
    if r['eid'] in eidx:
        v[len(items) + eidx[r['eid']]] = 1.0
    v[-5] = float(r.get('lv') or 0)
    v[-4] = float(r.get('atk') or 0) / 100.0
    v[-3] = float(r.get('maxhp') or 0) / 1000.0
    v[-2] = 1.0 if r.get('tag') else 0.0
    v[-1] = 1.0
    return v


X = np.array([feats(r) for r in rows])
y = np.array([r['dmg'] for r in rows], dtype=float)
groups = np.array(['%s|%s|%s|%s' % (r['eid'], r.get('lv'), r.get('atk'), r.get('maxhp'))
                   for r in rows])

# 按组划分训练/测试，避免同组泄漏
ug = sorted(set(groups))
rng = np.random.default_rng(7)
rng.shuffle(ug)
cut = int(len(ug) * 0.8)
train_g = set(ug[:cut])
tr = np.array([g in train_g for g in groups])
print('train groups', len(train_g), 'test groups', len(ug) - len(train_g))


class Tree:
    def __init__(self, depth=3, min_leaf=20):
        self.depth = depth
        self.min_leaf = min_leaf

    def fit(self, X, y):
        self.nodes = []
        self._grow(X, y, 0)
        return self

    def _grow(self, X, y, d):
        node = {'leaf': float(y.mean()) if len(y) else 0.0,
                'feat': -1, 'thr': 0.0, 'l': None, 'r': None}
        self.nodes.append(node)
        if d >= self.depth or len(y) < 2 * self.min_leaf:
            return
        base = float(((y - y.mean()) ** 2).sum())
        best = (1e18, -1, 0.0)
        n_feat = X.shape[1]
        for f in range(n_feat):
            col = X[:, f]
            if col.min() == col.max():
                continue
            thrs = np.unique(np.quantile(col, [0.25, 0.5, 0.75]))
            for t in thrs:
                m = col <= t
                if m.sum() < self.min_leaf or (~m).sum() < self.min_leaf:
                    continue
                left, right = y[m], y[~m]
                sse = ((left - left.mean()) ** 2).sum() + ((right - right.mean()) ** 2).sum()
                if sse < best[0]:
                    best = (sse, f, float(t))
        if best[1] < 0 or best[0] >= base - 1e-9:
            return
        f, t = best[1], best[2]
        m = X[:, f] <= t
        node['feat'], node['thr'] = f, t
        node['l'] = len(self.nodes)
        self._grow(X[m], y[m], d + 1)
        node['r'] = len(self.nodes)
        self._grow(X[~m], y[~m], d + 1)

    def predict(self, X):
        out = np.empty(len(X))
        for i, row in enumerate(X):
            k = 0
            while self.nodes[k]['feat'] >= 0:
                node = self.nodes[k]
                k = node['l'] if row[node['feat']] <= node['thr'] else node['r']
            out[i] = self.nodes[k]['leaf']
        return out


class GBDT:
    def __init__(self, n=120, lr=0.12, depth=3):
        self.n, self.lr, self.depth = n, lr, depth

    def fit(self, X, y):
        self.base = float(y.mean())
        pred = np.full(len(y), self.base)
        self.trees = []
        for _ in range(self.n):
            resid = y - pred
            t = Tree(self.depth).fit(X, resid)
            pred += self.lr * t.predict(X)
            self.trees.append(t)
        return self

    def predict(self, X):
        pred = np.full(len(X), self.base)
        for t in self.trees:
            pred += self.lr * t.predict(X)
        return pred


model = GBDT(n=80, lr=0.15, depth=3).fit(X[tr], y[tr])
pred = model.predict(X[~tr])

# 组内排序评估
test_rows = [r for r, m in zip(rows, ~tr) if m]
test_pred = pred
by = defaultdict(list)
for r, p in zip(test_rows, test_pred):
    by[(r['eid'], r.get('lv'), r.get('atk'), r.get('maxhp'))].append((p, r['dmg']))

h1 = h3 = h5 = tot = 0
regrets = []
for key, arr in by.items():
    if len(arr) < 6:
        continue
    arr.sort(key=lambda x: x[0])
    ys = [d for _, d in arr]
    best = min(ys)
    pos = ys.index(best)
    h1 += pos == 0
    h3 += pos < 3
    h5 += pos < 5
    regrets.append((arr[0][1] - best) / max(abs(best), 500.0))
    tot += 1

print('test groups', tot)
if tot:
    print('top1 %.1f%%  top3 %.1f%%  top5 %.1f%%' %
          (h1 / tot * 100, h3 / tot * 100, h5 / tot * 100))
    print('median regret %.1f%%' % (float(np.median(regrets)) * 100))
