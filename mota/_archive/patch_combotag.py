p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """      else
        $game_variables[183] = saved_combo.clone
      end"""
new = """      elsif tag[0, 1] == 'c'
        # c<slot0>,<slot1>,...  -1 表示保留当前值
        raw = tag[1..-1].to_s.split(',')
        base3 = saved_combo.clone
        base3 = [] if base3.nil?
        while base3.size < 10
          base3.push(0)
        end
        combo2 = []
        i3 = 0
        while i3 < 10
          v3 = i3 < raw.size ? raw[i3].to_i : -1
          combo2.push(v3 >= 0 ? v3 : (base3[i3] || 0))
          i3 += 1
        end
        seen = {}
        i4 = 0
        while i4 < combo2.size
          s4 = combo2[i4]
          if s4 > 0
            if seen[s4]
              combo2[i4] = 0
            else
              seen[s4] = true
            end
          end
          i4 += 1
        end
        $game_variables[183] = combo2
      else
        $game_variables[183] = saved_combo.clone
      end"""
assert old in s, 'tag else block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('combo tag c<...> added')
