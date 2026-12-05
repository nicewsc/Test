p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

block = """        try:
            _skn = [str(_n) for _n, _t in (SKILLS.get(str(eid)) or [])]
            if any(('倒影' in _n) or ('镜像' in _n) or ('幻象' in _n) for _n in _skn):
                lines.append("D|镜像机制：分身未建模，数值偏低")
        except Exception:
            pass
"""
assert block in s, 'block missing'
s = s.replace(block, '', 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mirror warning removed')
