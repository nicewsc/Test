p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """          @dsh_dmg_log ||= []
          _old = (@dsh_dmg || 0)
          @dsh_dmg_log.push((v - _old).to_i)
          @dsh_dmg = v"""
assert old in s, 'logger anchor'
new = """          @dsh_dmg_log ||= []
          _old = (@dsh_dmg || 0)
          _tc = (@turncount rescue -1).to_i
          @dsh_dmg_log.push([_tc, (v - _old).to_i])
          @dsh_dmg = v"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('damage log now includes turn count')
