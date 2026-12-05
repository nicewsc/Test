p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\overlay.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

# 1) 中文按字符换行
s = s.replace("self.text = tk.Text(self.frame, wrap='word'", "self.text = tk.Text(self.frame, wrap='char'", 1)

# 2) G 行格式化：标签 + 伤害 + 差值
old = """            else:
                tag = kind if kind in COLORS else 'S'
                self.text.insert('end', rest + '\\n', tag)"""
assert old in s, 'render anchor'
new = """            elif kind == 'G':
                parts = rest.split('|')
                label = parts[1] if len(parts) > 1 else ''
                dmg = parts[2] if len(parts) > 2 else ''
                gap = parts[3] if len(parts) > 3 else ''
                ci = parts[4] if len(parts) > 4 else '0'
                self.text.insert('end', label, 'G')
                if dmg:
                    self.text.insert('end', '  ' + dmg, 'V%s' % ci)
                if gap:
                    self.text.insert('end', '  (' + gap + ')', 'V%s' % ci)
                self.text.insert('end', '\\n')
            else:
                tag = kind if kind in COLORS else 'S'
                self.text.insert('end', rest + '\\n', tag)"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('overlay G-line formatting improved')
