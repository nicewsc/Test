p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """            if _school is None:
                _data = load_schools()
                _school_ids = set()
                for _k in ('magic', 'physical'):
                    _school_ids |= set(int(x) for x in ((_data.get(_k) or {}).get('ids') or []))
                _keep2 = [g for g in items if g == 0 or (g not in _school_ids) or g in cur]
            else:
                _allowed = school_allowed_ids(_school) or set()
                _keep2 = [g for g in items if g == 0 or g in _allowed or g in cur]"""
assert old in s, 'school block'
new = """            _data = load_schools()
            _magic = set(int(x) for x in ((_data.get('magic') or {}).get('ids') or []))
            _phys = set(int(x) for x in ((_data.get('physical') or {}).get('ids') or []))
            if _school is None:
                _banned = _magic | _phys
            elif _school == 'magic':
                _banned = _phys
            else:
                _banned = _magic
            _keep2 = [g for g in items if g == 0 or (g not in _banned) or g in cur]"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('school filter now only bans opposite school exclusives')
