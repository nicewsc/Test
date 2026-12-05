p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    lines = ["H|%s 图%d  %s" % (name_map, mid, st.get("build") or "")]
    if not found:"""
new = """    lines = ["H|%s 图%d  %s" % (name_map, mid, st.get("build") or "")]
    try:
        _valid = [d for _d2, _p2, _e2, d in found if isinstance(d, int) and d != -1]
        if len(_valid) > 1:
            lines.append("B|集火合计: %d（%d 只）" % (sum(_valid), len(_valid)))
    except Exception:
        pass
    if not found:"""
assert old in s, 'lines header anchor missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('focus-fire total added')
