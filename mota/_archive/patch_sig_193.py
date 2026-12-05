p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = """ + '|Q' + ($game_variables[192] || 0).to_s"""
assert old in s, 'sig Q anchor'
new = old + """ + '|V' + ($game_variables[193].is_a?(Array) ? $game_variables[193].map { |x| (x.is_a?(Array) ? x.join('-') : x.to_s) }.join(',') : '0')"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('v193 added to signature')
