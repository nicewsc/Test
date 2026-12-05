p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gen_skill_types.py'
s = open(p, encoding='utf-8').read()

old = """    monster[str(sid)] = '???' if sid in (212, 187, 149) else monster_type(scope)
    player[str(sid)] = player_type(scope)"""
assert old in s, 'classify anchor'
new = """    _is_summon = ('召唤' in name) or ('召唤' in str(row.get('description') or ''))
    if _is_summon:
        monster[str(sid)] = '召唤'
        player[str(sid)] = '召唤'
    else:
        monster[str(sid)] = '???' if sid in (212, 187, 149) else monster_type(scope)
        player[str(sid)] = player_type(scope)"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('summon category added to generator')

p2 = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p2, 'rb').read()
t = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')
old2 = '''for _type in ("光环", "主动", "支援", "被动", "???")'''
assert old2 in t, 'order anchor'
new2 = '''for _type in ("光环", "召唤", "主动", "支援", "被动", "???")'''
open(p2, 'wb').write(t.replace(old2, new2, 1).encode('utf-8', 'surrogateescape'))
print('panel order includes summon')
