p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

block = """    try:
        _vals = []
        for _ln in lines:
            if _ln.startswith('M|'):
                _pp = _ln.split('|')
                if len(_pp) > 2 and _pp[2].strip().lstrip('+').isdigit():
                    _v2 = int(_pp[2].replace('+', ''))
                    if abs(_v2) < 100000000:
                        _vals.append(_v2)
        if len(_vals) > 1:
            lines.insert(1, 'B|集火合计: %d（%d 只）' % (sum(_vals), len(_vals)))
    except Exception:
        pass
"""
assert block in s, 'misplaced focus block missing'
s = s.replace(block, '', 1)

new_block = """    try:
        _vals = []
        for _ln in wrapped:
            if _ln.startswith('M|'):
                _pp = _ln.split('|')
                if len(_pp) > 2 and _pp[2].strip().lstrip('+').isdigit():
                    _v2 = int(_pp[2].replace('+', ''))
                    if abs(_v2) < 100000000:
                        _vals.append(_v2)
        if len(_vals) > 1:
            wrapped.insert(1, 'B|集火合计: %d（%d 只）' % (sum(_vals), len(_vals)))
    except Exception:
        pass
    return wrapped"""

old_ret = """    return wrapped"""
assert old_ret in s, 'analyse return missing'
s = s.replace(old_ret, new_block, 1)
open(p, 'w', encoding='utf-8').write(s)
print('focus total moved to analyse')
