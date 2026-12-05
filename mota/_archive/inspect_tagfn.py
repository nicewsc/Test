p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()
i = s.find('def skill_tag_label')
seg = s[i:i + 1400]
for line in seg.splitlines():
    if 'return' in line or 'nm =' in line:
        print(ascii(line))
