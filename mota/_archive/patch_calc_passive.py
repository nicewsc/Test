p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

# 1) 辅助函数：应用/恢复被动开关
old0 = "def load_cache"
new0 = """def passive_apply(pas)
  return nil if pas == nil
  old = [$game_switches[69], $game_switches[206]]
  v = (pas == 1)
  $game_switches[69] = v
  $game_switches[206] = v
  old
end

def passive_restore(old)
  return if old == nil
  $game_switches[69] = old[0]
  $game_switches[206] = old[1]
end

def load_cache"""
assert old0 in s
s = s.replace(old0, new0, 1)

# 2) 解析第 6 个字段（被动 0/1）
old1 = """    tag = parts.size > 4 ? parts[4].to_s.strip : ''"""
new1 = """    tag = parts.size > 4 ? parts[4].to_s.strip : ''
    pas = nil
    if parts.size > 5 && parts[5].to_s.strip != ''
      begin
        pas = parts[5].to_i
      rescue
        pas = nil
      end
    end"""
assert old1 in s
s = s.replace(old1, new1, 1)

# 3) 缓存键加入被动
old2 = """    key = sig + '|' + eid.to_s + '|' + evid.to_s + '|' + arr.join(',') + '|' + tag"""
new2 = """    key = sig + '|' + eid.to_s + '|' + evid.to_s + '|' + arr.join(',') + '|' + tag + '|P' + (pas == nil ? '-' : pas.to_s)"""
assert old2 in s
s = s.replace(old2, new2, 1)

# 4) 两条求值路径包上开关应用/恢复
old3 = """        equip_apply(a, pre_arr) if pre_arr != nil
        saved0 = equip_apply(a, arr)
        nw = -1"""
new3 = """        equip_apply(a, pre_arr) if pre_arr != nil
        saved0 = equip_apply(a, arr)
        _pold0 = passive_apply(pas)
        nw = -1"""
assert old3 in s
s = s.replace(old3, new3, 1)

old4 = """        equip_restore(a, saved0)
        exact_lines.push(eid.to_s + '|' + nw.to_s + '|' + sp0.to_s + '|' + d0x.to_s)"""
new4 = """        equip_restore(a, saved0)
        passive_restore(_pold0)
        exact_lines.push(eid.to_s + '|' + nw.to_s + '|' + sp0.to_s + '|' + d0x.to_s)"""
assert old4 in s
s = s.replace(old4, new4, 1)

old5 = """        equip_apply(a, pre_arr) if pre_arr != nil
        saved = equip_apply(a, arr)
        d = -1"""
new5 = """        equip_apply(a, pre_arr) if pre_arr != nil
        saved = equip_apply(a, arr)
        _pold = passive_apply(pas)
        d = -1"""
assert old5 in s
s = s.replace(old5, new5, 1)

old6 = """        equip_restore(a, saved)
        cache[key] = [d, (defined?(sp2) ? sp2 : nil)]"""
new6 = """        equip_restore(a, saved)
        passive_restore(_pold)
        cache[key] = [d, (defined?(sp2) ? sp2 : nil)]"""
assert old6 in s
s = s.replace(old6, new6, 1)

open(p, 'w', encoding='utf-8').write(s)
print('passive field + switch handling added to CALC')
