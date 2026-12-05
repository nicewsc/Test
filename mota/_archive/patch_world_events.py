import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = "  data[:vars] = $game_variables"
new = """  data[:vars] = $game_variables
  begin
    evh = {}
    $game_map.events.each do |eid2, ev2|
      hh = {}
      ev2.instance_variables.each do |iv|
        next if ['@event', '@map', '@move_route', '@pattern', '@direction',
                 '@tile_id', '@through', '@character_name', '@character_hue',
                 '@opacity', '@blend_type', '@animation_id', '@move_speed',
                 '@walk_anime', '@step_anime', '@direction_fix', '@priority_type'].include?(iv.to_s)
        v = ev2.instance_variable_get(iv)
        if v.is_a?(Numeric) || v.is_a?(String) || v == true || v == false
          hh[iv.to_s] = v
        end
      end
      evh[eid2] = hh
    end
    data[:events] = evh
  rescue
  end"""

assert old in s, 'vars dump anchor missing'
if 'data[:events]' not in s:
    s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('event export added')
else:
    print('already')
