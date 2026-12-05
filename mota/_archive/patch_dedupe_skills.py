p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """                            # 游戏允许部分技能重复摆放，不再排除相同技能
                            pairs.append((i, a, j, b))"""
new = """                            # 同一技能不能摆两次（游戏里不合法）
                            if a == b:
                                continue
                            pairs.append((i, a, j, b))"""
assert old in s, 'pair duplicate anchor'
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('duplicate skill pairs skipped')
