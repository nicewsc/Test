p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """            buf.push('v130=' + $game_variables[130].inspect.to_s)
            buf.push('v130b=' + $game_variables[130].to_s)"""
assert old in s, 'v130 anchor'
new = """            buf.push('v130=' + $game_variables[130].inspect.to_s)
            buf.push('v130b=' + $game_variables[130].to_s)
            buf.push('v163=' + $game_variables[163].to_s)
            buf.push('v292=' + $game_variables[292].to_s)"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('debug prints synergy vars')
