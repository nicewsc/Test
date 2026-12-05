p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\overlay.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        for ln in lines:
            if '|' not in ln:
                continue
            kind, rest = ln.split('|', 1)"""
assert old in s, 'loop anchor'
new = """        for ln in lines:
            _stripped = ln.strip()
            if _stripped in ('R', 'P'):
                if _stripped == 'R':
                    self.text.insert('end', '\\n\\n', 'R')
                continue
            if '|' not in ln:
                continue
            kind, rest = ln.split('|', 1)"""
s = s.replace(old, new, 1)

# R 分支现在是多余的，但保留无害；改成纯换行
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('bare R/P handled before pipe filter')
