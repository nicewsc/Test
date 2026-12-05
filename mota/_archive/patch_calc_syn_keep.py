p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

# 1) 记住快照里的协同变量
old = """  $game_map = Game_Map.new
  begin"""
assert old in s, 'map init anchor'
new = """  $game_map = Game_Map.new
  _syn_saved = nil
  begin
    _syn_saved = [$game_variables[163], $game_variables[292]]
  rescue
  end
  begin"""
s = s.replace(old, new, 1)

# 2) 地图 setup 之后恢复
old2 = """    $game_map.setup(data[:map_id] || 1)
  rescue => e"""
assert old2 in s, 'setup1 anchor'
new2 = """    $game_map.setup(data[:map_id] || 1)
    begin
      if _syn_saved
        $game_variables[163] = _syn_saved[0]
        $game_variables[292] = _syn_saved[1]
      end
    rescue
    end
  rescue => e"""
s = s.replace(old2, new2, 1)

# 3) 请求里切换地图时也用快照值
old3 = """        if $game_map == nil || $game_map.map_id != mid2
          $game_map.setup(mid2)
        end"""
assert old3 in s, 'setup2 anchor'
new3 = """        if $game_map == nil || $game_map.map_id != mid2
          _syn2 = [$game_variables[163], $game_variables[292]] rescue nil
          $game_map.setup(mid2)
          if _syn2
            $game_variables[163] = _syn2[0]
            $game_variables[292] = _syn2[1]
          end
        end"""
s = s.replace(old3, new3, 1)
open(p, 'w', encoding='utf-8').write(s)
print('synergy vars preserved across map setup')
