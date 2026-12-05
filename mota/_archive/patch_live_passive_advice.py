p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        try:
            with open(os.path.join(IO, 'dsh_charge.txt'), encoding='utf-8', errors='replace') as _cf:"""
new = """        try:
            with open(os.path.join(IO, 'dsh_passive.txt'), encoding='utf-8', errors='replace') as _pf:
                for _pl in _pf:
                    _pp = _pl.strip().split('|')
                    if len(_pp) >= 4 and _pp[0].isdigit():
                        _pmap[(int(_pp[0]), int(_pp[1]))] = (int(_pp[2]), int(_pp[3]))
        except OSError:
            pass
        try:
            with open(os.path.join(IO, 'dsh_charge.txt'), encoding='utf-8', errors='replace') as _cf:"""
assert old in s, 'charge read anchor'
s = s.replace(old, new, 1)

old2 = """    _cmap = {}
    detail = found[:2]"""
new2 = """    _cmap = {}
    _pmap = {}
    detail = found[:2]"""
assert old2 in s
s = s.replace(old2, new2, 1)

old3 = """            _ck = (_cmap.get((int(eid), int(_ev))) if _ev is not None else None)"""
new3 = """            _pk = (_pmap.get((int(eid), int(_ev))) if _ev is not None else None)
            if _pk is not None:
                lines.append("D|被动: 建议切换（受伤 %d）" % _pk[1])
            _ck = (_cmap.get((int(eid), int(_ev))) if _ev is not None else None)"""
assert old3 in s, 'charge hint anchor'
s = s.replace(old3, new3, 1)

open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('panel shows passive advice')
