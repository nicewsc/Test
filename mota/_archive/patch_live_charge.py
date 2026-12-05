p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        bg = None if not SHOW_BEST else (gear_file_line(st, eid, dmg, _ev) or bestgear_line(st, eid, dmg))"""
assert old in s, 'bg anchor'

new = """        try:
            with open(os.path.join(IO, 'dsh_charge.txt'), encoding='utf-8', errors='replace') as _cf:
                for _cl in _cf:
                    _cp = _cl.strip().split('|')
                    if len(_cp) >= 4 and _cp[0].isdigit():
                        _cmap[(int(_cp[0]), int(_cp[1]))] = (int(_cp[2]), int(_cp[3]))
        except OSError:
            pass
        bg = None if not SHOW_BEST else (gear_file_line(st, eid, dmg, _ev) or bestgear_line(st, eid, dmg))"""
s = s.replace(old, new, 1)

# 初始化 _cmap（放在 detail 循环之前）
old2 = """    detail = found[:2]"""
assert old2 in s
new2 = """    _cmap = {}
    detail = found[:2]"""
s = s.replace(old2, new2, 1)

# 在 G 行之后追加充能提示
old3 = """            if bg[0] == 0 and dmg is not None:"""
assert old3 in s
new3 = """            _ck = (_cmap.get((int(eid), int(_ev))) if _ev is not None else None)
            if _ck is not None:
                _stv, _cdmg = _ck
                lines.append("D|充能: 建议%s（受伤 %d）" % ("开启" if _stv == -1 else "关闭", _cdmg))
            if bg[0] == 0 and dmg is not None:"""
s = s.replace(old3, new3, 1)

open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('panel shows charge advice')
