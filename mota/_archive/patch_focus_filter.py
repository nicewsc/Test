p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """                if len(_pp) > 3 and _pp[3].strip().lstrip('+').isdigit():
                    _vals.append(int(_pp[3].replace('+', '')))"""
new = """                if len(_pp) > 3 and _pp[3].strip().lstrip('+').isdigit():
                    _v2 = int(_pp[3].replace('+', ''))
                    if abs(_v2) < 100000000:
                        _vals.append(_v2)"""
assert old in s, 'focus value parse missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('focus total filters sentinel values')
