import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """      if tag == 'd'"""
new = """      if tag == 'e'
        begin
          $game_actors[1] = Marshal.load(base_actor)
          a2 = $game_actors[1]
          saved2 = equip_apply(a2, arr)
          buf2 = []
          ['atk', 'pdef', 'mdef', 'agi', 'hit', 'eva', 'maxhp', 'maxsp',
           'str', 'dex', 'int'].each do |stn|
            begin
              buf2.push(stn + '=' + a2.send(stn).to_s)
            rescue
            end
          end
          equip_restore(a2, saved2)
          out.push(eid.to_s + '|' + evid.to_s + '|' + arr.join(',') + '|' + buf2.join(',') + '|' + tag)
        rescue => e
          out.push(eid.to_s + '|' + evid.to_s + '|' + arr.join(',') + '|ERR ' + e.message.to_s + '|' + tag)
        end
        next
      end
      if tag == 'd'"""
assert old in s, 'debug tag anchor missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('equip stat tag added')
