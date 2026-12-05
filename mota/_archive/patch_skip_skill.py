p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """      def enemy_skill(q, first=0)"""
assert old in s
new = """      def enemy_skill(q, first=0)
        return 0 if $dsh_skip_skill"""
s = s.replace(old, new, 1)

# tag 'y' 打开跳过技能
old2 = """    if tag[0, 1] == 'x' && tag.size > 1"""
assert old2 in s
new2 = """    if tag == 'y'
      $dsh_skip_skill = true
      tag = ''
    end
    if tag[0, 1] == 'x' && tag.size > 1"""
s = s.replace(old2, new2, 1)

# 请求结束后复位
old3 = """      $dsh_force_miss = nil
      out.push"""
assert old3 in s
new3 = """      $dsh_force_miss = nil
      $dsh_skip_skill = false
      out.push"""
s = s.replace(old3, new3, 1)
open(p, 'w', encoding='utf-8').write(s)
print('skip-skill debug flag added')
