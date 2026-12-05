p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

# 解析第 9 个字段：变量覆盖 vr:163=12;292=...
old = """    pre_arr = nil
    if tag[0, 1] == 'p'"""
assert old in s, 'pre_arr anchor'
new = """    vrovr = nil
    if parts.size > 8 && parts[8].to_s.strip != ''
      begin
        vrovr = parts[8].to_s.strip.split(';').map do |kv|
          a = kv.split('=')
          [a[0].to_i, a[1].to_i]
        end
      rescue
        vrovr = nil
      end
    end
    pre_arr = nil
    if tag[0, 1] == 'p'"""
s = s.replace(old, new, 1)

# 求值前应用、求值后恢复（放在 passive_apply 附近的两条路径）
s = s.replace("""        _pold0 = passive_apply(pas)
        _cold0 = charge_apply(chrgs)""",
"""        _pold0 = passive_apply(pas)
        _cold0 = charge_apply(chrgs)
        _vold0 = vr_apply(vrovr)""", 1)
s = s.replace("""        passive_restore(_pold0)
        charge_restore(_cold0)""",
"""        passive_restore(_pold0)
        charge_restore(_cold0)
        vr_restore(_vold0)""", 1)
s = s.replace("""        _pold = passive_apply(pas)
        _cold = charge_apply(chrgs)""",
"""        _pold = passive_apply(pas)
        _cold = charge_apply(chrgs)
        _vold = vr_apply(vrovr)""", 1)
s = s.replace("""        passive_restore(_pold)
        charge_restore(_cold)""",
"""        passive_restore(_pold)
        charge_restore(_cold)
        vr_restore(_vold)""", 1)

# 辅助函数
old2 = "def charge_apply(chrgs)"
helper = """def vr_apply(vr)
  return nil if vr == nil
  saved = {}
  vr.each do |pair|
    idx = pair[0]
    val = pair[1]
    begin
      saved[idx] = $game_variables[idx]
      $game_variables[idx] = val
    rescue
    end
  end
  saved
end

def vr_restore(saved)
  return if saved == nil
  saved.each do |idx, old|
    begin
      $game_variables[idx] = old
    rescue
    end
  end
end

def charge_apply(chrgs)"""
assert old2 in s
s = s.replace(old2, helper, 1)

open(p, 'w', encoding='utf-8').write(s)
print('variable override debug channel added')
