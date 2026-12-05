p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

# 1) 允许强制闪避值（调试）
anchor = "def load_world"
patch = '''$dsh_force_miss = nil
begin
  class Game_Actor
    if !method_defined?(:dsh_orig_miss)
      alias dsh_orig_miss miss
      def miss(base=false)
        return $dsh_force_miss if $dsh_force_miss != nil
        dsh_orig_miss(base)
      end
    end
  end
rescue
end

def load_world'''
assert anchor in s
s = s.replace(anchor, patch, 1)

# 2) tag x<value> 设置强制闪避，x 后是数值（如 x100 = 1.0）
old = """    pre_arr = nil
    if tag[0, 1] == 'p'"""
assert old in s, 'tag anchor'
new = """    if tag[0, 1] == 'x' && tag.size > 1
      begin
        $dsh_force_miss = tag[1..-1].to_f / 100.0
      rescue
        $dsh_force_miss = nil
      end
      tag = ''
    end
    pre_arr = nil
    if tag[0, 1] == 'p'"""
s = s.replace(old, new, 1)

# 3) 每条请求后清理
old2 = """      out.push(eid.to_s + '|' + evid.to_s + '|' + arr.join(',') + '|' + d.to_s"""
assert old2 in s, 'push anchor'
new2 = """      $dsh_force_miss = nil
      out.push(eid.to_s + '|' + evid.to_s + '|' + arr.join(',') + '|' + d.to_s"""
s = s.replace(old2, new2, 1)
open(p, 'w', encoding='utf-8').write(s)
print('force-miss debug hook added')
