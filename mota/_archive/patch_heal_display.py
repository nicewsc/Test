p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    _prefix = "最优（锁定）" if _locked else "最优"
    return (1, _prefix + ": " + _label, str(d), "", ci_for(st, d), tag)"""
new = """    _prefix = "最优（锁定）" if _locked else "最优"
    _dtxt = ("+%d" % (-d)) if d < 0 else str(d)
    return (1, _prefix + ": " + _label, _dtxt, "", ci_for(st, d), tag)"""
assert old in s, 'gear label return missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('heal shown as +N')
