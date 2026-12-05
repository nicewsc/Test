p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

start = s.find("            # 用游戏内求值给「当前 vs 模型最优」做最终裁决（带光环）")
assert start != -1
end = s.find("            # 实测校准系数", start)
assert end != -1
s = s[:start] + s[end:]
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('reverted game-side best adjudication')
