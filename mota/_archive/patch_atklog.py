p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

anchor = """      def enemy_skill(q, first=0)"""
assert anchor in s

# 包装 eturn_damage：记录每次攻击尝试的伤害
old = """      def enemy_skill(q, first=0)"""
new = """      if !method_defined?(:dsh_orig_eturn_damage)
        alias dsh_orig_eturn_damage eturn_damage
        def eturn_damage(q, crit=false)
          _r = dsh_orig_eturn_damage(q, crit)
          if $dsh_dbg_mode
            begin
              @dsh_atk_log ||= []
              @dsh_atk_log.push([(@turncount rescue -1).to_i, _r.to_i])
            rescue
            end
          end
          _r
        end
      end

      def enemy_skill(q, first=0)"""
s = s.replace(old, new, 1)

# 调试输出加 atklog
old2 = """              buf.push('sklog=' + (pr2.instance_variable_get('@dsh_skill_log') || []).inspect.to_s)"""
assert old2 in s
new2 = old2 + """
              buf.push('atklog=' + (pr2.instance_variable_get('@dsh_atk_log') || []).inspect.to_s)"""
s = s.replace(old2, new2, 1)
open(p, 'w', encoding='utf-8').write(s)
print('attack attempt logging added')
