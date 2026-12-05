import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    _prefix = "最优（锁定）" if _locked else "最优\""""
new = """    _prefix = "最优（锁定）" if _locked else "最优"
    try:
        _age = time.time() - os.path.getmtime(os.path.join(IO, "dsh_gear.txt"))
        if _age > 180:
            _prefix = _prefix + "（旧）"
    except Exception:
        pass"""
assert old in s, 'gear prefix anchor missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('stale marker added')
