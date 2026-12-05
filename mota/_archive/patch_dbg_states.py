p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """            buf.push('v163=' + $game_variables[163].to_s)"""
assert old in s
new = """            buf.push('v163=' + $game_variables[163].to_s)
            begin
              buf.push('mstates=' + $game_actors[1].states.inspect.to_s)
              buf.push('matk=' + $game_actors[1].atk.to_s)
              buf.push('mdefv=' + $game_actors[1].pdef.to_s)
              buf.push('mmiss=' + $game_actors[1].miss.to_s)
            rescue
            end"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('debug prints actor states/stats')
