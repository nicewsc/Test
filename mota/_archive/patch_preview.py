p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

helper = '''

def _surrogate_preview_label(st, cur_dmg):
    """没有精确结果时，用装备权重模型给一个预估。"""
    try:
        import surrogate
        w = surrogate.item_weights()
    except Exception:
        return None
    if not w:
        return None
    try:
        slots = int(st.get('slots') or 2)
    except (TypeError, ValueError):
        slots = 2
    cur = [int(x) for x in (st.get('equips') or [])][:slots]
    owned = set()
    for g in (st.get('weapons') or []) + (st.get('armors') or []):
        try:
            owned.add(int(g))
        except (TypeError, ValueError):
            pass
    pool = sorted([i for i in owned if i], key=lambda i: -w.get(i, 0.0))[:slots]
    if len(pool) < slots:
        return None
    names = "  ".join(gear_name(i) for i in pool)

    def _sc(xs):
        return sum(w.get(int(x), 0.0) for x in xs if x)

    if cur_dmg is None:
        return (0, "预估: %s" % names, "", "", 0, "")
    est = int(round(cur_dmg + _sc(pool) - _sc(cur)))
    return (0, "预估: %s  ≈%d" % (names, est), "", "", 0, "")

'''

anchor = 'def gear_file_line(st, eid, cur_dmg):'
assert anchor in s
s = s.replace(anchor, helper.strip('\n') + '\n\n' + anchor, 1)

start = s.find(anchor)
body = s[start:start + 9000]
old = 'return (0, "最优: 无法计算", "", "", 0, "")'
first = body.find(old)
assert first >= 0
body2 = body.replace(old, 'return _surrogate_preview_label(st, cur_dmg) or (0, "最优: 无法计算", "", "", 0, "")', 2)
s = s[:start] + body2 + s[start + 9000:]

open(p, 'w', encoding='utf-8').write(s)
print('preview fallback added')
