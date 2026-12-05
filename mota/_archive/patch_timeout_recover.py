p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

helper = '''
_recovered_this_run = [False]


def _recover_server():
    if _recovered_this_run[0]:
        return
    _recovered_this_run[0] = True
    try:
        add_blacklist_from_log()
    except Exception:
        pass
    try:
        import calc_server
        calc_server.stop()
        calc_server.ensure()
    except Exception:
        pass

'''
anchor = 'def _three_phase('
assert anchor in s
s = s.replace(anchor, helper + '\n' + anchor, 1)

old = """        if not os.path.exists(RESP):
            return []
        out = []"""
new = """        if not os.path.exists(RESP):
            _recover_server()
            _timings.append((label + '_timeout', round(time.time() - _t0, 2), 0))
            raise RuntimeError('calc timeout')
        out = []"""
assert old in s, 'ask no-resp block missing'
s = s.replace(old, new, 1)

# 降低各阶段超时
s = s.replace("resA = ask(lines, 30.0, 'A')", "resA = ask(lines, 15.0, 'A')", 1)
s = s.replace("ask(lines, 30.0, 'B')", "ask(lines, 15.0, 'B')", 1)
s = s.replace("ask(lines, 35.0, 'C')", "ask(lines, 18.0, 'C')", 1)
s = s.replace("ask(lines, 30.0, 'D')", "ask(lines, 15.0, 'D')", 1)
s = s.replace("ask(lines, 40.0, 'E')", "ask(lines, 20.0, 'E')", 1)
s = s.replace("ask(lines, 40.0, 'F')", "ask(lines, 20.0, 'F')", 1)
s = s.replace("ask(lines, 25.0, 'G')", "ask(lines, 15.0, 'G')", 1)

open(p, 'w', encoding='utf-8').write(s)
print('timeout recovery + shorter phase timeouts')
