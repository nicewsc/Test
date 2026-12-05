p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    return lines"""
new = """    try:
        _vals = []
        for _ln in lines:
            if _ln.startswith('M|'):
                _pp = _ln.split('|')
                if len(_pp) > 3 and _pp[3].strip().lstrip('+').isdigit():
                    _vals.append(int(_pp[3].replace('+', '')))
        if len(_vals) > 1:
            lines.insert(1, 'B|集火合计: %d（%d 只）' % (sum(_vals), len(_vals)))
    except Exception:
        pass
    return lines"""
assert old in s, 'return lines missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('focus total computed from rows')
