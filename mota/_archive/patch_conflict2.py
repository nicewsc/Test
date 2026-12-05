p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

# A2 邻域
old = """                        if len(_nz) != len(set(_nz)):
                            continue
                        _seen = (_eid, tuple(_c))"""
assert old in s, 'a2 anchor'
new = """                        if len(_nz) != len(set(_nz)):
                            continue
                        if not conflict_ok(_c):
                            continue
                        _seen = (_eid, tuple(_c))"""
s = s.replace(old, new, 1)

# G 邻域
old2 = """                        trial = list(cur_ids)
                        trial[slot] = g
                        payload = ','.join(str(x) for x in trial)"""
assert old2 in s, 'g anchor'
new2 = """                        trial = list(cur_ids)
                        trial[slot] = g
                        if not conflict_ok(trial):
                            continue
                        payload = ','.join(str(x) for x in trial)"""
s = s.replace(old2, new2, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('conflict filter added to A2 and G neighborhoods')
