import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = '''    _label = "  ".join(parts5)
    _lock = ""
    try:
        if os.path.exists(os.path.join(IO, "lock_first.flag")):
            _lock = "（锁定）"
    except Exception:
        pass
    return (1, "最优" + _lock + ": " + _label, str(d), "", ci_for(st, d), tag)'''
new = '''    _label = " ".join(parts5)
    _locked = False
    try:
        _locked = os.path.exists(os.path.join(IO, "lock_first.flag"))
    except Exception:
        pass
    _prefix = "锁定" if _locked else "最优"
    return (1, _prefix + ": " + _label, str(d), "", ci_for(st, d), tag)'''
assert old in s, 'gear label block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('compact lock label')
