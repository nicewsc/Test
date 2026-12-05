p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """      old = [$game_variables[284], $game_switches[206]]
      $game_variables[284] = pas
      $game_switches[206] = (pas == 226)"""
new = """      old = [$game_variables[284]]
      $game_variables[284] = pas"""
assert old in s, 'apply anchor'
s = s.replace(old, new, 1)

old2 = """      $game_variables[284] = old[1][0]
      $game_switches[206] = old[1][1]"""
new2 = """      $game_variables[284] = old[1][0]"""
assert old2 in s, 'restore anchor'
s = s.replace(old2, new2, 1)
open(p, 'w', encoding='utf-8').write(s)
print('reverted switch206 change')
