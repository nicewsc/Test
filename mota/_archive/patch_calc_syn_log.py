p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """  _syn_saved = $dsh_syn"""
assert old in s
new = """  _syn_saved = $dsh_syn
  begin
    calc_log('SYN load=' + $dsh_syn.inspect.to_s)
  rescue
  end"""
s = s.replace(old, new, 1)

old2 = """          begin
            if $dsh_syn
              $game_variables[163] = $dsh_syn[0]
              $game_variables[292] = $dsh_syn[1]
            end
          rescue
          end
          pr0 = Enemy_property.new(eid, evid)"""
assert old2 in s
new2 = """          begin
            if $dsh_syn
              $game_variables[163] = $dsh_syn[0]
              $game_variables[292] = $dsh_syn[1]
            end
            calc_log('SYN eval=' + $dsh_syn.inspect.to_s + ' now=' + $game_variables[163].to_s)
          rescue
          end
          pr0 = Enemy_property.new(eid, evid)"""
s = s.replace(old2, new2, 1)
open(p, 'w', encoding='utf-8').write(s)
print('synergy logging added')
