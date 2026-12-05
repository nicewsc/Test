p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """  $game_map = Game_Map.new
  begin
    $game_map.setup(data[:map_id] || 1)
    calc_log('WORLD map=' + data[:map_id].to_s + ' ev=' + ($game_map.events == nil ? 'nil' : $game_map.events.size.to_s))"""
assert old in s, 'setup block'
new = """  $game_map = Game_Map.new
  _syn_saved = nil
  begin
    _syn_saved = [$game_variables[163], $game_variables[292]]
  rescue
  end
  begin
    $game_map.setup(data[:map_id] || 1)
    begin
      if _syn_saved
        $game_variables[163] = _syn_saved[0]
        $game_variables[292] = _syn_saved[1]
      end
    rescue
    end
    calc_log('WORLD map=' + data[:map_id].to_s + ' ev=' + ($game_map.events == nil ? 'nil' : $game_map.events.size.to_s))"""
s = s.replace(old, new, 1)

old2 = """        if $game_map == nil || $game_map.map_id != mid2
          $game_map.setup(mid2)
        end"""
assert old2 in s, 'map switch'
new2 = """        if $game_map == nil || $game_map.map_id != mid2
          _syn2 = nil
          begin
            _syn2 = [$game_variables[163], $game_variables[292]]
          rescue
          end
          $game_map.setup(mid2)
          begin
            if _syn2
              $game_variables[163] = _syn2[0]
              $game_variables[292] = _syn2[1]
            end
          rescue
          end
        end"""
s = s.replace(old2, new2, 1)
open(p, 'w', encoding='utf-8').write(s)
print('synergy preserved across setup (both paths)')
