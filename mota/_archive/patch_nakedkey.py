p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

lines = s.split('\n')
idx = None
for i, line in enumerate(lines):
    if line.startswith('  sig = '):
        idx = i
        break
assert idx is not None, 'sig line missing'

new = """  naked = ''
  begin
    tmp = Marshal.load(base_actor)
    tmp.instance_variable_set(:@equip_id, [0, 0, 0, 0, 0, 0])
    naked = [tmp.str, tmp.dex, tmp.shield, tmp.atkspeed, tmp.miss,
             tmp.hprecover, tmp.sprecover, tmp.vampire, tmp.skilldam,
             tmp.armorbreak, tmp.level].join(',')
  rescue
    naked = ''
  end
  sig = ($game_map == nil ? 0 : $game_map.map_id).to_s + '|N' + naked + '|H' + ((a.hp * 50) / (a.maxhp > 0 ? a.maxhp : 1)).to_s"""
lines[idx] = new
s = '\n'.join(lines)
open(p, 'w', encoding='utf-8').write(s)
print('naked-stat cache key')
