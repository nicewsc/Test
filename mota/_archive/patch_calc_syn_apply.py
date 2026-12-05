p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

# 在 load_world 里记下快照的协同值（最终值）
old = """  $game_map = Game_Map.new
  _syn_saved = nil"""
assert old in s, 'init anchor'
new = """  $game_map = Game_Map.new
  $dsh_syn = nil
  begin
    $dsh_syn = [$game_variables[163], $game_variables[292]]
  rescue
  end
  _syn_saved = $dsh_syn"""
s = s.replace(old, new, 1)

# 三处 Enemy_property.new 前恢复
old2 = "          pr2 = Enemy_property.new(eid, evid)"
assert old2 in s
new2 = """          begin
            if $dsh_syn
              $game_variables[163] = $dsh_syn[0]
              $game_variables[292] = $dsh_syn[1]
            end
          rescue
          end
          pr2 = Enemy_property.new(eid, evid)"""
s = s.replace(old2, new2, 1)

for name in ('pr0', 'prx'):
    oldx = "          %s = Enemy_property.new(eid, evid)" % name
    assert oldx in s, name
    newx = """          begin
            if $dsh_syn
              $game_variables[163] = $dsh_syn[0]
              $game_variables[292] = $dsh_syn[1]
            end
          rescue
          end
          %s = Enemy_property.new(eid, evid)""" % name
    s = s.replace(oldx, newx, 1)

open(p, 'w', encoding='utf-8').write(s)
print('synergy re-applied before each battle simulation')
