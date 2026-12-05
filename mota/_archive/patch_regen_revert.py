p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

blocks = []
blocks.append("""          begin
            _nr0 = ($game_actors[1].hprecover rescue 0).to_f - $game_variables[192].to_f
            if _nr0 < 0 && d0x >= 0
              _t0 = (pr0.instance_variable_get('@turncount') rescue 0).to_i
              d0x += (-_nr0 * _t0).to_i
            end
          rescue
          end
""")
blocks.append("""          begin
            _nr = ($game_actors[1].hprecover rescue 0).to_f - $game_variables[192].to_f
            calc_log('REG hpre=' + ($game_actors[1].hprecover rescue 'err').to_s + ' v192=' + $game_variables[192].to_s + ' nr=' + _nr.to_s)
            if _nr < 0 && d >= 0
              _t = (prx.instance_variable_get('@turncount') rescue 0).to_i
              d += (-_nr * _t).to_i
            end
          rescue
          end
""")
removed = 0
for b in blocks:
    if b in s:
        s = s.replace(b, '', 1)
        removed += 1
open(p, 'w', encoding='utf-8').write(s)
print('removed regen correction blocks:', removed)
