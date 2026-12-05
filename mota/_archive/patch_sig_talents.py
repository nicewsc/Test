p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = """ + '|V' + ($game_variables[193].is_a?(Array) ? $game_variables[193].map { |x| (x.is_a?(Array) ? x.join('-') : x.to_s) }.join(',') : '0')"""
assert old in s, 'sig V anchor'
new = old + """ + '|W' + ($game_variables[226].is_a?(Array) ? $game_variables[226].inspect[0,199].to_s : $game_variables[226].to_s) + '|Y' + ($game_variables[181].is_a?(Array) ? $game_variables[181].inspect[0,199].to_s : '0')"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('talent/charge vars added to signature')
