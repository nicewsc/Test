import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def patch(name, old, new):
    p = os.path.join(P, name)
    s = open(p, encoding='utf-8').read()
    assert old in s, '%s: missing %r' % (name, old[:60])
    open(p, 'w', encoding='utf-8').write(s.replace(old, new, 1))
    print('patched', name)


# 1) 贪心组合：取权重最低（受伤最少）
patch('surrogate.py',
      """    pool = sorted([i for i in items if i != 0], key=lambda i: -weights.get(i, 0.0))""",
      """    pool = sorted([i for i in items if i != 0], key=lambda i: weights.get(i, 0.0))""")

# 2) 权重抽样：权重越低越容易被选中
patch('surrogate.py',
      """    vals = [max(weights.get(i, 0.0), 0.0) + 1.0 for i in pool]""",
      """    vals = [max(-weights.get(i, 0.0), 0.0) + 1.0 for i in pool]""")

# 3) 大搜索候选：按分数升序取前 200（分数低=受伤少）
patch('gear_calc.py',
      """            _cands.sort(key=lambda t: -t[0])""",
      """            _cands.sort(key=lambda t: t[0])""")

# 4) 预估最优：取权重最低的组合
patch('live.py',
      """    pool = sorted([i for i in owned if i], key=lambda i: -w.get(i, 0.0))[:slots]""",
      """    pool = sorted([i for i in owned if i], key=lambda i: w.get(i, 0.0))[:slots]""")
