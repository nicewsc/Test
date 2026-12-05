p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\monitor_windows.py'
s = open(p, encoding='utf-8').read()
old = "        if not exe.lower().endswith('game.exe'):\n            return True"
new = "        if exe.lower().endswith('explorer.exe'):\n            return True"
assert old in s
s = s.replace(old, new, 1)
s = s.replace('DURATION = 900', 'DURATION = 300', 1)
open(p, 'w', encoding='utf-8').write(s)
print('watch all processes')
