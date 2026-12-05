p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\regression.py'
s = open(p, encoding='utf-8').read()

old = """    rows = read_rows()
    cur_eids = set()
    try:
        with open(os.path.join(IO, 'dsh_mobcur.txt'), encoding='utf-8') as f:
            for ln in f:
                p2 = ln.strip().split('|')
                if len(p2) >= 2 and p2[0].isdigit():
                    cur_eids.add(int(p2[0]))
    except OSError:
        pass"""
new = """    rows = read_rows()
    cur_vals = {}
    try:
        with open(os.path.join(IO, 'dsh_mobcur.txt'), encoding='utf-8') as f:
            for ln in f:
                p2 = ln.strip().split('|')
                if len(p2) >= 4 and p2[0].isdigit():
                    try:
                        cur_vals[int(p2[0])] = int(float(p2[3]))
                    except ValueError:
                        continue
    except OSError:
        pass
    cur_eids = set(cur_vals)
    for _e, (_b, _d) in rows.items():
        cur_vals.setdefault(_e, _b)"""
assert old in s, 'run read block missing'
s = s.replace(old, new, 1)

old2 = """        cur = rows.get(eid, (None, None))[0]"""
new2 = """        cur = cur_vals.get(eid)"""
assert old2 in s, 'cur lookup missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('regression uses panel current value')
