p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """    # 始终用本地距离计算，避免 near.json 落后一拍导致「算了别的怪」
    near = set(sorted([e[0] for e in events], key=lambda x: _dist.get(x, 9999))[:2])"""
assert old in s, 'near anchor'
new = """    # 优先用面板写的 near.json（寻路距离），但必须坐标一致
    near = set()
    try:
        _nf = os.path.join(HERE, 'out', 'near.json')
        with open(_nf, encoding='utf-8') as _f:
            _nj = json.load(_f)
        if isinstance(_nj, dict):
            _pos = [int(st.get('x') or 0), int(st.get('y') or 0)]
            _mid = int(st.get('map') or 0)
            if _nj.get('pos') == _pos and int(_nj.get('map') or 0) == _mid:
                near = set(int(x) for x in (_nj.get('eids') or []))
        elif isinstance(_nj, list):
            near = set(int(x) for x in _nj)
    except Exception:
        near = set()
    if not near:
        near = set(sorted([e[0] for e in events], key=lambda x: _dist.get(x, 9999))[:2])"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('near.json read requires matching position')
