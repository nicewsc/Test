import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def patch(name, old, new):
    p = os.path.join(P, name)
    s = open(p, encoding='utf-8').read()
    if old not in s:
        print('skip', name, old[:40])
        return
    open(p, 'w', encoding='utf-8').write(s.replace(old, new, 1))
    print('updated', name)


# live：把面板选中的最近怪物写成 near.json
patch('live.py',
      """    detail = found[:2]""",
      """    detail = found[:2]
    try:
        with open(os.path.join(HERE, 'out', 'near.json'), 'w', encoding='utf-8') as _f:
            json.dump([e for _d, _p, e, _g in detail if e is not None], _f)
    except Exception:
        pass""")

# gear_calc：优先读面板的 near
patch('gear_calc.py',
      """    near = set(sorted([e[0] for e in events], key=lambda x: _dist.get(x, 9999))[:2])""",
      """    near = set()
    try:
        with open(os.path.join(HERE, 'out', 'near.json'), encoding='utf-8') as _f:
            near = set(int(x) for x in json.load(_f))
    except Exception:
        near = set()
    if not near:
        near = set(sorted([e[0] for e in events], key=lambda x: _dist.get(x, 9999))[:2])""")
