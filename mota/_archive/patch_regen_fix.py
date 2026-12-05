p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

# 1) 缓存键加入 v192（灼伤/回血削减）
old_key = """    key = sig + '|' + eid.to_s + '|' + evid.to_s + '|' + arr.join(',') + '|' + tag + '|P' + (pas == nil ? '-' : pas.to_s) + '|G' + (chrgs == nil ? '-' : chrgs.flatten.join('-'))"""
assert old_key in s, 'key anchor'
new_key = old_key + """ + '|R' + ($game_variables[192] || 0).to_s"""
s = s.replace(old_key, new_key, 1)

# 2) 两条求值路径都加修正
old1 = """          d0x = pr0.got_damage"""
assert old1 in s, 'd0 anchor'
new1 = """          d0x = pr0.got_damage
          begin
            _nr0 = ($game_actors[1].hprecover rescue 0).to_f - $game_variables[192].to_f
            if _nr0 < 0 && d0x >= 0
              _t0 = (pr0.instance_variable_get('@turncount') rescue 0).to_i
              d0x += (-_nr0 * _t0).to_i
            end
          rescue
          end"""
s = s.replace(old1, new1, 1)

old2 = """          d = prx.got_damage"""
assert old2 in s, 'd anchor'
new2 = """          d = prx.got_damage
          begin
            _nr = ($game_actors[1].hprecover rescue 0).to_f - $game_variables[192].to_f
            if _nr < 0 && d >= 0
              _t = (prx.instance_variable_get('@turncount') rescue 0).to_i
              d += (-_nr * _t).to_i
            end
          rescue
          end"""
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('regen penalty correction added')
