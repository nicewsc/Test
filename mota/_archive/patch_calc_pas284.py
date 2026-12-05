p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """def passive_apply(pas)
  return nil if pas == nil
  old = [$game_switches[69], $game_switches[206]]
  v = (pas == 1)
  $game_switches[69] = v
  $game_switches[206] = v
  old
end"""
new = """def passive_apply(pas)
  return nil if pas == nil
  # 新协议：pas 直接是「生效被动技能 id」（226/227），写变量 284
  if pas > 200
    old = nil
    begin
      old = [$game_variables[284]]
      $game_variables[284] = pas
    rescue
    end
    return [:var284, old]
  end
  old = [$game_switches[69], $game_switches[206]]
  v = (pas == 1)
  $game_switches[69] = v
  $game_switches[206] = v
  old
end"""
assert old in s, 'passive_apply anchor'
s = s.replace(old, new, 1)

old2 = """def passive_restore(old)
  return if old == nil
  $game_switches[69] = old[0]
  $game_switches[206] = old[1]
end"""
new2 = """def passive_restore(old)
  return if old == nil
  if old.is_a?(Array) && old[0] == :var284
    begin
      $game_variables[284] = old[1][0]
    rescue
    end
    return
  end
  $game_switches[69] = old[0]
  $game_switches[206] = old[1]
end"""
assert old2 in s, 'passive_restore anchor'
s = s.replace(old2, new2, 1)
open(p, 'w', encoding='utf-8').write(s)
print('CALC passive now sets var284')
