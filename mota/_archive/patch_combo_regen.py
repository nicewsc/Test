p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = ("sig = $game_map.map_id.to_s + '|' + $game_actors[1].equip_id.to_a.join(',') + '|' "
       "+ $game_actors[1].str.to_s + '|' + $game_actors[1].dex.to_s + '|' "
       "+ ($game_actors[1].hp / (($game_actors[1].maxhp / 500) > 5 ? ($game_actors[1].maxhp / 500) : 5)).to_s")
new = old + " + '|K' + (($game_variables[183] || []).join(',')).to_s"
assert old in s, 'dump_world sig missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('combo added to snapshot signature')

# live：只显示回蓝
lp = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
t = open(lp, encoding='utf-8').read()
old2 = """    if sp > 0:
        return "(-%d)" % sp
    if sp < 0:
        return "(+%d)" % (-sp)
    return "" """
new2 = """    if sp < 0:
        return "(+%d)" % (-sp)
    return "" """
assert old2 in t, 'mana suffix block missing'
t = t.replace(old2, new2, 1)
open(lp, 'w', encoding='utf-8').write(t)
print('panel shows regen only')
