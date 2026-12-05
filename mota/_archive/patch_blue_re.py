p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_tools\blue_left.rb'
s = open(p, encoding='utf-8').read()
old = "MAGIC_RE = Regexp.new('蓝宝石|魔法'.b, Regexp::NOENCODING)"
new = "MAGIC_RE = Regexp.new('^(蓝宝石|魔法):'.b, Regexp::NOENCODING)"
assert old in s
open(p, 'w', encoding='utf-8').write(s.replace(old, new, 1))
print('regex fixed')
