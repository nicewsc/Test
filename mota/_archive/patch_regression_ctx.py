p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\regression.py'
s = open(p, encoding='utf-8').read()

s = s.replace("""import json
import os
import sys
import time""", """import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))""")

old = """    cases = load_cases()
    cases.append({'eid': eid, 'game': game, 'panel': panel, 'note': note,
                  'at': time.strftime('%Y-%m-%d %H:%M')})"""
new = """    ctx = {}
    try:
        import live
        st = live.read_state()
        ctx = {'map': st.get('map'), 'equips': st.get('equips'),
               'level': st.get('level'), 'atk': st.get('atk')}
    except Exception:
        pass
    cases = load_cases()
    cases.append({'eid': eid, 'game': game, 'panel': panel, 'note': note,
                  'ctx': ctx, 'at': time.strftime('%Y-%m-%d %H:%M')})"""
assert old in s
s = s.replace(old, new, 1)

old2 = """    rows = read_rows()
    bad = 0
    for c in cases:"""
new2 = """    rows = read_rows()
    ctx_now = {}
    try:
        import live
        st = live.read_state()
        ctx_now = {'map': st.get('map'), 'equips': st.get('equips'),
                   'level': st.get('level'), 'atk': st.get('atk')}
    except Exception:
        pass
    bad = 0
    for c in cases:"""
assert old2 in s
s = s.replace(old2, new2, 1)

old3 = """        diff = cur - game"""
new3 = """        cctx = c.get('ctx') or {}
        if cctx and ctx_now and (cctx.get('map') != ctx_now.get('map')
                                 or cctx.get('equips') != ctx_now.get('equips')):
            print('eid %-4s  SKIP (context changed: map %s->%s)' %
                  (eid, cctx.get('map'), ctx_now.get('map')))
            continue
        diff = cur - game"""
assert old3 in s
s = s.replace(old3, new3, 1)

open(p, 'w', encoding='utf-8').write(s)
print('regression context added')
