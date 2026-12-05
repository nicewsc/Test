p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

old = """    if p:
        try:
            if not _transparent(p):
                _hide_windows(p, tries=3)
        except Exception:
            pass"""
new = """    if p:
        global _TRANSPARENT_PID
        if _TRANSPARENT_PID != p:
            try:
                if _transparent(p):
                    _TRANSPARENT_PID = p
                else:
                    _hide_windows(p, tries=3)
                    _TRANSPARENT_PID = p
            except Exception:
                pass"""
assert old in s, 'ensure transparency block missing'
s = s.replace(old, new, 1)

if '_TRANSPARENT_PID' not in s.split('def ensure')[0]:
    s = s.replace('SUSP_FLAG =', '_TRANSPARENT_PID = None\nSUSP_FLAG =', 1)

open(p, 'w', encoding='utf-8').write(s)
print('transparency cached per pid')
