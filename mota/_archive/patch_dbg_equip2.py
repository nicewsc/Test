p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """          $game_actors[1] = Marshal.load(base_actor)
          _a = $game_actors[1]
          _saved = equip_apply(_a, arr)"""
new = """          _a = $game_actors[1]
          _saved = equip_apply(_a, arr)"""
assert old in s, 'debug equip block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('debug uses current actor like eval branch')
