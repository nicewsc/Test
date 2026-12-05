p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """        near = []
    try:
        _nf2 = os.path.join(HERE, 'out', 'near.json')
        if time.time() - os.path.getmtime(_nf2) < 20:
            with open(_nf2, encoding='utf-8') as _f2:
                near = [int(x) for x in json.load(_f2)]
    except Exception:
        near = []
    if not near:
        near = sorted([e[0] for e in events], key=lambda x: dist.get(x, 9999))[:2]
"""
new = """        near = []
        try:
            _nf2 = os.path.join(HERE, 'out', 'near.json')
            if time.time() - os.path.getmtime(_nf2) < 20:
                with open(_nf2, encoding='utf-8') as _f2:
                    near = [int(x) for x in json.load(_f2)]
        except Exception:
            near = []
        if not near:
            near = sorted([e[0] for e in events], key=lambda x: dist.get(x, 9999))[:2]
"""
assert old in s, 'broken near block not found'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('indentation repaired')
