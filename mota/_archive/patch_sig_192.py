p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = """ + '|B' + ($game_variables[232].is_a?(Array) ? $game_variables[232].map { |b| b[0].to_s + ':' + b[2].to_s }.join(',') : '0')"""
assert old in s, 'sig B anchor'
new = old + """ + '|Q' + ($game_variables[192] || 0).to_s"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('v192 added to world signature')
