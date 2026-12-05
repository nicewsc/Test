p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\overlay.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """            if kind == 'R':
                self.text.insert('end', '\\n', 'R')
                continue"""
assert old in s, 'R anchor'
new = """            if kind == 'R':
                self.text.insert('end', '\\n\\n', 'R')
                continue"""
s = s.replace(old, new, 1)

old2 = """            else:
                tag = kind if kind in COLORS else 'S'
                self.text.insert('end', rest + '\\n', tag)"""
assert old2 in s, 'H anchor'
new2 = """            else:
                tag = kind if kind in COLORS else 'S'
                if kind in ('H', 'P'):
                    try:
                        _prev = self.text.get('end-2c', 'end-1c')
                    except tk.TclError:
                        _prev = ''
                    if _prev not in ('', '\\n'):
                        self.text.insert('end', '\\n')
                self.text.insert('end', rest + '\\n', tag)"""
s = s.replace(old2, new2, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('overlay spacing improved')
