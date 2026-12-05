p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """      def edamage=(v)
        begin
          @dsh_dmg_log ||= []
          _old = (@dsh_dmg || 0)
          _tc = (@turncount rescue -1).to_i
          @dsh_dmg_log.push([_tc, (v - _old).to_i])
          @dsh_dmg = v
        rescue
        end
        dsh_orig_edamage_set(v)
      end"""
assert old in s, 'logger anchor'
new = """      def edamage=(v)
        if $dsh_dbg_mode
          begin
            @dsh_dmg_log ||= []
            _old = (@dsh_dmg || 0)
            _tc = (@turncount rescue -1).to_i
            @dsh_dmg_log.push([_tc, (v - _old).to_i])
            @dsh_dmg = v
          rescue
          end
        end
        dsh_orig_edamage_set(v)
      end"""
s = s.replace(old, new, 1)

old2 = """      def enemy_skill(q, first=0)
        begin
          @dsh_skill_log ||= []
          @dsh_skill_log.push([q, (@turncount rescue -1), (@efight[q][@eturn[q]] rescue nil), (@ehp[q] rescue nil)])
        rescue
        end
        dsh_orig_enemy_skill(q, first)
      end"""
assert old2 in s, 'skill logger anchor'
new2 = """      def enemy_skill(q, first=0)
        if $dsh_dbg_mode
          begin
            @dsh_skill_log ||= []
            @dsh_skill_log.push([q, (@turncount rescue -1), (@efight[q][@eturn[q]] rescue nil), (@ehp[q] rescue nil)])
          rescue
          end
        end
        dsh_orig_enemy_skill(q, first)
      end"""
s = s.replace(old2, new2, 1)

# 调试分支打开标志
old3 = """          pr2 = Enemy_property.new(eid, evid)"""
assert old3 in s
new3 = """          $dsh_dbg_mode = true
          pr2 = Enemy_property.new(eid, evid)
          $dsh_dbg_mode = false"""
s = s.replace(old3, new3, 1)
open(p, 'w', encoding='utf-8').write(s)
print('debug logging gated to debug requests only')
