p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old1 = """    return if (@tick % 20) != 0
    a = $game_actors[1]
    p = []"""
new1 = """    return if (@tick % 20) != 0
    a = $game_actors[1]
    _sig2 = $game_map.map_id.to_s + '|' + $game_player.x.to_s + '|' + $game_player.y.to_s + '|' + a.hp.to_s + '|' + a.sp.to_s + '|' + a.equip_id.join(',') + '|' + (($game_variables[183] || []).join(',')) + '|' + $game_party.gold.to_s
    if @state_sig2 == _sig2 && (Time.now.to_f - (@state_time || 0) < 2.0)
      return
    end
    @state_sig2 = _sig2
    @state_time = Time.now.to_f
    p = []"""
assert old1 in s, 'state start anchor missing'
if '_sig2' not in s:
    s = s.replace(old1, new1, 1)

old2 = """    begin
      f = File.open(PATH, 'wb')
      f.write(body)
      f.close
    rescue
    end"""
new2 = """    begin
      if @last_body != body
        @last_body = body
        f = File.open(PATH, 'wb')
        f.write(body)
        f.close
      end
    rescue
    end"""
assert old2 in s, 'state write anchor missing'
if '@last_body' not in s:
    s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('state export guard added:', '_sig2' in s, '@last_body' in s)
