p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """  $game_map = Game_Map.new
  $dsh_syn = nil"""
assert old in s, 'syn init anchor'
new = """  $dsh_syn163 = nil
  begin
    $dsh_syn163 = data[:vars][163]
  rescue
  end
  $game_map = Game_Map.new
  $dsh_syn = nil"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('calc stores snapshot synergy for new_enemy patch')
