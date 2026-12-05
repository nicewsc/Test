p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = """      sig = $game_map.map_id.to_s + '|' + $game_actors[1].equip_id.to_a.join(',') + '|' + $game_actors[1].str.to_s + '|' + $game_actors[1].dex.to_s + '|' + ($game_actors[1].hp / (($game_actors[1].maxhp / 500) > 5 ? ($game_actors[1].maxhp / 500) : 5)).to_s + '|K' + (($game_variables[183] || []).join(',')).to_s
      return if @dump_sig == sig && (Time.now.to_i - (@dump_time || 0) < 5)"""
new = """      sig = $game_map.map_id.to_s + '|' + $game_actors[1].equip_id.to_a.join(',') + '|' + $game_actors[1].str.to_s + '|' + $game_actors[1].dex.to_s + '|' + ($game_actors[1].hp / (($game_actors[1].maxhp / 500) > 5 ? ($game_actors[1].maxhp / 500) : 5)).to_s + '|K' + (($game_variables[183] || []).join(',')).to_s + '|A' + $game_variables[130].to_s + '|M' + (($game_variables[395].is_a?(Hash) && $game_variables[395][$game_map.map_id]) ? $game_variables[395][$game_map.map_id].size.to_s : '0')
      return if @dump_sig == sig && (Time.now.to_i - (@dump_time || 0) < 15)"""
if old in s:
    s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('world dump cadence 5s -> 15s + var130/mob table in sig')
else:
    print('anchor missing')
