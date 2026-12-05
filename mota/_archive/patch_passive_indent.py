p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')
lines = s.split('\n')

start = next(i for i, l in enumerate(lines) if l.strip() == '# 被动建议：R 键切换的两套被动，试另一套是否更优')
end = next(i for i, l in enumerate(lines) if 'dsh_passive.txt' in l)

# 整块右移 4 空格（放进充能的 try 里）
for i in range(start, end + 1):
    if lines[i].strip():
        lines[i] = '    ' + lines[i]

open(p, 'wb').write('\n'.join(lines).encode('utf-8', 'surrogateescape'))
print('passive block indented into charge try')
