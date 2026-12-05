p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    try:
        _vals = []
        for _ln in wrapped:"""
new = """    try:
        _focus = False
        for _d3, _p3, _e3, _g3 in found:
            for _nm3, _tp3 in (SKILLS.get(str(_e3)) or []):
                if '集火' in str(_nm3) or '集火' in str(_tp3):
                    _focus = True
                    break
            if _focus:
                break
        _vals = []
        for _ln in wrapped:"""
assert old in s, 'focus block head missing'
s = s.replace(old, new, 1)

old2 = """        if len(_vals) > 1:
            wrapped.insert(1, 'B|集火合计: %d（%d 只）' % (sum(_vals), len(_vals)))"""
new2 = """        if _focus and len(_vals) > 1:
            wrapped.insert(1, 'B|集火合计: %d（%d 只）' % (sum(_vals), len(_vals)))"""
assert old2 in s, 'focus insert condition missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('focus total only when focus monster present')
