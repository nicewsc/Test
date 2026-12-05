p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\overlay.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """            if _stripped in ('R', 'P'):
                if _stripped == 'R':
                    self.text.insert('end', '\\n\\n', 'R')
                continue"""
assert old in s, 'R anchor'
new = """            if _stripped in ('R', 'P'):
                if _stripped == 'R':
                    _tail2 = self.text.get('end-3c', 'end-1c')
                    if not _tail2.endswith('\\n\\n'):
                        self.text.insert('end', '\\n', 'R')
                continue"""
s = s.replace(old, new, 1)

old2 = """                if kind in ('H', 'P'):
                    try:
                        _prev = self.text.get('end-2c', 'end-1c')
                    except tk.TclError:
                        _prev = ''
                    if _prev not in ('', '\\n'):
                        self.text.insert('end', '\\n')"""
assert old2 in s, 'H anchor'
new2 = """                if kind in ('H', 'P'):
                    try:
                        _tail2 = self.text.get('end-3c', 'end-1c')
                    except tk.TclError:
                        _tail2 = ''
                    if self.text.get('1.0', 'end-1c').strip() and not _tail2.endswith('\\n\\n'):
                        self.text.insert('end', '\\n')"""
s = s.replace(old2, new2, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('blank-line counts fixed')
