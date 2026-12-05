p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

# 在 opt_tick 的候选求值处，带入猎手/光环参数
old = """      arr = @job[:cands][@job[:cursor]]
      key = @job[:eid].to_s + '|' + arr.join(',')
      d = @dmcache[key]
      if d == nil
        d = equip_eval($game_actors[1], @job[:eid], @job[:ev], arr, @job[:slots])
        @dmcache[key] = d if d != -1
      end"""
assert old in s, 'job eval anchor'
new = """      arr = @job[:cands][@job[:cursor]]
      key = @job[:eid].to_s + '|' + arr.join(',')
      d = @dmcache[key]
      if d == nil
        d = equip_eval_hunt($game_actors[1], @job[:eid], @job[:ev], arr, @job[:slots])
        @dmcache[key] = d if d != -1
      end"""
s = s.replace(old, new, 1)

# 新增带 hunt 参数的求值函数（放在 equip_eval 之后）
anchor = """  def self.equip_eval(a, eid, ev, arr, slots)"""
assert anchor in s, 'equip_eval anchor'
helper = """  def self.equip_eval_hunt(a, eid, ev, arr, slots)
    # 与地图红字一致：先取猎手/光环参数
    hunt = nil
    heid = eid
    begin
      _res, _ere = EnemyReady.hunter_damage
      hunt = _res[ev.id]
      heid = _ere[ev.id] || eid
    rescue
    end
    s = snap_state(a)
    d = -1
    begin
      i = 0
      while i < slots
        a.equip_id = [0, 0, 0, 0, 0, 0] if a.equip_id.nil?
        cur = a.equip_id[i]
        val = arr[i] == nil ? 0 : arr[i]
        a.equip(i, val) if cur != val
        i += 1
      end
      if hunt == nil
        d = Enemy_property.new(heid, ev.id).got_damage
      else
        sign = hunt.index('|')
        if sign == nil
          d = Enemy_property.new(hunt, ev.id).got_damage
        else
          d = Enemy_property.new(hunt[0, sign], ev.id, hunt[sign + 1, hunt.size - sign - 1]).got_damage
        end
      end
    rescue
      d = -1
    ensure
      restore_state(a, s)
    end
    d
  end
  def self.equip_eval(a, eid, ev, arr, slots)"""
s = s.replace(anchor, helper, 1)
open(p, 'w', encoding='utf-8').write(s)
print('equip_eval_hunt added for map-consistent damage')
