p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    near = set()
    try:
        with open(os.path.join(HERE, 'out', 'near.json'), encoding='utf-8') as _f:
            near = set(int(x) for x in json.load(_f))
    except Exception:
        near = set()"""
new = """    near = set()
    try:
        _nf = os.path.join(HERE, 'out', 'near.json')
        if time.time() - os.path.getmtime(_nf) < 20:
            with open(_nf, encoding='utf-8') as _f:
                near = set(int(x) for x in json.load(_f))
    except Exception:
        near = set()"""
assert old in s, 'near.json read block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('near.json freshness checked')
