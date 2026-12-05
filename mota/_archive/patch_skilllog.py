p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

anchor = "def load_world"
patch = '''begin
  class Enemy_property
    if !method_defined?(:dsh_orig_enemy_skill)
      alias dsh_orig_enemy_skill enemy_skill
      def enemy_skill(q, first=0)
        begin
          @dsh_skill_log ||= []
          @dsh_skill_log.push([q, (@turncount rescue -1), (@efight[q][@eturn[q]] rescue nil), (@ehp[q] rescue nil)])
        rescue
        end
        dsh_orig_enemy_skill(q, first)
      end
    end
  end
rescue
end

def load_world'''
assert anchor in s
if 'dsh_orig_enemy_skill' not in s:
    s = s.replace(anchor, patch, 1)

old = """            buf.push('v163=' + $game_variables[163].to_s)"""
assert old in s
new = """            buf.push('v163=' + $game_variables[163].to_s)
            begin
              buf.push('sklog=' + (pr2.instance_variable_get('@dsh_skill_log') || []).inspect.to_s)
            rescue
            end"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('enemy skill usage logging added')
