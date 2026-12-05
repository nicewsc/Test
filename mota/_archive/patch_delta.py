p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    _prefix = "最优（锁定）" if _locked else "最优"
    return (1, _prefix + ": " + _label, str(d), "", ci_for(st, d), tag)"""
new = """    _prefix = "最优（锁定）" if _locked else "最优"
    _spark = ""
    try:
        if cur_dmg is not None:
            _delta = int(d) - int(cur_dmg)
            if _delta:
                _spark = "%+d" % _delta
    except (TypeError, ValueError):
        _spark = ""
    return (1, _prefix + ": " + _label, str(d), _spark, ci_for(st, d), tag)"""
assert old in s, 'gear label return missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('damage delta shown next to best')
