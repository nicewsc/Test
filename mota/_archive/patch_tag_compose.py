p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """    if tag == 'y'
      $dsh_skip_skill = true
      tag = ''
    end
    if tag[0, 1] == 'x' && tag.size > 1"""
assert old in s, 'tag block'
new = """    if tag[0, 1] == 'y'
      $dsh_skip_skill = true
      tag = tag[1..-1]
    end
    if tag[0, 1] == 'x' && tag.size > 1"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('composable debug tags supported')
