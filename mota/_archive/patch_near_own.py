p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """    near = set()
    try:
        _nf = os.path.join(HERE, 'out', 'near.json')
        if time.time() - os.path.getmtime(_nf) < 20:
            with open(_nf, encoding='utf-8') as _f:
                near = set(int(x) for x in json.load(_f))
    except Exception:
        near = set()
    if not near:
        near = set(sorted([e[0] for e in events], key=lambda x: _dist.get(x, 9999))[:2])"""
assert old in s, 'near anchor'
new = """    # 始终用本地距离计算，避免 near.json 落后一拍导致「算了别的怪」
    near = set(sorted([e[0] for e in events], key=lambda x: _dist.get(x, 9999))[:2])"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('calculator now computes its own near set')
