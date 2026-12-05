p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old1 = """                    _rev = int(parts[5]) if len(parts) > 5 and parts[5].strip().isdigit() else 0
                    rows[int(parts[0])] = (int(parts[1]), [int(x) for x in parts[2].split(",") if x != ""], int(parts[3]), parts[4] if len(parts) > 4 else "", _rev)"""
new1 = """                    _rev = int(parts[5]) if len(parts) > 5 and parts[5].strip().isdigit() else 0
                    try:
                        _pas = int(parts[6]) if len(parts) > 6 and parts[6].strip().lstrip("-").isdigit() else -1
                    except (TypeError, ValueError):
                        _pas = -1
                    rows[int(parts[0])] = (int(parts[1]), [int(x) for x in parts[2].split(",") if x != ""], int(parts[3]), parts[4] if len(parts) > 4 else "", _rev, _pas)"""
assert old1 in s, 'parse'
s = s.replace(old1, new1, 1)

old2 = """    base, ids, d, tag = rec[:4]"""
new2 = """    base, ids, d, tag = rec[:4]
    _rowpas = rec[5] if len(rec) > 5 else -1"""
assert old2 in s, 'unpack'
s = s.replace(old2, new2, 1)

old3 = """    _prefix = "锁定（已锁首格）" if _locked else "最优\""""
new3 = """    _prefix = "锁定（已锁首格）" if _locked else "最优"
    try:
        _sw = "," + str(st.get("switches") or "").strip(",") + ","
        _curpas = 1 if ",69," in _sw else 0
        if _rowpas is not None and int(_rowpas) >= 0 and int(_rowpas) != _curpas:
            _prefix = "换被动 " + _prefix
    except (TypeError, ValueError):
        pass"""
assert old3 in s, 'prefix'
s = s.replace(old3, new3, 1)

open(p, 'w', encoding='utf-8').write(s)
print('panel shows passive switch hint')
