p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = '    return (1, _prefix + ": " + _label, str(d), "", ci_for(st, d), tag)'
new = '''    _spark = ""
    try:
        if cur_dmg is not None:
            _delta = int(d) - int(cur_dmg)
            if _delta:
                _spark = "%+d" % _delta
    except (TypeError, ValueError):
        _spark = ""
    return (1, _prefix + ": " + _label, str(d), _spark, ci_for(st, d), tag)'''
assert old in s, 'return line missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('delta added')
