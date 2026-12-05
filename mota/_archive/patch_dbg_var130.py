import os

A = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'
p = os.path.join(A, 'calc_server2.rb.txt')
s = open(p, encoding='utf-8').read()

old = """          equip_restore(_a, _saved)
          out.push(eid.to_s + '|' + evid.to_s + '|' + buf.join(' ;; ') + '|0')"""
new = """          equip_restore(_a, _saved)
          begin
            buf.push('v130=' + $game_variables[130].inspect.to_s)
            buf.push('v130b=' + $game_variables[130].to_s)
          rescue
          end
          out.push(eid.to_s + '|' + evid.to_s + '|' + buf.join(' ;; ') + '|0')"""
assert old in s, 'debug tail missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('debug outputs var130')
