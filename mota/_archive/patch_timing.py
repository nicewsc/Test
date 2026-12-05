p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

# 1) ask 记录耗时
old = """    def ask(lines, timeout=25.0):
        seq = 'SEQ %d' % time.time_ns()"""
new = """    _timings = []

    def ask(lines, timeout=25.0, label=''):
        _t0 = time.time()
        seq = 'SEQ %d' % time.time_ns()"""
assert old in s, 'ask def missing'
s = s.replace(old, new, 1)

old2 = """        except OSError:
            return []
        return out"""
new2 = """        except OSError:
            return []
        finally:
            _timings.append((label, round(time.time() - _t0, 2), len(out) if 'out' in dir() else 0))
        return out"""
assert old2 in s, 'ask return missing'
s = s.replace(old2, new2, 1)

# 2) 各阶段标签
s = s.replace("    resA = ask(lines, 30.0)", "    resA = ask(lines, 30.0, 'A')", 1)
s = s.replace("        for eid, tag, ids, dmg in ask(lines, 30.0):\n            if dmg == -1 or not tag:",
              "        for eid, tag, ids, dmg in ask(lines, 30.0, 'B'):\n            if dmg == -1 or not tag:", 1)
s = s.replace("            for eid, tag, ids, dmg in ask(lines, 35.0):",
              "            for eid, tag, ids, dmg in ask(lines, 35.0, 'C'):", 1)
s = s.replace("                for eid, tag, ids, dmg in ask(lines, 30.0):\n                    if dmg == -1:\n                        continue\n                    if eid not in bestD",
              "                for eid, tag, ids, dmg in ask(lines, 30.0, 'D'):\n                    if dmg == -1:\n                        continue\n                    if eid not in bestD", 1)
s = s.replace("            for eid, tag, ids, dmg in ask(lines, 40.0):\n                if dmg == -1:\n                    continue\n                if eid not in bestE",
              "            for eid, tag, ids, dmg in ask(lines, 40.0, 'E'):\n                if dmg == -1:\n                    continue\n                if eid not in bestE", 1)
s = s.replace("                for eid, tag, ids, dmg in ask(lines, 40.0):\n                    if dmg == -1:\n                        continue\n                    if eid not in bestF",
              "                for eid, tag, ids, dmg in ask(lines, 40.0, 'F'):\n                    if dmg == -1:\n                        continue\n                    if eid not in bestF", 1)
s = s.replace("                got = ask(lines, 25.0)", "                got = ask(lines, 25.0, 'G')", 1)

# 3) 写出计时
old3 = """    try:
        _emit_current(st, events, cur, slots)"""
new3 = """    try:
        json.dump({'at': time.strftime('%H:%M:%S'), 'timings': _timings},
                  open(os.path.join(IO, 'phase_times.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False)
    except Exception:
        pass

    try:
        _emit_current(st, events, cur, slots)"""
assert old3 in s, 'emit anchor missing'
s = s.replace(old3, new3, 1)

open(p, 'w', encoding='utf-8').write(s)
print('phase timing added')
