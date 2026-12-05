p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """        out = []
        try:
            with open(RESP, encoding='utf-8', errors='replace') as f:
                for line in f:
                    parts = line.strip().split('|')
                    if len(parts) < 4:
                        continue"""
new = """        out = []
        try:
            # 结果可能还没写完：条数不足时稍等重读
            for _try in range(3):
                out = []
                with open(RESP, encoding='utf-8', errors='replace') as f:
                    for line in f:
                        parts = line.strip().split('|')
                        if len(parts) < 4:
                            continue"""
assert old in s, 'ask parse head missing'
s = s.replace(old, new, 1)

old2 = """                    tag = parts[4] if len(parts) > 4 else ''
                    out.append((eid, tag, ids, dmg))
                    try:
                        _log_sample(st, eid, ids, tag, dmg)
                    except Exception:
                        pass"""
new2 = """                        tag = parts[4] if len(parts) > 4 else ''
                        out.append((eid, tag, ids, dmg))
                        try:
                            _log_sample(st, eid, ids, tag, dmg)
                        except Exception:
                            pass
                if len(out) >= len(lines):
                    break
                time.sleep(0.15)"""
assert old2 in s, 'ask parse body missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('partial response retry added')
