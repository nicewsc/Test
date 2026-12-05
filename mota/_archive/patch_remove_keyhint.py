p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

start_marker = "    # 钥匙缺口：本图还有上锁的门，但对应颜色钥匙不够"
idx = s.find(start_marker)
assert idx >= 0, 'key shortage block missing'
end_marker = "    except Exception:\n        pass"
# 找到该 block 结束（第一个 except Exception: pass 之后）
end = s.find(end_marker, idx)
assert end >= 0
end += len(end_marker)
# 包含前面的空行
while s[end:end + 1] == '\n':
    end += 1
s = s[:idx] + s[end:]
open(p, 'w', encoding='utf-8').write(s)
print('key shortage block removed')
