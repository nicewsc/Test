p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """  if pas > 200
    old = nil
    begin
      old = [$game_variables[284]]
      $game_variables[284] = pas
    rescue
    end
    return [:var284, old]
  end"""
new = """  if pas > 200
    old = nil
    begin
      old = [$game_variables[284], $game_switches[206]]
      $game_variables[284] = pas
      $game_switches[206] = (pas == 226)
    rescue
    end
    return [:var284, old]
  end"""
assert old in s, 'pas>200 anchor'
s = s.replace(old, new, 1)

old2 = """  if old.is_a?(Array) && old[0] == :var284
    begin
      $game_variables[284] = old[1][0]
    rescue
    end
    return
  end"""
new2 = """  if old.is_a?(Array) && old[0] == :var284
    begin
      $game_variables[284] = old[1][0]
      $game_switches[206] = old[1][1]
    rescue
    end
    return
  end"""
assert old2 in s, 'restore anchor'
s = s.replace(old2, new2, 1)
open(p, 'w', encoding='utf-8').write(s)
print('passive now sets var284 + switch206')
