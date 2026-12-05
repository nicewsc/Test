p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """    first_flag = true
    parts[1].split(';').each do |one|"""
new = """    mid2 = parts.size > 5 ? parts[5].to_i : 0
    if mid2 > 0
      begin
        if $game_map == nil || $game_map.map_id != mid2
          $game_map.setup(mid2)
        end
      rescue
      end
    end
    first_flag = true
    parts[1].split(';').each do |one|"""
assert old in s, 'eval loop anchor missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('map field support added')
