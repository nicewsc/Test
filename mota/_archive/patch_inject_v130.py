import os

A = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'
p = os.path.join(A, 'inject_state5.py')
s = open(p, encoding='utf-8').read()

anchor = "data[:vars] = $game_variables"
assert anchor in s, 'vars dump line missing'
if 'data[:v130]' not in s:
    s = s.replace(anchor, anchor + "\n  data[:v130] = $game_variables[130]", 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('state exports v130')
else:
    print('already')
