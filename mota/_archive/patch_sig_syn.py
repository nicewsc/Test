p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = "|M' + (($game_variables[395].is_a?(Hash) && $game_variables[395][$game_map.map_id]) ? $game_variables[395][$game_map.map_id].size.to_s : '0')"
assert old in s, 'sig anchor'
new = old + " + '|S' + $game_variables[163].to_s + '|T' + $game_variables[292].to_s"
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('world sig now includes synergy vars 163/292')
