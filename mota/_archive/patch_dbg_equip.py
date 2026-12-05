p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """      if tag == 'd'
        begin
          pr2 = Enemy_property.new(eid, evid)"""
new = """      if tag == 'd'
        begin
          $game_actors[1] = Marshal.load(base_actor)
          _a = $game_actors[1]
          _saved = equip_apply(_a, arr)
          pr2 = Enemy_property.new(eid, evid)"""
assert old in s, 'debug branch head missing'
s = s.replace(old, new, 1)

old2 = """          out.push(eid.to_s + '|' + evid.to_s + '|' + buf.join(' ;; ') + '|0')
        rescue => e"""
new2 = """          equip_restore(_a, _saved)
          out.push(eid.to_s + '|' + evid.to_s + '|' + buf.join(' ;; ') + '|0')
        rescue => e"""
assert old2 in s, 'debug branch tail missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('debug branch now applies equipment')
