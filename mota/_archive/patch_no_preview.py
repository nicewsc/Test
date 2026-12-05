p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

# 没有精确结果时不再给「预估」装备，改为提示等待
s = s.replace("""        return _surrogate_preview_label(st, cur_dmg) or (0, "最优: 无法计算", "", "", 0, "")""",
              """        return (0, "最优: 计算中…", "", "", 0, "")""")
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('preview replaced with calculating hint')
