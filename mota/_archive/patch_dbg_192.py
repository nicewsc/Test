p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """            buf.push('v163=' + $game_variables[163].to_s)"""
assert old in s
new = """            buf.push('v163=' + $game_variables[163].to_s)
            buf.push('v192=' + $game_variables[192].to_s)
            buf.push('v232=' + $game_variables[232].inspect.to_s)"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('debug prints v192/v232')
