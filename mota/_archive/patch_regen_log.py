p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """          begin
            _nr = ($game_actors[1].hprecover rescue 0).to_f - $game_variables[192].to_f"""
assert old in s
new = """          begin
            _nr = ($game_actors[1].hprecover rescue 0).to_f - $game_variables[192].to_f
            calc_log('REG hpre=' + ($game_actors[1].hprecover rescue 'err').to_s + ' v192=' + $game_variables[192].to_s + ' nr=' + _nr.to_s)"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('regen debug log added')
