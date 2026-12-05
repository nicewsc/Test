p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

anchor = "def load_world"
assert anchor in s, 'anchor'
patch = '''# 调试：记录每次伤害增量
begin
  class Enemy_property
    if !method_defined?(:dsh_orig_edamage_set)
      alias dsh_orig_edamage_set edamage=
      def edamage=(v)
        begin
          @dsh_dmg_log ||= []
          _old = (@dsh_dmg || 0)
          @dsh_dmg_log.push((v - _old).to_i)
          @dsh_dmg = v
        rescue
        end
        dsh_orig_edamage_set(v)
      end
    end
  end
rescue
end

def load_world'''
s = s.replace(anchor, patch, 1)

# 调试输出里加上日志
old = """            buf.push('v163=' + $game_variables[163].to_s)"""
assert old in s
new = """            buf.push('v163=' + $game_variables[163].to_s)
            begin
              buf.push('dlog=' + (pr2.instance_variable_get('@dsh_dmg_log') || []).inspect.to_s)
            rescue
            end"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('damage increment logging added')
