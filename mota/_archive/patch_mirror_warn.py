p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        bg = None if not SHOW_BEST else (gear_file_line(st, eid, dmg, _ev) or bestgear_line(st, eid, dmg))"""
assert old in s, 'bg anchor'

new = """        try:
            _skn = [str(_n) for _n, _t in (SKILLS.get(str(eid)) or [])]
            if any(('倒影' in _n) or ('镜像' in _n) or ('幻象' in _n) for _n in _skn):
                lines.append("D|镜像机制：分身未建模，数值偏低")
        except Exception:
            pass
        bg = None if not SHOW_BEST else (gear_file_line(st, eid, dmg, _ev) or bestgear_line(st, eid, dmg))"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mirror warning added')
