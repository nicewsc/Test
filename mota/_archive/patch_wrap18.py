p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = "        _glab.each_char do |_gch|"
new = "        _glab.split(//).each do |_gch|"
assert old in s, 'each_char line missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('each_char -> split(//) for RGSS 1.8')
