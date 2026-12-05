p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

# 1) 被动字段从 parts[5] 挪到 parts[6]，避开地图字段
old_parse = """    if parts.size > 5 && parts[5].to_s.strip != ''
      begin
        pas = parts[5].to_i
      rescue
        pas = nil
      end
    end"""
new_parse = """    if parts.size > 6 && parts[6].to_s.strip != ''
      begin
        pas = parts[6].to_i
      rescue
        pas = nil
      end
    end
    chrgs = nil
    if parts.size > 7 && parts[7].to_s.strip != ''
      begin
        chrgs = parts[7].to_s.strip.split(';').map do |kv|
          a = kv.split(':')
          [a[0].to_i, a[1].to_i]
        end
      rescue
        chrgs = nil
      end
    end"""
assert old_parse in s, 'pas parse anchor'
s = s.replace(old_parse, new_parse, 1)

# 2) 缓存键加入充能
old_key = """    key = sig + '|' + eid.to_s + '|' + evid.to_s + '|' + arr.join(',') + '|' + tag + '|P' + (pas == nil ? '-' : pas.to_s)"""
new_key = """    key = sig + '|' + eid.to_s + '|' + evid.to_s + '|' + arr.join(',') + '|' + tag + '|P' + (pas == nil ? '-' : pas.to_s) + '|G' + (chrgs == nil ? '-' : chrgs.flatten.join('-'))"""
assert old_key in s, 'cache key anchor'
s = s.replace(old_key, new_key, 1)

# 3) 充能应用/恢复辅助
old_helper = "def passive_apply(pas)"
new_helper = """def charge_apply(chrgs)
  return nil if chrgs == nil
  saved = {}
  chrgs.each do |pair|
    idx = pair[0]
    val = pair[1]
    old = nil
    begin
      old = $game_variables[181][idx]
    rescue
      old = nil
    end
    saved[idx] = old
    begin
      $game_variables[181][idx] = val
    rescue
    end
  end
  saved
end

def charge_restore(saved)
  return if saved == nil
  saved.each do |idx, old|
    begin
      $game_variables[181][idx] = old
    rescue
    end
  end
end

def passive_apply(pas)"""
assert old_helper in s, 'helper anchor'
s = s.replace(old_helper, new_helper, 1)

# 4) 两条求值路径包上充能
old1 = """        _pold0 = passive_apply(pas)
        nw = -1"""
new1 = """        _pold0 = passive_apply(pas)
        _cold0 = charge_apply(chrgs)
        nw = -1"""
assert old1 in s
s = s.replace(old1, new1, 1)

old2 = """        passive_restore(_pold0)
        exact_lines.push"""
new2 = """        passive_restore(_pold0)
        charge_restore(_cold0)
        exact_lines.push"""
assert old2 in s
s = s.replace(old2, new2, 1)

old3 = """        _pold = passive_apply(pas)
        d = -1"""
new3 = """        _pold = passive_apply(pas)
        _cold = charge_apply(chrgs)
        d = -1"""
assert old3 in s
s = s.replace(old3, new3, 1)

old4 = """        passive_restore(_pold)
        cache[key] = [d, (defined?(sp2) ? sp2 : nil)]"""
new4 = """        passive_restore(_pold)
        charge_restore(_cold)
        cache[key] = [d, (defined?(sp2) ? sp2 : nil)]"""
assert old4 in s
s = s.replace(old4, new4, 1)

open(p, 'w', encoding='utf-8').write(s)
print('charge support added to CALC')
