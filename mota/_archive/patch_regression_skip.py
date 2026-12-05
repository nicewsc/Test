p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\regression.py'
s = open(p, encoding='utf-8').read()

old = """    rows = read_rows()
    ctx_now = {}"""
new = """    rows = read_rows()
    cur_eids = set()
    try:
        with open(os.path.join(IO, 'dsh_mobcur.txt'), encoding='utf-8') as f:
            for ln in f:
                p2 = ln.strip().split('|')
                if len(p2) >= 2 and p2[0].isdigit():
                    cur_eids.add(int(p2[0]))
    except OSError:
        pass
    ctx_now = {}"""
assert old in s, 'run head missing'
s = s.replace(old, new, 1)

old2 = """        if cur is None:
            print('eid %-4s  panel missing (用例记录的 panel=%s, game=%s)'
                  % (eid, c.get('panel'), game))"""
new2 = """        if cur is None:
            if cur_eids and eid not in cur_eids:
                print('eid %-4s  SKIP (monster not on current map)' % eid)
                continue
            print('eid %-4s  panel missing (用例记录的 panel=%s, game=%s)'
                  % (eid, c.get('panel'), game))"""
assert old2 in s, 'missing panel block missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('regression skips absent monsters')
