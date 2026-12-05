p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    lines = ["H|%s ͼ%d  %s" % (name_map, mid, st.get("build") or "")]
"""
# anchor by ASCII part
old = """    lines = ["H|%s"""
idx = s.find(old)
assert idx >= 0, 'header line missing'

# 在 header 行后插入暂停标记逻辑
marker = """    try:
        if time.time() - os.path.getmtime(os.path.join(GAME, 'dsh_state.json')) > 30:
            lines[0] = lines[0] + '  [暂停]'
    except Exception:
        pass
"""
end = s.find('\n', idx)
s = s[:end + 1] + marker + s[end + 1:]
open(p, 'w', encoding='utf-8').write(s)
print('paused marker added')
