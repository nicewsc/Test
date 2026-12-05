p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """                _allow = set(int(x) for x in (_p.get('ids') or []))
                _keep = [g for g in items if g == 0 or g in _allow or g in cur]
                if len(_keep) > 1:
                    items = [0] + sorted(set(_keep) - {0})
                break"""
assert old in s, 'pool anchor'
new = """                _allow = set(int(x) for x in (_p.get('ids') or []))
                _keep = [g for g in items if g == 0 or g in _allow or g in cur]
                if len(_keep) > 1:
                    items = [0] + sorted(set(_keep) - {0})
                _cap = int(_p.get('slots') or 0)
                if _cap > 0:
                    slots = min(slots, _cap)
                    cur = cur[:slots]
                    while len(cur) < slots:
                        cur.append(0)
                break"""
s = s.replace(old, new, 1)

s = s.replace('if total <= 800:', 'if total <= 1200:', 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('chapter slot caps wired; threshold 1200')
