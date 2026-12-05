p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\rebuild_calc_scripts.py'
s = open(p, encoding='utf-8').read()

old = """    if _PAT_A not in _code and _PAT_B not in _code:
        continue
    _txt = _code.decode('utf-8', 'replace')"""
assert old in s, 'decode anchor'
new = """    _txt = _code.decode('utf-8', 'replace')
    if _PAT_A not in _txt and _PAT_B not in _txt:
        continue"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('rebuild decode fixed')
