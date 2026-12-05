p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """  sig = ($game_map == nil ? 0 : $game_map.map_id).to_s + '|L' + a.level.to_s + '|C' + (a.class_id rescue 0).to_s + '|H' + ((a.hp * 50) / (a.maxhp > 0 ? a.maxhp : 1)).to_s"""
new = """  sig = 'V3|' + ($game_map == nil ? 0 : $game_map.map_id).to_s + '|L' + a.level.to_s + '|C' + (a.class_id rescue 0).to_s + '|H' + ((a.hp * 50) / (a.maxhp > 0 ? a.maxhp : 1)).to_s
  begin
    sig += '|S' + [a.atk, a.pdef, a.mdef, a.str, a.dex, a.int, a.agi].join(',')
    sig += '|K' + (a.skills || []).join(',')
  rescue
  end"""
assert old in s, 'cache sig line missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('cache signature extended (V3 + stats + skills)')
