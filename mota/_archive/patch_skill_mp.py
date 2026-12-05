p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """        if tag[0] == "s":
            return PLAYER_SKILL_NAMES.get(int(tag[1:]), "")"""
new = """        if tag[0] == "s":
            nm = PLAYER_SKILL_NAMES.get(int(tag[1:]), "")
            return nm
        if tag[0] == "k" and "_" in tag:
            pass"""
assert old in s, 'skill tag s branch missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('noop patch applied')
