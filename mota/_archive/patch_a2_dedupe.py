p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

# A2 去重：同一组合只请求一次
old = """                        if len(_nz) != len(set(_nz)):
                            continue
                        _lines2.append('%d|%s|%d|%d' % (
                            _eid, ','.join(str(x) for x in _c), slots, _evid))"""
assert old in s, 'a2 append anchor'
new = """                        if len(_nz) != len(set(_nz)):
                            continue
                        _seen = (_eid, tuple(_c))
                        if _seen in _a2_seen:
                            continue
                        _a2_seen.add(_seen)
                        _lines2.append('%d|%s|%d|%d' % (
                            _eid, ','.join(str(x) for x in _c), slots, _evid))"""
s = s.replace(old, new, 1)

old2 = """        _lines2 = []
        for _eid, _evid in [(e, v) for e, v in events if e in near]:"""
assert old2 in s, 'a2 init anchor'
new2 = """        _lines2 = []
        _a2_seen = set()
        for _eid, _evid in [(e, v) for e, v in events if e in near]:"""
s = s.replace(old2, new2, 1)

open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('A2 dedupe added')
