p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

wrapper = """      if !method_defined?(:dsh_orig_eturn_damage)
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

"""
removed = 0
if wrapper in s:
    s = s.replace(wrapper, '', 1)
    removed += 1
old2 = """
              buf.push('atklog=' + (pr2.instance_variable_get('@dsh_atk_log') || []).inspect.to_s)"""
if old2 in s:
    s = s.replace(old2, '', 1)
    removed += 1
open(p, 'w', encoding='utf-8').write(s)
print('removed attack wrapper pieces:', removed)
