p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

import re
lines = s.split('\n')
for i, line in enumerate(lines):
    if line.startswith('  sig = '):
        lines[i] = ("  sig = ($game_map == nil ? 0 : $game_map.map_id).to_s + '|L' + a.level.to_s + "
                    "'|C' + (a.class_id rescue 0).to_s + '|H' + "
                    "((a.hp * 50) / (a.maxhp > 0 ? a.maxhp : 1)).to_s")
        break
else:
    raise SystemExit('sig line missing')

s = '\n'.join(lines)
open(p, 'w', encoding='utf-8').write(s)
print('hp bucket coarse (0..50)')
