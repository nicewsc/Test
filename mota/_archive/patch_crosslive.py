p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

helper = '''
def cross_exact_map():
    """读取 helper/io/dsh_cross.txt：eid -> 精确伤害。"""
    out = {}
    path = os.path.join(IO, 'dsh_cross.txt')
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.strip().split('|')
                if len(parts) != 2:
                    continue
                try:
                    out[int(parts[0])] = int(parts[1])
                except ValueError:
                    continue
    except OSError:
        pass
    return out

'''
anchor = 'def gear_recs():'
assert anchor in s
s = s.replace(anchor, helper + '\n' + anchor, 1)

old = """                    if eid3 in _recs:
                        dmg3 = _recs[eid3][2]
                    elif eid3 in exact:
                        dmg3 = exact[eid3][0]"""
new = """                    if eid3 in _cross:
                        dmg3 = _cross[eid3]
                    elif eid3 in _recs:
                        dmg3 = _recs[eid3][2]
                    elif eid3 in exact:
                        dmg3 = exact[eid3][0]"""
assert old in s, 'cross dmg block missing'
s = s.replace(old, new, 1)

old2 = """    _recs = gear_recs()
    # multi-hop cross-map using cached monsters"""
new2 = """    _recs = gear_recs()
    _cross = cross_exact_map()
    # multi-hop cross-map using cached monsters"""
assert old2 in s, 'cross anchor missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('panel uses cross exact results')
