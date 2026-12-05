p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape')

# 1) 移除被动对比阶段（从注释标记到 except pass 后空行）
start = s.find('    # 被动对比')
if start >= 0:
    end = s.find('    except Exception:\n        pass\n', start)
    if end >= 0:
        end += len('    except Exception:\n        pass\n')
        s = s[:start] + s[end:]

# 2) 全量写入恢复 6 字段
old_w = s[s.find('    _rows2 = []'):s.find("_atomic_write(OUT, '\\n'.join(_row_line(_r) for _r in _rows2))") + len("_atomic_write(OUT, '\\n'.join(_row_line(_r) for _r in _rows2))")]
new_w = """    _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s|%d' % (r[0], r[1], ','.join(str(x) for x in r[2]), r[3],
                                                    ('|' + r[4]) if r[4] else '',
                                                    int(_evm.get(r[0]) or 0))
                                  for r in rows))"""
assert '_rows2' in s
s = s.replace(old_w, new_w, 1)

# 3) 快速写入恢复 6 字段
i2 = s.find('            _rows3 = []')
if i2 >= 0:
    j2 = s.find("_atomic_write(OUT, '\\n'.join(_row_line(_r) for _r in _rows3))", i2)
    j2 += len("_atomic_write(OUT, '\\n'.join(_row_line(_r) for _r in _rows3))")
    new_w2 = """            _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s|%d' % (r[0], r[1], ','.join(str(x) for x in r[2]), r[3],
                                                            ('|' + r[4]) if r[4] else '',
                                                            int(_evm2.get(r[0]) or 0))
                                          for r in rows))"""
    s = s[:i2] + new_w2 + s[j2:]

# 4) 移除 _row_line 助手
h = s.find('def _row_line(r):')
if h >= 0:
    he = s.find('\n\n\n', h)
    s = s[:h] + s[he + 3:]

open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('gear rows reverted to 6-field format')
