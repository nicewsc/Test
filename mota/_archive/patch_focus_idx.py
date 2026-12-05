p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """                if len(_pp) > 3 and _pp[3].strip().lstrip('+').isdigit():
                    _v2 = int(_pp[3].replace('+', ''))
                    if abs(_v2) < 100000000:
                        _vals.append(_v2)"""
new = """                if len(_pp) > 2 and _pp[2].strip().lstrip('+').isdigit():
                    _v2 = int(_pp[2].replace('+', ''))
                    if abs(_v2) < 100000000:
                        _vals.append(_v2)"""
assert old in s, 'focus parse index missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('focus parse fixed (dmg at index 2)')
