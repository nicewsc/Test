p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        if _mid0 > 124:
            _school = detect_school(st)
            _allowed = school_allowed_ids(_school)
            if _allowed:
                _keep2 = [g for g in items if g == 0 or g in _allowed or g in cur]
                if len(_keep2) > 1:
                    items = [0] + sorted(set(_keep2) - {0})"""
assert old in s, 'school block'
new = """        if _mid0 > 124:
            _school = detect_school(st)
            if _school is None:
                _data = load_schools()
                _school_ids = set()
                for _k in ('magic', 'physical'):
                    _school_ids |= set(int(x) for x in ((_data.get(_k) or {}).get('ids') or []))
                _keep2 = [g for g in items if g == 0 or (g not in _school_ids) or g in cur]
            else:
                _allowed = school_allowed_ids(_school) or set()
                _keep2 = [g for g in items if g == 0 or g in _allowed or g in cur]
            if len(_keep2) > 1:
                items = [0] + sorted(set(_keep2) - {0})"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('neutral pool now excludes school-only items')
