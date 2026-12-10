"""Inject state exporter: state json + items + mobs + equipment + panel reading dsh_next.txt."""
import io
import os
import zlib

try:
    from rubymarshal.reader import Reader
    from rubymarshal.writer import Writer
    HAVE_MARSHAL = True
except ImportError:
    Reader = None
    Writer = None
    HAVE_MARSHAL = False

GAME = os.environ.get('DSH_GAME_DIR') or r"C:\Users\wsc\Desktop\MagicTower"
SCRIPTS = os.path.join(GAME, "Data", "Scripts.rxdata")
BACKUP = SCRIPTS + ".bak"
NEW_ID = 99990001

CODE = '''# 帧率 72：显示器 144Hz，72 能整除（每帧正好 2 次刷新），画面不抖。
# 注意 RMXP 的逻辑按帧计数，72fps 下游戏速度约为原版 40fps 的 1.8 倍。
begin
  Graphics.frame_rate = 72
rescue
end
module DshState
  IPCDIR = begin
    b = ENV['LOCALAPPDATA'] || ENV['TEMP'] || '.'
    d = b + '/rebirth-helper'
    begin
      Dir.mkdir(d) unless File.exist?(d)
    rescue
    end
    d
  rescue
    '.'
  end
  PATH = 'dsh_state.json'
  NEXT = 'dsh_next.txt'
  @tick = 0
  @sp = nil
  @last = ''
  BUILD = 'BUILD_TAG'
  def self.q
    '"'
  end
  def self.kv(k, v)
    q + k + q + ':' + v.to_s
  end
  def self.readf(label)
    begin
      yield
    rescue
      -1
    end
  end
  def self.items
    out = []
    for i in 1...$data_items.size
      it = $data_items[i]
      next if it.nil?
      n = $game_party.item_number(i)
      next if n.nil? or n <= 0
      out.push(q + it.name + q + ':' + n.to_s)
    end
    out.join(',')
  end
  def self.equips
    a = $game_actors[1]
    arr = a.instance_variable_get(:@equip_id) || []
    arr.map { |v| v.nil? ? -1 : v }.join(',')
  end
  def self.weapons
    h = $game_party.instance_variable_get(:@weapons) || {}
    ks = []
    h.each { |k, v| ks.push(k) if v.to_i > 0 }
    '[' + ks.join(',') + ']'
  end
  def self.armors
    h = $game_party.instance_variable_get(:@armors) || {}
    ks = []
    h.each { |k, v| ks.push(k) if v.to_i > 0 }
    '[' + ks.join(',') + ']'
  end
  def self.wcount
    # 每件装备「总共拥有几件」= 背包数量 + 身上穿着的数量。
    # 白名单放开同名装备多格时需要这个：背包有两件但只穿一件，也应该能推荐再穿一件。
    cnt = {}
    begin
      h = $game_party.instance_variable_get(:@weapons) || {}
      h.each { |k, v| cnt[k.to_i] = cnt[k.to_i].to_i + v.to_i if v.to_i > 0 }
    rescue
    end
    begin
      h2 = $game_party.instance_variable_get(:@armors) || {}
      h2.each { |k, v| cnt[k.to_i] = cnt[k.to_i].to_i + v.to_i if v.to_i > 0 }
    rescue
    end
    begin
      a = $game_actors[1]
      arr = a.instance_variable_get(:@equip_id) || []
      arr.each { |g| cnt[g.to_i] = cnt[g.to_i].to_i + 1 if g != nil && g.to_i > 0 }
    rescue
    end
    out = []
    cnt.each { |k, v| out.push(k.to_s + ':' + v.to_s) if v.to_i > 0 }
    out.join(';')
  end
  def self.skillids
    a = $game_actors[1]
    '[' + a.skills.join(',') + ']'
  end
  def self.mobs
    out = []
    px = $game_player.x
    py = $game_player.y
    for e in $game_map.events.values
      next if e.nil?
      n = e.name.to_s
      dx = (e.x - px).abs
      dy = (e.y - py).abs
      next if dx > 10 or dy > 10
      out.push('{"n":"' + n + '","x":' + e.x.to_s + ',"y":' + e.y.to_s + '}')
    end
    '[' + out.join(',') + ']'
  end
  def self.try_equip(a, slot, gid)
    a.equip_id = [0, 0, 0, 0, 0, 0] if a.equip_id.nil?
    while a.equip_id.size < 6
      a.equip_id.push(0)
    end
    val = gid == nil ? 0 : gid
    begin
      if $game_variables[285].is_a?(Array)
        a.equip(slot, val)
      else
        a.equip_id[slot] = val
      end
    rescue
      a.equip_id[slot] = val
    end
  end
  def self.eval_one(a, eid, e)
    d = -1
    w = -1
    spc = -1
    ms = -1
    mp = -1
    em = -1
    ea = -1
    ed = -1
    ehp = -1
    tms = -1
    pr = nil
    begin
      pr = Enemy_property.new(eid, e.id)
      d = pr.got_damage
      w = pr.got_nowin
      spc = pr.got_spcost
    rescue
    end
    begin
      ea = pr.instance_variable_get('@ea')
      ed = pr.instance_variable_get('@ed')
      ehp = pr.instance_variable_get('@emaxhp')
      tms = pr.instance_variable_get('@eatimes')
      ea = ea[0] if ea.is_a?(Array)
      ed = ed[0] if ed.is_a?(Array)
      ehp = ehp[0] if ehp.is_a?(Array)
      tms = tms[0] if tms.is_a?(Array)
      ms = pr.instance_variable_get('@mshield')
      mp = pr.instance_variable_get('@mphysicaldef')
      em = pr.instance_variable_get('@emakedamage')
      em = em[0] if em.is_a?(Array)
    rescue
    end
    '{"cherr":"","chk":-1,"d0":-1,"d1":-1,"d2":-1,"sp":' + (spc || -1).to_s +
      ',"eid":' + eid.to_s + ',"dmg":' + d.to_s + ',"nowin":' + w.to_s +
      ',"ms":' + (ms || -1).to_s + ',"mp":' + (mp || -1).to_s +
      ',"em":' + (em || -1).to_s + ',"ea":' + (ea || -1).to_s +
      ',"edf":' + (ed || -1).to_s + ',"ehp":' + (ehp || -1).to_s +
      ',"times":' + (tms || -1).to_s + '}'
  end
  def self.write_hunt
    # 导出每只怪的光环/猎手参数，供外部计算器使用
    begin
      _res, _ere = EnemyReady.hunter_damage
      out = []
      $game_map.events.each_value do |ev|
        next if ev == nil
        nm = ''
        begin
          nm = (ev.event != nil ? ev.event.name : ev.name).to_s
        rescue
          nm = ''
        end
        next unless nm[0, 6] == '怪物'
        eid = nm[6, 3].to_i
        h = _res[ev.id]
        next if h == nil
        out.push(eid.to_s + '\t' + h.to_s)
      end
      File.open('helper/io/dsh_hunt.txt', 'wb') { |f| f.write(out.join(10.chr)) }
    rescue
    end
  end
  def self.write_supskill
    # 每行：kind<TAB>value，值里如果有制表符换成空格
    begin
      out = []
      ($supskill || []).each do |it|
        next if it == nil
        k = it[0]
        v = it[1]
        extra = it[2]
        line = k.to_s + 9.chr + v.to_s.gsub(9.chr, ' ')
        line = line + 9.chr + extra.to_s.gsub(9.chr, ' ') if extra != nil
        out.push(line)
      end
      f = File.open('helper/io/dsh_supskill.txt', 'wb')
      f.write(out.join(10.chr))
      f.close
    rescue
    end
  end
  def self.write_resp(body)
    # 原子写：先写 .tmp 再替换，避免面板读到写了一半的响应
    begin
      tmp = IPCDIR + '/dsh_resp.tmp'
      f = File.open(tmp, 'wb')
      f.write(body)
      f.close
      begin
        File.delete(IPCDIR + '/dsh_resp.txt') if File.exist?(IPCDIR + '/dsh_resp.txt')
      rescue
      end
      File.rename(tmp, IPCDIR + '/dsh_resp.txt')
    rescue
    end
  end
  def self.track_kills
    # 不依赖 Game_Event#delete（实测根本不触发）：靠「事件消失」或
    # 「$game_variables[395] 里该事件的累计伤害被清空」来判定击杀。
    # 前者覆盖被 erase 的怪，后者覆盖 delete 清 395 的怪。
    begin
      _m = $game_map.map_id
      if @tk_map != _m
        @tk_map = _m
        @tk_seen = nil
        return
      end
      _cur = {}
      $game_map.events.each_value do |_ev|
        next if _ev == nil
        _nm = ''
        begin
          _nm = (_ev.event != nil ? _ev.event.name : '').to_s
        rescue
          _nm = ''
        end
        next unless _nm[0, 6] == '怪物'
        _id = _ev.id
        _dmg = nil
        begin
          _dmg = $game_variables[395][_m][_id]
        rescue
          _dmg = nil
        end
        _fp = ''
        begin
          _fp = _ev.character_name.to_s + '|' + (_dmg == nil ? '-' : _dmg.to_s)
        rescue
          _fp = 'ERR'
        end
        _cur[_id] = [_nm[6, 3].to_i, _nm, _dmg, _fp]
      end
      if @tk_seen == nil
        @tk_seen = _cur
        return
      end
      begin
        _chg = []
        _cur.each_key do |_id|
          _o = @tk_seen[_id]
          _n = _cur[_id]
          if _o == nil
            _chg.push('APPEAR ' + _id.to_s + ' eid=' + _n[0].to_s + ' fp=' + _n[3].to_s)
          elsif _o[3] != _n[3]
            _chg.push('CHANGE ' + _id.to_s + ' eid=' + _n[0].to_s + ' ' + _o[3].to_s + ' -> ' + _n[3].to_s)
          end
        end
        if _chg.size > 0
          _f = File.open('helper/io/dsh_kill_probe.txt', 'ab')
          _f.write(Time.now.strftime('%H:%M:%S') + ' ' + _chg.join(' ; ') + 10.chr)
          _f.close
        end
      rescue
      end
      _a = $game_actors[1]
      _eq = ''
      begin
        _eq = _a.equip_id.to_a.join(',')
      rescue
      end
      _atk = ''
      begin
        _atk = _a.atk.to_s
      rescue
        begin
          _atk = _a.str.to_s
        rescue
          _atk = 'ERR'
        end
      end
      _pdef = ''
      begin
        _pdef = _a.pdef.to_s
      rescue
        begin
          _pdef = _a.dex.to_s
        rescue
          _pdef = 'ERR'
        end
      end
      _pw = ''
      begin
        _pw = [_a.power1, _a.power2, _a.power3].join('/')
      rescue
      end
      _lines = []
      @tk_seen.each_key do |_id|
        _old = @tk_seen[_id]
        _now = _cur[_id]
        _why = nil
        if _now == nil
          _why = 'gone'
        elsif _old[2] != nil && _now[2] == nil
          _why = 'cleared'
        end
        next if _why == nil
        _eid = _old[0]
        _maxhp = 0
        begin
          _maxhp = $data_enemies[_eid].maxhp.to_i
        rescue
        end
        _dealt = _old[2].to_i
        _lines.push([Time.now.strftime('%m-%d %H:%M:%S'), _m.to_s, _id.to_s, _eid.to_s,
                     _old[1], _maxhp.to_s, _dealt.to_s, _a.level.to_s, _eq, _atk, _pdef, _pw].join("\t"))
      end
      if _lines.size > 0
        begin
          _f = File.open('helper/io/dsh_kills.jsonl', 'ab')
          _f.write(_lines.join(10.chr) + 10.chr)
          _f.close
        rescue
        end
      end
      @tk_seen = _cur
    rescue
    end
  end
  def self.mob_dmg
    begin
      track_kills
    rescue
    end
    begin
      write_hunt
    rescue
    end
    # 地图红字本体在 $event_damage（由「伤害显示」脚本写入，含光环/猎手）；
    # $event_enemy 是另一份不含光环的缓存，两者会差很多（例：石像鬼 48412 vs 25282）。
    # 所以先用 $event_enemy 取 nowin/耗蓝，再用 $event_damage 覆盖伤害值。
    begin
      rows = {}
      $event_enemy.each_key do |_id|
        _e = $event_enemy[_id]
        next if _e == nil
        _ev = $game_map.events[_id]
        next if _ev == nil
        _nm = ''
        begin
          _nm = (_ev.event != nil ? _ev.event.name : '').to_s
        rescue
          _nm = ''
        end
        next unless _nm[0, 6] == '怪物'
        _eid = _nm[6, 3].to_i
        rows[_eid] = [_e.got_nowin.to_i, _e.got_spcost.to_i, _e.got_damage.to_i]
      end
      begin
        if defined?($event_damage) && $event_damage != nil
          $event_damage.each_key do |_id|
            _d = $event_damage[_id]
            next if _d == nil
            _ev = $game_map.events[_id]
            next if _ev == nil
            _nm = ''
        begin
          _nm = (_ev.event != nil ? _ev.event.name : '').to_s
        rescue
          _nm = ''
        end
            next unless _nm[0, 6] == '怪物'
            _eid = _nm[6, 3].to_i
            _r = rows[_eid] || [0, 0, 0]
            _r[2] = _d.to_i
            rows[_eid] = _r
          end
        end
      rescue
      end
      out = []
      rows.each_key { |_k| _v = rows[_k]; out.push(_k.to_s + '|' + _v[0].to_s + '|' + _v[1].to_s + '|' + _v[2].to_s) }
      if out.size > 0
        begin
          File.open('helper/io/dsh_mobcur.txt', 'wb') { |f| f.write(out.join(10.chr)) }
        rescue
        end
      end
    rescue
    end
    '[]'
  end
  def self.snap_state(a)
    {
      :eq => a.equip_id.clone,
      :v285 => ($game_variables[285].is_a?(Array) ? $game_variables[285].clone : nil),
      :party => ($game_party.instance_variable_get('@weapons').is_a?(Hash) ? $game_party.instance_variable_get('@weapons').clone : nil),
      :hp => a.hp,
      :sp => a.sp,
      :hprate => a.hprate,
      :sprate => a.sprate
    }
  end
  def self.restore_state(a, s)
    begin
      a.equip_id = s[:eq].clone
      if s[:v285] != nil
        $game_variables[285] = s[:v285].clone
      end
      if s[:party] != nil
        $game_party.instance_variable_set('@weapons', s[:party].clone)
      end
      a.hp = s[:hp]
      a.sp = s[:sp]
      a.hprate = s[:hprate]
      a.sprate = s[:sprate]
    rescue
    end
  end
  def self.floor_enemy?(eid)
    begin
      return ($floorenemies || []).include?(eid)
    rescue
      return false
    end
  end
  def self.floor_damage(eid)
    # 复刻 EnemyReady.refresh 里领域怪红字的算法：
    #   gw = [eid] + $game_variables[374]（基恩载具，若 375 非空）
    #   result 来自 $game_variables[139] 里与该怪元素克制匹配的条目
    #   Enemy_property.new(gw, 0, result).got_damage
    _gw = [eid]
    begin
      _gw += $game_variables[374] if $game_variables[375] != []
    rescue
    end
    _r = []
    begin
      _seen = {}
      for qi in ($game_variables[139] || [])
        next if qi == nil || qi[0] == 213
        _ev = nil
        begin
          _ev = $game_map.events[qi[1]]
        rescue
        end
        next if _ev == nil
        _nm = ''
        begin
          _nm = (_ev.event != nil ? _ev.event.name : _ev.name).to_s
        rescue
          _nm = ''
        end
        next if _nm.split('怪物')[1].to_i != eid
        next if $data_enemies[eid].element_ranks[qi[0]] != 1
        next if _seen[[qi[0], eid]] != nil
        _seen[[qi[0], eid]] = 1
        _r.push([qi[0], qi[4]])
      end
    rescue
    end
    Enemy_property.new(_gw, 0, _r).got_damage
  end
  def self.equip_eval_hunt(a, eid, ev, arr, slots)
    # 与地图红字一致：先取猎手/光环参数
    hunt = nil
    heid = eid
    begin
      # 优先用显伤那次 hunter_damage 的记录（同源）；拿不到再现场调一次
      if $dsh_hunt_rec != nil && $dsh_hunt_rec[ev.id] != nil
        hunt = $dsh_hunt_rec[ev.id]
      else
        _res, _ere = EnemyReady.hunter_damage
        hunt = _res[ev.id]
        heid = _ere[ev.id] || eid
      end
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
      if hunt != nil
        sign = hunt.index('|')
        if sign == nil
          d = Enemy_property.new(hunt, ev.id).got_damage
        else
          d = Enemy_property.new(hunt[0, sign], ev.id, hunt[sign + 1, hunt.size - sign - 1]).got_damage
        end
        _br = 'hunt'
      elsif floor_enemy?(eid)
        # 领域怪：红字走 $floorenemies/$fledam，必须复刻那条构造才对得上
        d = floor_damage(eid)
        _br = 'floor'
      else
        d = Enemy_property.new(heid, ev.id).got_damage
        _br = 'plain'
      end
    rescue
      d = -1
      _br = 'ERR ' + ($!.message.to_s rescue '')
    ensure
      restore_state(a, s)
    end
    d
  end
  def self.equip_eval(a, eid, ev, arr, slots)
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
      d = Enemy_property.new(eid, ev.id).got_damage
    rescue
      d = -1
      begin
        @chk_err = $!.message.to_s
      rescue
      end
    ensure
      restore_state(a, s)
    end
    d
  end
  def self.gear_trial
    a = $game_actors[1]
    a.equip_id = [0, 0, 0, 0, 0, 0] if a.equip_id.nil?
    while a.equip_id.size < 6
      a.equip_id.push(0)
    end
    stat_sig = $game_map.map_id.to_s + '|' + a.equip_id.join(',') + '|' + a.str.to_s + '|' + a.dex.to_s + '|' + a.shield.to_s + '|' + a.atkspeed.to_s
    if @gt_stat_sig != stat_sig
      @gt_cache = {}
      @gt_stat_sig = stat_sig
      @gt_rot = 0
    end
    @gt_cache = {} if @gt_cache.nil?
    owned = []
    begin
      w = $game_party.instance_variable_get('@weapons')
      w.each_key { |k| owned.push(k) if w[k].to_i > 0 } if w.is_a?(Hash)
    rescue
    end
    owned = owned.uniq
    slots = $game_variables[159]
    px = $game_player.x
    py = $game_player.y
    cands = []
    for e in $game_map.events.values
      next if e.nil?
      n = e.name.to_s
      next unless n[0, 6] == '怪物'
      d = (e.x - px).abs + (e.y - py).abs
      cands.push([d, e])
    end
    cands = cands.sort_by { |x| x[0] }
    return '[]' if cands.size == 0
    idxs = []
    k = 0
    while k < cands.size and k < 6
      idxs.push(k)
      k += 1
    end
    for idx in idxs
      pair = cands[idx]
      e = pair[1]
      eid = e.name.to_s[6, 3].to_i
      next if @gt_cache[eid] != nil
      base = -1
      begin
        base = Enemy_property.new(eid, e.id).got_damage
      rescue
        base = -1
      end
      cur_est = -1
      begin
        cur_est = Enemy_property.new(eid, e.id).got_damage
      rescue
        cur_est = -1
      end
      items = []
      eq = a.equip_id.clone
      owned2 = owned.clone
      owned2.push(nil)
      for gid in owned2
        if gid != nil && eq.include?(gid)
          next
        end
        for slot in 0...slots
          old = eq[slot]
          dmg = -1
          begin
            try_equip(a, slot, gid)
            dmg = Enemy_property.new(eid, e.id).got_damage
          rescue
          end
          try_equip(a, slot, old)
          gid_s = gid == nil ? 0 : gid
          items.push('{"id":' + gid_s.to_s + ',"slot":' + (slot + 1).to_s + ',"dmg":' + dmg.to_s + '}')
        end
      end
      @gt_cache[eid] = '{"eid":' + eid.to_s + ',"base":' + base.to_s + ',"items":[' + items.join(',') + ']}'
    end
    @gt_rot = @gt_rot + 1
    out = []
    for pair in cands
      eid = pair[1].name.to_s[6, 3].to_i
      out.push(@gt_cache[eid]) if @gt_cache[eid] != nil
    end
    '[' + out.join(',') + ']'
  end
  def self.eval_loadout(a, eid, ev, arr, slots)
    equip_eval(a, eid, ev, arr, slots)
  end
  def self.eval_sp(a, eid, ev, arr, slots)
    s = snap_state(a)
    v = -1
    begin
      i = 0
      while i < slots
        a.equip_id = [0, 0, 0, 0, 0, 0] if a.equip_id.nil?
        cur = a.equip_id[i]
        val = arr[i] == nil ? 0 : arr[i]
        a.equip(i, val) if cur != val
        i += 1
      end
      v = Enemy_property.new(eid, ev.id).got_spcost
    rescue
      v = -1
    ensure
      restore_state(a, s)
    end
    v
  end
  def self.gear_trial
    a = $game_actors[1]
    a.equip_id = [0, 0, 0, 0, 0, 0] if a.equip_id.nil?
    while a.equip_id.size < 6
      a.equip_id.push(0)
    end
    stat_sig = $game_map.map_id.to_s + '|' + a.equip_id.join(',') + '|' + a.str.to_s + '|' + a.dex.to_s + '|' + a.shield.to_s + '|' + a.atkspeed.to_s
    if @gt_stat_sig != stat_sig
      @gt_cache = {}
      @gt_stat_sig = stat_sig
      @gt_rot = 0
    end
    @gt_cache = {} if @gt_cache.nil?
    owned = []
    begin
      w = $game_party.instance_variable_get('@weapons')
      w.each_key { |k| owned.push(k) if w[k].to_i > 0 } if w.is_a?(Hash)
    rescue
    end
    owned = owned.uniq
    slots = $game_variables[159]
    px = $game_player.x
    py = $game_player.y
    cands = []
    for e in $game_map.events.values
      next if e.nil?
      n = e.name.to_s
      next unless n[0, 6] == '怪物'
      d = (e.x - px).abs + (e.y - py).abs
      cands.push([d, e])
    end
    cands = cands.sort_by { |x| x[0] }
    return '[]' if cands.size == 0
    idxs = []
    k = 0
    while k < cands.size and k < 6
      idxs.push(k)
      k += 1
    end
    for idx in idxs
      pair = cands[idx]
      e = pair[1]
      eid = e.name.to_s[6, 3].to_i
      next if @gt_cache[eid] != nil
      base = -1
      begin
        base = Enemy_property.new(eid, e.id).got_damage
      rescue
        base = -1
      end
      cur_est = -1
      begin
        cur_est = Enemy_property.new(eid, e.id).got_damage
      rescue
        cur_est = -1
      end
      items = []
      eq = a.equip_id.clone
      owned2 = owned.clone
      owned2.push(nil)
      for gid in owned2
        if gid != nil && eq.include?(gid)
          next
        end
        for slot in 0...slots
          old = eq[slot]
          dmg = -1
          begin
            try_equip(a, slot, gid)
            dmg = Enemy_property.new(eid, e.id).got_damage
          rescue
          end
          try_equip(a, slot, old)
          gid_s = gid == nil ? 0 : gid
          items.push('{"id":' + gid_s.to_s + ',"slot":' + (slot + 1).to_s + ',"dmg":' + dmg.to_s + '}')
        end
      end
      @gt_cache[eid] = '{"eid":' + eid.to_s + ',"base":' + base.to_s + ',"items":[' + items.join(',') + ']}'
    end
    @gt_rot = @gt_rot + 1
    out = []
    for pair in cands
      eid = pair[1].name.to_s[6, 3].to_i
      out.push(@gt_cache[eid]) if @gt_cache[eid] != nil
    end
    '[' + out.join(',') + ']'
  end
  def self.eval_loadout(a, eid, ev, arr, slots)
    equip_eval(a, eid, ev, arr, slots)
  end
  def self.eval_sp(a, eid, ev, arr, slots)
    old = a.equip_id.clone
    v = -1
    begin
      i = 0
      while i < slots
        try_equip(a, i, arr[i])
        i += 1
      end
      v = Enemy_property.new(eid, ev.id).got_spcost
    rescue
      v = -1
    ensure
      i = 0
      while i < 6
        val = i < old.size ? old[i] : 0
        try_equip(a, i, val)
        i += 1
      end
    end
    v
  end
  def self.best_gear
    a = $game_actors[1]
    a.equip_id = [0, 0, 0, 0, 0, 0] if a.equip_id.nil?
    while a.equip_id.size < 6
      a.equip_id.push(0)
    end
    slots = $game_variables[159]
    sig = $game_map.map_id.to_s + '|' + a.equip_id.join(',') + '|' + a.str.to_s + '|' + a.dex.to_s + '|' + a.shield.to_s + '|' + a.atkspeed.to_s
    if @bg_sig != sig
      @bg_sig = sig
      @bg_cache = {}
      @bg_rot = 0
    end
    @bg_cache = {} if @bg_cache.nil?
    owned = []
    begin
      w = $game_party.instance_variable_get('@weapons')
      w.each_key { |k| owned.push(k) if w[k].to_i > 0 } if w.is_a?(Hash)
    rescue
    end
    owned = owned.uniq
    px = $game_player.x
    py = $game_player.y
    cands = []
    for e in $game_map.events.values
      next if e.nil?
      n = e.name.to_s
      next unless n[0, 6] == '怪物'
      cands.push([(e.x - px).abs + (e.y - py).abs, e])
    end
    cands = cands.sort_by { |x| x[0] }
    return '[]' if cands.size == 0
    budget = 1
    k = 0
    while k < budget && k < cands.size
      ev = cands[(@bg_rot + k) % cands.size][1]
      eid = ev.name.to_s[6, 3].to_i
      if @bg_cache[eid].nil?
        cur = a.equip_id.clone
        base = equip_eval(a, eid, ev, cur, slots)
        best = cur.clone
        bestd = base
        if base >= 0
          cand_list = [0]
          owned.each { |g| cand_list.push(g) }
          rounds = 0
          while rounds < 1
            improved = false
            s = 0
            while s < slots
              ci = 0
              while ci < cand_list.size
                gid = cand_list[ci]
                ci += 1
                next if gid != 0 && best.include?(gid)
                trial = best.clone
                trial[s] = gid
                d = equip_eval(a, eid, ev, trial, slots)
                if d >= 0 && (bestd < 0 || d < bestd)
                  best = trial
                  bestd = d
                  improved = true
                end
              end
              s += 1
            end
            rounds += 1
            break unless improved
          end
        end
        ids = []
        i = 0
        while i < slots
          ids.push(best[i].nil? ? 0 : best[i])
          i += 1
        end
        @bg_cache[eid] = '{"eid":' + eid.to_s + ',"base":' + base.to_s + ',"best":[' + ids.join(',') + '],"dmg":' + bestd.to_s + ',"sp":-1}'
      end
      k += 1
    end
    @bg_rot = (@bg_rot + budget) % cands.size
    out = []
    for pair in cands
      eid = pair[1].name.to_s[6, 3].to_i
      out.push(@bg_cache[eid]) if @bg_cache[eid] != nil
    end
    '[' + out.join(',') + ']'
  end
  def self.gr_test(a, eid, ev, slots, s, gid, old)
    added = false
    begin
      if gid != 0 && $game_party.weapon_number(gid) <= 0
        $game_party.gain_weapon(gid, 1)
        added = true
      end
      a.equip(s, gid)
    rescue
      return -1
    ensure
      begin
        a.equip(s, old == nil ? 0 : old)
      rescue
      end
      if added
        begin
          $game_party.lose_weapon(gid, 1)
        rescue
        end
      end
    end
    -1
  end
  def self.gr_eval(a, eid, ev, slots, s, gid)
    old = a.equip_id[s]
    added = false
    d = -1
    begin
      if gid != 0 && $game_party.weapon_number(gid) <= 0
        $game_party.gain_weapon(gid, 1)
        added = true
      end
      a.equip(s, gid)
      d = Enemy_property.new(eid, ev.id).got_damage
    rescue
      d = -1
    ensure
      begin
        a.equip(s, old == nil ? 0 : old)
      rescue
      end
      if added
        begin
          $game_party.lose_weapon(gid, 1)
        rescue
        end
      end
    end
    d
  end
  def self.gr_write_cache
    begin
      f = File.open('dsh_gear.txt', 'wb')
      @gr_cache.each_key do |k|
        f.write(@gr_cache[k] + 10.chr)
      end
      f.close
    rescue
    end
  end
  def self.gear_recommend
    a = $game_actors[1]
    a.equip_id = [0, 0, 0, 0, 0, 0] if a.equip_id.nil?
    while a.equip_id.size < 6
      a.equip_id.push(0)
    end
    slots = $game_variables[159]
    sig = $game_map.map_id.to_s + '|' + a.equip_id.join(',') + '|' + a.str.to_s + '|' + a.dex.to_s + '|' + a.shield.to_s
    @gr_tick = (@gr_tick || 0) + 1
    return if (@gr_tick % 10) != 0
    if @gr_sig != sig
      @gr_sig = sig
      @gr_cache = {}
      @gr_rot = 0
    end
    @gr_cache = {} if @gr_cache.nil?
    px = $game_player.x
    py = $game_player.y
    cands = []
    for e in $game_map.events.values
      next if e.nil?
      n = e.name.to_s
      next unless n[0, 6] == '怪物'
      cands.push([(e.x - px).abs + (e.y - py).abs, e])
    end
    return if cands.size == 0
    cands = cands.sort_by { |x| x[0] }
    k = 0
    while k < 2 && k < cands.size
      ev = cands[(@gr_rot + k) % cands.size][1]
      eid = ev.name.to_s[6, 3].to_i
      if @gr_cache[eid].nil?
        @gr_cache[eid] = compute_one(a, slots, eid, ev)
      end
      k += 1
    end
    @gr_rot = (@gr_rot + 2) % cands.size
    gr_write_cache
  end
  def self.compute_one(a, slots, eid, ev)
    @dbg = []
    owned = []
    begin
      w = $game_party.instance_variable_get('@weapons')
      w.each_key { |k| owned.push(k) if w[k].to_i > 0 } if w.is_a?(Hash)
    rescue
    end
    owned = owned.uniq
    orig = a.equip_id.clone
    cands = [0]
    owned.each { |g| cands.push(g) }
    i = 0
    while i < slots
      g = orig[i]
      cands.push(g) if g != nil && g != 0 && !cands.include?(g)
      i += 1
    end
    base = -1
    begin
      base = Enemy_property.new(eid, ev.id).got_damage
    rescue
      base = -1
    end
    if base >= 9999999999999
      return eid.to_s + '|' + base.to_s + '||' + base.to_s
    end
    best_d = base
    best_ids = []
    i = 0
    while i < slots
      best_ids.push(orig[i].nil? ? 0 : orig[i])
      i += 1
    end
    if slots <= 2
      list = cands
      a1 = list
      a1.each do |g1|
        a2 = list
        a2.each do |g2|
          next if g1 == g2 && g1 != 0
          if slots == 2 && g1 != 0 && g2 != 0 && g1 == g2
            next
          end
          assign2(a, slots, g1, g2)
          d = -1
          begin
            d = Enemy_property.new(eid, ev.id).got_damage
          rescue
            d = -1
          end
          @dbg.push(eid.to_s + '|g' + g1.to_s + ',' + g2.to_s + '|d' + d.to_s) if @dbg.size < 40
          if d != -1 && d < best_d
            best_d = d
            best_ids = [g1, g2]
          end
        end
      end
      restore_all(a, orig, slots)
    else
      rounds = 0
      while rounds < 2
        improved = false
        s = 0
        while s < slots
          old = a.equip_id[s]
          ci = 0
          while ci < cands.size
            gid = cands[ci]
            ci += 1
            next if gid == old
            d = gr_eval(a, eid, ev, slots, s, gid)
            @dbg.push(eid.to_s + '|s' + (s + 1).to_s + '|g' + gid.to_s + '|d' + d.to_s) if @dbg.size < 40
            if d != -1 && d < best_d
              best_d = d
              best_ids[s] = gid
              improved = true
              begin
                a.equip(s, gid)
              rescue
              end
            end
          end
          s += 1
        end
        rounds += 1
        break unless improved
      end
      restore_all(a, orig, slots)
    end
    begin
      f = File.open('helper/io/dsh_gear_dbg.txt', 'ab')
      f.write('-- eid=' + eid.to_s + ' base=' + base.to_s + 10.chr)
      @dbg.each { |ln| f.write(ln + 10.chr) }
      f.close
    rescue
    end
    eid.to_s + '|' + base.to_s + '|' + best_ids.join(',') + '|' + best_d.to_s
  end
  def self.assign2(a, slots, g1, g2)
    begin
      a.equip(0, g1)
    rescue
    end
    if slots >= 2
      begin
        a.equip(1, g2)
      rescue
      end
    end
  end
  def self.restore_all(a, orig, slots)
    i = 0
    while i < slots
      begin
        a.equip(i, orig[i].nil? ? 0 : orig[i])
      rescue
      end
      i += 1
    end
  end
  def self.gr_eval(a, eid, ev, slots, s, gid)
    old = a.equip_id[s]
    added = false
    d = -1
    begin
      if gid != 0 && $game_party.weapon_number(gid) <= 0
        $game_party.gain_weapon(gid, 1)
        added = true
      end
      a.equip(s, gid)
      d = Enemy_property.new(eid, ev.id).got_damage
    rescue
      d = -1
    ensure
      begin
        a.equip(s, old == nil ? 0 : old)
      rescue
      end
      if added
        begin
          $game_party.lose_weapon(gid, 1)
        rescue
        end
      end
    end
    d
  end
  def self.gr_write_cache
    begin
      f = File.open('dsh_gear.txt', 'wb')
      @gr_cache.each_key do |k|
        f.write(@gr_cache[k] + 10.chr)
      end
      f.close
    rescue
    end
  end
  def self.gear_recommend
    a = $game_actors[1]
    a.equip_id = [0, 0, 0, 0, 0, 0] if a.equip_id.nil?
    while a.equip_id.size < 6
      a.equip_id.push(0)
    end
    slots = $game_variables[159]
    sig = $game_map.map_id.to_s + '|' + a.equip_id.join(',') + '|' + a.str.to_s + '|' + a.dex.to_s + '|' + a.shield.to_s
    @gr_tick = (@gr_tick || 0) + 1
    return if (@gr_tick % 10) != 0
    if @gr_sig != sig
      @gr_sig = sig
      @gr_cache = {}
      @gr_rot = 0
    end
    @gr_cache = {} if @gr_cache.nil?
    px = $game_player.x
    py = $game_player.y
    cands = []
    for e in $game_map.events.values
      next if e.nil?
      n = e.name.to_s
      next unless n[0, 6] == '怪物'
      cands.push([(e.x - px).abs + (e.y - py).abs, e])
    end
    return if cands.size == 0
    cands = cands.sort_by { |x| x[0] }
    k = 0
    while k < 2 && k < cands.size
      ev = cands[(@gr_rot + k) % cands.size][1]
      eid = ev.name.to_s[6, 3].to_i
      if @gr_cache[eid].nil?
        @gr_cache[eid] = compute_one(a, slots, eid, ev)
      end
      k += 1
    end
    @gr_rot = (@gr_rot + 2) % cands.size
    gr_write_cache
  end
  def self.compute_one(a, slots, eid, ev)
    @dbg = []
    owned = []
    begin
      w = $game_party.instance_variable_get('@weapons')
      w.each_key { |k| owned.push(k) if w[k].to_i > 0 } if w.is_a?(Hash)
    rescue
    end
    owned = owned.uniq
    base = -1
    begin
      base = Enemy_property.new(eid, ev.id).got_damage
    rescue
      base = -1
    end
    return eid.to_s + '|' + base.to_s + '||' + base.to_s if base >= 9999999999999
    best_d = base
    best_ids = []
    i = 0
    while i < slots
      best_ids.push(a.equip_id[i].nil? ? 0 : a.equip_id[i])
      i += 1
    end
    orig = a.equip_id.clone
    rounds = 0
    while rounds < 2
      improved = false
      s = 0
      while s < slots
        old = best_ids[s]
        cands = [0]
        owned.each { |g| cands.push(g) }
        ci = 0
        while ci < cands.size
          gid = cands[ci]
          ci += 1
          next if gid != 0 && gid == old
          next if gid != 0 && best_ids.include?(gid)
          d = gr_eval(a, eid, ev, slots, s, gid)
          @dbg.push(eid.to_s + '|s' + (s + 1).to_s + '|g' + gid.to_s + '|d' + d.to_s)
          if d != -1 && d < best_d
            best_d = d
            best_ids[s] = gid
            improved = true
            begin
              a.equip(s, gid)
            rescue
            end
          end
        end
        s += 1
      end
      rounds += 1
      break unless improved
    end
    i = 0
    while i < slots
      begin
        a.equip(i, orig[i].nil? ? 0 : orig[i])
      rescue
      end
      i += 1
    end
    begin
      f = File.open('helper/io/dsh_gear_dbg.txt', 'ab')
      f.write('-- eid=' + eid.to_s + ' base=' + base.to_s + 10.chr)
      @dbg.each { |ln| f.write(ln + 10.chr) }
      f.close
    rescue
    end
    eid.to_s + '|' + base.to_s + '|' + best_ids.join(',') + '|' + best_d.to_s
  end
  def self.gr_eval(a, eid, ev, slots, s, gid)
    old = a.equip_id[s]
    added = false
    d = -1
    begin
      if gid != 0 && $game_party.weapon_number(gid) <= 0
        $game_party.gain_weapon(gid, 1)
        added = true
      end
      a.equip(s, gid)
      d = Enemy_property.new(eid, ev.id).got_damage
    rescue
      d = -1
    ensure
      begin
        a.equip(s, old == nil ? 0 : old)
      rescue
      end
      if added
        begin
          $game_party.lose_weapon(gid, 1)
        rescue
        end
      end
    end
    d
  end
  def self.read_stats(a)
    atk = 0
    defv = 0
    ar = 0
    reg = 0
    begin
      atk = a.atk
    rescue
      begin
        atk = a.str
      rescue
        atk = 0
      end
    end
    begin
      defv = a.def
    rescue
      begin
        defv = a.dex
      rescue
        defv = 0
      end
    end
    begin
      ar = a.armor
    rescue
      ar = 0
    end
    begin
      reg = a.hprecover
    rescue
      reg = 0
    end
    [atk.to_i, defv.to_i, ar.to_i, reg.to_i]
  end
  def self.item_stats
    a = $game_actors[1]
    a.equip_id = [0, 0, 0, 0, 0, 0] if a.equip_id.nil?
    while a.equip_id.size < 6
      a.equip_id.push(0)
    end
    slots = $game_variables[159]
    owned = []
    begin
      w = $game_party.instance_variable_get('@weapons')
      w.each_key { |k| owned.push(k) if w[k].to_i > 0 } if w.is_a?(Hash)
    rescue
    end
    owned = owned.uniq
    sig = $game_map.map_id.to_s + '|' + owned.join(',') + '|' + slots.to_s
    return if @item_sig == sig
    @item_sig = sig
    orig = a.equip_id.clone
    i = 0
    while i < slots
      try_equip(a, i, 0)
      i += 1
    end
    base = read_stats(a)
    lines = ['0|' + base.join(',')]
    owned.each do |g|
      next if g == 0
      begin
        try_equip(a, 0, g)
        s = read_stats(a)
        lines.push(g.to_s + '|' + s.join(','))
      rescue
      end
    end
    i = 0
    while i < 6
      try_equip(a, i, orig[i])
      i += 1
    end
    begin
      f = File.open('helper/io/dsh_items.txt', 'wb')
      f.write(lines.join(10.chr))
      f.close
    rescue
    end
  end
  def self.opt_sig
    a = $game_actors[1]
    $game_map.map_id.to_s + '|' + a.str.to_s + '|' + a.dex.to_s + '|' + a.shield.to_s + '|' + a.hp.to_s + '|' + a.maxhp.to_s + '|' + a.equip_id.join(',')
  end
  def self.opt_tick
    sig = opt_sig
    if @dm_sig != sig
      @dm_sig = sig
      @dmcache = {}
    end
    @dmcache = {} if @dmcache.nil?
    if @job != nil
      # 玩家切图/进菜单时 Scene_Map 不更新，job 会停住并堵死后续请求 → 超过 10 秒作废
      begin
        _age = (@job[:t] == nil ? 0.0 : (Time.now.to_f - @job[:t].to_f))
        if _age > 10.0
          write_resp(@job[:id].to_s + '|err|timeout' + 10.chr)
          @job = nil
        end
      rescue
      end
    end
    if @job != nil
      begin
        jf = File.open('dsh_job.txt', 'wb')
        jf.write('job ' + @job[:cursor].to_s + '/' + @job[:cands].size.to_s)
        jf.close
      rescue
      end
      begin
        arr = @job[:cands][@job[:cursor]]
        _tag = (@job[:tags] || [])[@job[:cursor]].to_s
        key = @job[:eid].to_s + '|' + arr.join(',') + '|' + _tag
        d = @dmcache[key]
        if d == nil
          # 带技能标签（k<slot>_<id>）时，临时把技能放进 combo 再求值，结束后还原
          _slot = -1
          _sid = 0
          begin
            if _tag =~ /^k(\d+)_(\d+)$/
              _slot = $1.to_i
              _sid = $2.to_i
            end
          rescue
          end
          _old = nil
          _had = false
          _was = nil
          begin
            if _slot >= 0 && _sid > 0
              _was = $game_variables[183]
              _cv = _was
              if _cv == nil
                _cv = []
                $game_variables[183] = _cv
              end
              _old = _cv[_slot]
              _had = true
              _cv[_slot] = _sid
              $game_variables[183] = _cv
            end
            d = equip_eval_hunt($game_actors[1], @job[:eid], @job[:ev], arr, @job[:slots])
          ensure
            begin
              if _had
                # 用保存下来的引用还原，不重新读取（避免中途被置 nil 时把整份技能表弄丢）
                if _was == nil
                  $game_variables[183] = []
                else
                  _was[_slot] = _old
                  $game_variables[183] = _was
                end
              end
            rescue
            end
          end
          @dmcache[key] = d if d != -1
        end
        @job[:res].push([arr, d])
        @job[:cursor] += 1
        if @job[:cursor] >= @job[:cands].size
          _body = @job[:id] + '|ok' + 10.chr
          @job[:res].each do |pair|
            _body = _body + pair[0].map { |g| g == nil ? 0 : g }.join(',') + '|' + pair[1].to_s + 10.chr
          end
          write_resp(_body)
          @job = nil
        end
        return
      rescue => e
        begin
          ef = File.open('dsh_opt_err.txt', 'ab')
          ef.write(e.message.to_s + 10.chr)
          ef.close
        rescue
        end
        write_resp(@job[:id] + '|err' + 10.chr)
        @job = nil
        return
      end
    end
    @opt_tick = (@opt_tick || 0) + 1
    if (@opt_tick % 10) == 0
      begin
        bf = File.open('dsh_opt_beat.txt', 'wb')
        bf.write((@job == nil ? 'idle' : 'job') + '|req=' + File.exist?(IPCDIR + '/dsh_req.txt').to_s + '|tick=' + @opt_tick.to_s)
        bf.close
      rescue
      end
    end
    return if (@opt_tick % 10) != 0
    req = IPCDIR + '/dsh_req.txt'
    return unless File.exist?(req)
    txt = ''
    begin
      txt = File.read(req)
    rescue
      return
    end
    # 用内容而不是 mtime 判重：mtime 只有秒级精度，连续两次求值会被当成同一请求丢掉
    return if txt == @opt_req_last
    @opt_req_last = txt
    parts = txt.strip.split('|')
    return if parts.size < 5
    return if parts[4].to_s.strip == ''
    id = parts[0]
    eid = parts[2].to_i
    slots = parts[3].to_i
    slots = $game_variables[159] if slots <= 0
    target = nil
    # 第 6 字段是可选的 evid：同 eid 可能有多个刷新点，红字/光环各不相同，
    # 必须按面板显示的那个事件求值，否则会拿 A 点的结果去比 B 点的红字。
    _want_evid = 0
    begin
      _want_evid = parts[5].to_i if parts.size > 5
    rescue
      _want_evid = 0
    end
    if _want_evid > 0
      begin
        _ev2 = $game_map.events[_want_evid]
        if _ev2 != nil
          _nm2 = ''
          begin
            _nm2 = (_ev2.event != nil ? _ev2.event.name : '').to_s
          rescue
            _nm2 = ''
          end
        end
        if _ev2 != nil && _nm2[0, 6] == '怪物' && _nm2[6, 3].to_i == eid
          target = _ev2
        end
      rescue
      end
    end
    if target == nil
      for e in $game_map.events.values
        next if e.nil?
        nm = e.name.to_s
        next unless nm[0, 6] == '怪物'
        if nm[6, 3].to_i == eid
          target = e
          break
        end
      end
    end
    if target == nil
      write_resp(id + '|err|' + eid.to_s + 10.chr)
      return
    end
    cands = []
    parts[4].split(';').each do |one|
      next if one.strip == ''
      arr = one.split(',').map { |x| x.to_i }
      cands.push(arr)
    end
    return if cands.size == 0
    # parts[1] 是每个候选的技能标签（用 ; 分隔，空表示不带技能），与 cands 一一对应
    tags = []
    begin
      tags = parts[1].to_s.split(';', -1)
    rescue
      tags = []
    end
    tags = [''] if tags.size == 0
    while tags.size < cands.size
      tags.push('')
    end
    tags = tags[0, cands.size]
    @job = {:id => id, :eid => eid, :ev => target, :slots => slots,
            :cands => cands, :tags => tags, :cursor => 0, :res => [],
            :t => Time.now.to_f}
  end
  def self.mob_steps
    px = $game_player.x
    py = $game_player.y
    w = $game_map.width
    h = $game_map.height
    dist = {}
    dist[[px, py]] = 0
    qx = [px]
    qy = [py]
    head = 0
    dirs = [[0, -1, 8], [0, 1, 2], [-1, 0, 4], [1, 0, 6]]
    while head < qx.size
      cx = qx[head]
      cy = qy[head]
      head += 1
      cd = dist[[cx, cy]]
      dirs.each do |d|
        nx = cx + d[0]
        ny = cy + d[1]
        next if nx < 0 || ny < 0 || nx >= w || ny >= h
        next if dist.key?([nx, ny])
        ok = false
        begin
          ok = $game_player.passable?(nx, ny, d[2])
        rescue
          ok = false
        end
        next unless ok
        dist[[nx, ny]] = cd + 1
        qx.push(nx)
        qy.push(ny)
      end
    end
    out = []
    for e in $game_map.events.values
      next if e.nil?
      nm = e.name.to_s
      next unless nm[0, 6] == '怪物'
      eid = nm[6, 3].to_i
      best = -1
      [[0, -1], [0, 1], [-1, 0], [1, 0]].each do |d|
        nx = e.x + d[0]
        ny = e.y + d[1]
        v = dist[[nx, ny]]
        if v != nil && (best < 0 || v < best)
          best = v
        end
      end
      out.push([e.x, e.y, eid, best])
    end
    '[' + out.map { |a| '[' + a[0].to_s + ',' + a[1].to_s + ',' + a[2].to_s + ',' + a[3].to_s + ']' }.join(',') + ']'
  end
  def self.mobs_all
    out = []
    for e in $game_map.events.values
      next if e.nil?
      out.push('{"n":"' + e.name.to_s + '","x":' + e.x.to_s + ',"y":' + e.y.to_s + ',"ev":' + e.id.to_s + '}')
    end
    '[' + out.join(',') + ']'
  end
  def self.panel
    begin
      _off_path = File.join(File.dirname(PATH), 'helper', 'io', 'panel_off.flag')
      if FileTest.exist?(_off_path)
        @sp.visible = false if @sp != nil
        return
      end
      @sp.visible = true if @sp != nil
    rescue
    end
    if @sp.nil?
      @sp = Sprite.new
      @sp.bitmap = Bitmap.new(400, 462)
      w = 800
      begin
        txt0 = File.open('Game.ini', 'rb') { |f| f.read }
        if txt0 =~ /width\s*=\s*(\d+)/
          w = $1.to_i
        end
      rescue
      end
      @sp.x = w - 404
      @sp.y = 6
      @sp.z = 9999
    end
    txt = ''
    begin
      if File.exist?(NEXT)
        f = File.open(NEXT, 'rb')
        txt = f.read
        f.close
      end
    rescue
      txt = ''
    end
    fixed = []
    scroll = []
    mark = false
    txt.split(10.chr).each do |line|
      if line == 'P'
        mark = true
        next
      end
      if mark
        scroll.push(line)
      else
        fixed.push(line)
      end
    end
    rows = 24
    avail = rows - fixed.size - 1
    avail = 1 if avail < 1
    @poff = 0 if @poff.nil?
    if @pend
      @pend = false
      @poff += avail
      @poff = 0 if @poff >= scroll.size
    end
    if scroll.size > avail
      pg = (@poff / avail) + 1
      tp = (scroll.size.to_f / avail).ceil
      fixed[0] = fixed[0].to_s + '  ' + pg.to_s + '/' + tp.to_s
    end
    shown = fixed + ['P'] + (scroll[@poff, avail] || [])
    sig = txt + '|' + @poff.to_s
    return if sig == @last
    @last = sig
    b = @sp.bitmap
    b.clear
    b.fill_rect(0, 0, 400, 462, Color.new(0, 0, 0, 165))
    b.font.size = 13
    y = 6
    shown.each do |line|
      break if y > 444
      parts = line.split('|')
      tag = parts[0].to_s
      if tag == 'H'
        b.font.color = Color.new(150, 210, 255, 255)
        b.draw_text(4, y, 392, 18, parts[1].to_s)
      elsif tag == 'M'
        b.font.color = Color.new(235, 235, 235, 255)
        b.draw_text(4, y, 200, 18, parts[1].to_s)
        pal = [Color.new(120, 235, 140, 255), Color.new(235, 235, 255, 255), Color.new(250, 215, 90, 255), Color.new(255, 160, 60, 255), Color.new(255, 90, 90, 255), Color.new(120, 240, 255, 255)]
        ci = parts[4].to_i
        b.font.color = pal[ci] if ci >= 0 and ci < pal.size
        b.draw_text(210, y, 58, 18, parts[2].to_s, 2)
        b.font.color = Color.new(120, 240, 255, 255)
        b.draw_text(270, y, 56, 18, parts[5].to_s)
        b.font.color = pal[ci] if ci >= 0 and ci < pal.size
        b.draw_text(330, y, 66, 18, parts[3].to_s, 2)
      elsif tag == 'P'
        b.fill_rect(4, y + 8, 294, 1, Color.new(110, 130, 160, 255))
      elsif tag == 'E'
        b.font.color = Color.new(155, 155, 155, 255)
        b.draw_text(4, y, 18, 18, parts[1].to_s)
        b.font.color = Color.new(235, 235, 235, 255)
        b.draw_text(20, y, 78, 18, parts[2].to_s)
        b.font.color = Color.new(155, 155, 155, 255)
        b.draw_text(104, y, 18, 18, parts[3].to_s)
        b.font.color = Color.new(235, 235, 235, 255)
        b.draw_text(120, y, 78, 18, parts[4].to_s)
        b.font.color = Color.new(155, 155, 155, 255)
        b.draw_text(204, y, 18, 18, parts[5].to_s)
        b.font.color = Color.new(235, 235, 235, 255)
        b.draw_text(220, y, 78, 18, parts[6].to_s)
      elsif tag == 'R'
        xx = 8
        while xx < 392
          b.fill_rect(xx, y + 8, 4, 1, Color.new(90, 100, 120, 255))
          xx += 8
        end
      elsif tag == 'B'
        b.font.color = Color.new(120, 180, 255, 255)
        b.draw_text(4, y, 392, 18, parts[1].to_s)
      elsif tag == 'D'
        b.font.color = Color.new(150, 150, 150, 255)
        b.draw_text(4, y, 392, 18, parts[1].to_s)
      elsif tag == 'G'
        if parts[1].to_s == '1'
          b.font.color = Color.new(255, 180, 100, 255)
        else
          b.font.color = Color.new(150, 255, 200, 255)
        end
        _gcol = b.font.color
        _glab = parts[2].to_s
        _gtoks = _glab.split(' ').reject { |t| t == '' }
        _glines = []
        _gcur = ''
        _gtoks.each do |_gt|
          _gtry = _gcur == '' ? _gt : _gcur + '  ' + _gt
          if _gcur != '' && b.text_size(_gtry).width > 246
            _glines.push(_gcur)
            _gcur = _gt
          else
            _gcur = _gtry
          end
        end
        _glines.push(_gcur) unless _gcur == ''
        if _glines.size > 2
          _glines = _glines[0, 2]
          _glines[1] = _glines[1].to_s + '…'
        end
        b.draw_text(4, y, 246, 18, _glines[0].to_s)
        if _glines.size > 1
          b.draw_text(4, y + 18, 246, 18, _glines[1].to_s)
        end
        palG = [Color.new(120, 235, 140, 255), Color.new(235, 235, 255, 255), Color.new(250, 215, 90, 255), Color.new(255, 160, 60, 255), Color.new(255, 90, 90, 255), Color.new(120, 240, 255, 255)]
        cg = parts[5].to_i
        b.font.color = palG[cg] if cg >= 0 and cg < palG.size
        b.draw_text(254, y, 56, 18, parts[3].to_s, 2)
        b.font.color = Color.new(120, 240, 255, 255)
        b.draw_text(320, y, 56, 18, parts[4].to_s)
        if _glines.size > 1
          y += 18
        end
      elsif tag == 'S'
        b.font.color = Color.new(200, 160, 255, 255)
        b.draw_text(4, y, 392, 18, parts[1].to_s)
      elsif tag == 'A'
        txtA = parts[1].to_s
        if txtA.include?("无需调整")
          b.font.color = Color.new(120, 235, 140, 255)
        else
          b.font.color = Color.new(255, 180, 100, 255)
        end
        b.draw_text(4, y, 392, 18, txtA)
      else
        b.font.color = Color.new(235, 235, 235, 255)
        b.draw_text(4, y, 392, 18, line)
      end
      y += 19
    end
  end
  def self.dump_world
    begin
      sig = $game_map.map_id.to_s + '|' + $game_actors[1].equip_id.to_a.join(',') + '|' + $game_actors[1].str.to_s + '|' + $game_actors[1].dex.to_s + '|' + ($game_actors[1].hp / (($game_actors[1].maxhp / 500) > 5 ? ($game_actors[1].maxhp / 500) : 5)).to_s + '|K' + (($game_variables[183] || []).join(',')).to_s + '|A' + $game_variables[130].to_s + '|M' + (($game_variables[395].is_a?(Hash) && $game_variables[395][$game_map.map_id]) ? $game_variables[395][$game_map.map_id].size.to_s : '0') + '|S' + $game_variables[163].to_s + '|T' + $game_variables[292].to_s + '|U' + (($game_actors[1].states || []).join(',')) + '|B' + ($game_variables[232].is_a?(Array) ? $game_variables[232].map { |b| b[0].to_s + ':' + b[2].to_s }.join(',') : '0') + '|Q' + ($game_variables[192] || 0).to_s + '|V' + ($game_variables[193].is_a?(Array) ? $game_variables[193].map { |x| (x.is_a?(Array) ? x.join('-') : x.to_s) }.join(',') : '0') + '|W' + ($game_variables[226].is_a?(Array) ? $game_variables[226].inspect[0,199].to_s : $game_variables[226].to_s) + '|Y' + ($game_variables[181].is_a?(Array) ? $game_variables[181].inspect[0,199].to_s : '0') + '|Z' + (($supskill || []).inspect[0,120].to_s)
      return if @dump_sig == sig && (Time.now.to_i - (@dump_time || 0) < 15)
    @dump_time = Time.now.to_i
      @dump_sig = sig
      data = {}
      data[:actors] = $game_actors
      data[:party] = $game_party
      data[:vars] = $game_variables
  begin
    evh = {}
    $game_map.events.each do |eid2, ev2|
      hh = {}
      ev2.instance_variables.each do |iv|
        next if ['@event', '@map', '@move_route', '@pattern', '@direction',
                 '@tile_id', '@through', '@character_name', '@character_hue',
                 '@opacity', '@blend_type', '@animation_id', '@move_speed',
                 '@walk_anime', '@step_anime', '@direction_fix', '@priority_type'].include?(iv.to_s)
        v = ev2.instance_variable_get(iv)
        if v.is_a?(Numeric) || v.is_a?(String) || v == true || v == false
          hh[iv.to_s] = v
        end
      end
      evh[eid2] = hh
    end
    data[:events] = evh
  rescue
  end
  data[:v130] = $game_variables[130]
  begin
    # 支援技能（被动修正，不占回合）。实机由怪物技能预处理生成，
    # 计算副本自己不会算，所以随快照带过去。
    data[:supskill] = ($supskill || [])
  rescue
    data[:supskill] = []
  end
  begin
    data[:new_map] = $new_map
  rescue
    data[:new_map] = []
  end
      data[:switches] = $game_switches
      data[:self_switches] = $game_self_switches
      begin
        data[:mstates] = $game_actors[1].states
      rescue
        data[:mstates] = []
      end
      data[:map_id] = $game_map.map_id
      _blob = Marshal.dump(data)
      f = File.open('helper/io/dsh_world.bin', 'wb')
      f.write(_blob)
      f.close
      begin
        _h = 2166136261
        _blob.each_byte { |_b| _h = ((_h ^ _b) * 16777619) & 0xffffffff }
        File.open('helper/io/dsh_world.bin.crc', 'wb') { |g|
          g.write(_h.to_s + ':' + _blob.size.to_s)
        }
      rescue
      end
    rescue => e
      begin
        ef = File.open('helper/io/dsh_dump_err.txt', 'ab')
        ef.write(e.message.to_s + 10.chr)
        ef.close
      rescue
      end
    end
  end
  def self.ss_list
    out = []
    begin
      data = $game_self_switches.instance_variable_get('@data')
      if data.is_a?(Hash)
        data.each_key do |k|
          next unless data[k]
          if k.is_a?(Array)
            next if k.size < 3
            out.push(k[0].to_s + ',' + k[1].to_s + ',' + k[2].to_s)
          else
            out.push('0,0,' + k.to_s)
          end
        end
      end
    rescue
    end
    '"' + out.join(';') + '"'
  end
  def self.tick
    @dsh_frame = (@dsh_frame || 0) + 1
    begin
      DshState.opt_tick
    rescue
    end
    if (@dsh_frame % 60) == 0
      begin
        dump_world
      rescue
      end
    end
    if $game_player != nil
      posnow = [$game_player.x, $game_player.y]
      if @lastpos == posnow
        @idle = (@idle || 0) + 1
        if @idle > 120
          @idle = 0
          @force_refresh = true
        end
      else
        @lastpos = posnow
        @idle = 0
      end
    end
    if defined?(Kboard)
      @pend = true if Kboard.trigger?(0xC0)
      @pend = true if Kboard.trigger?(0x22)
      @force_refresh = true if Kboard.trigger?(0x55) or Kboard.trigger?(0x74) or Kboard.trigger?(0x75) or Kboard.trigger?(0x76)
    end
    @tick = (@tick || 0) + 1
    return if (@tick % 30) != 0
    return if $game_map.nil? or $game_player.nil?
    begin
      panel
    rescue => e
      begin
        f = File.open('dsh_panel_error.txt', 'wb')
        f.write(e.message.to_s)
        f.close
      rescue
      end
    end
    return if (@tick % 20) != 0
    a = $game_actors[1]
    _sig2 = $game_map.map_id.to_s + '|' + $game_player.x.to_s + '|' + $game_player.y.to_s + '|' + a.hp.to_s + '|' + a.sp.to_s + '|' + a.equip_id.join(',') + '|' + (($game_variables[183] || []).join(',')) + '|' + $game_party.gold.to_s
    if @state_sig2 == _sig2 && (Time.now.to_f - (@state_time || 0) < 2.0)
      return
    end
    @state_sig2 = _sig2
    @state_time = Time.now.to_f
    p = []
    p.push(kv('map', readf('map') { $game_map.map_id }))
    p.push(q + 'mapname' + q + ':' + q + readf('mapname') { $data_mapname[$game_map.map_id].name.gsub(34.chr, '').gsub(92.chr, '').gsub(10.chr, ' ') }.to_s + q)
    p.push(kv('x', readf('x') { $game_player.x }))
    p.push(kv('y', readf('y') { $game_player.y }))
    p.push(kv('hp', readf('hp') { a.hp }))
    p.push(kv('maxhp', readf('maxhp') { a.maxhp }))
    p.push(kv('sp', readf('sp') { a.sp }))
    p.push(kv('maxsp', readf('maxsp') { a.maxsp }))
    p.push(kv('atk', readf('atk') { a.str }))
    p.push(kv('defv', readf('def') { a.dex }))
    p.push(kv('atkspeed', readf('atkspeed') { a.atkspeed }))
    p.push(kv('hitrate', readf('hitrate') { a.hitrate }))
    p.push(kv('hprecover', readf('hprecover') { a.hprecover }))
    p.push(kv('sprecover', readf('sprecover') { a.sprecover }))
    p.push(kv('vampire', readf('vampire') { a.vampire }))
    p.push(kv('skilldam', readf('skilldam') { a.skilldam }))
    p.push(kv('armorbreak', readf('armorbreak') { a.armorbreak }))
    p.push(kv('prshield', readf('prshield') { a.prshield }))
    p.push(kv('rshield', readf('rshield') { a.rshield }))
    p.push(kv('armor', readf('armor') { a.shield }))
    p.push(kv('miss', readf('miss') { a.miss }))
    p.push(kv('level', readf('level') { a.level }))
    p.push(q + 'build' + q + ':' + q + BUILD + q)
    p.push(kv('gold', readf('gold') { $game_party.gold }))
    p.push(kv('slots', readf('slots') { $game_variables[159] }))
    p.push(q + 'switches' + q + ':' + q + readf('sw') { (1..2000).select { |i| $game_switches[i] }.join(',') }.to_s + q)
    begin
      _v181 = {}
      _h181 = $game_variables[181]
      if _h181.is_a?(Array)
        _h181.each_index do |_i181|
          _v181[_i181.to_s] = _h181[_i181] if _h181[_i181] != nil
        end
      elsif _h181.is_a?(Hash)
        _h181.each do |_k181, _v181v|
          _v181[_k181.to_s] = _v181v if _v181v != nil
        end
      end
      p.push('"states":[' + (($game_actors[1].states || []).join(',')) + ']')
      begin
        _bf = []
        if $game_variables[232].is_a?(Array)
          $game_variables[232].each do |_b|
            _bf.push([_b[0].to_i, _b[1].to_i, _b[2].to_i, _b[4] ? 1 : 0])
          end
        end
        p.push('"buffs":' + '[' + _bf.map { |x| '[' + x.join(',') + ']' }.join(',') + ']')
      rescue
        p.push('"buffs":[]')
      end
      p.push('"v181":{' + _v181.map { |_k181, _v181v| '"' + _k181.to_s + '":' + _v181v.to_s }.join(',') + '}')
    rescue
      p.push('"v181":{}')
    end
    begin
      _vsel = {}
      (1..420).each do |_vi|
        begin
          _vv = $game_variables[_vi]
        rescue
          _vv = nil
        end
        next if _vv == nil or _vv == 0 or _vv == false or _vv == ''
        if _vv.is_a?(Integer) or _vv == true or _vv == false
          _vsel[_vi.to_s] = _vv
        elsif _vv.is_a?(Array) and _vv.size <= 20 and _vv.all? { |x| x.is_a?(Integer) or x == nil }
          _vsel[_vi.to_s] = _vv
        end
      end
      p.push('"vsel":{' + _vsel.map { |_k, _v| '"' + _k + '":' + (_v.is_a?(Array) ? '[' + _v.map { |x| x.nil? ? 'null' : x.to_s }.join(',') + ']' : (_v == true ? 'true' : (_v == false ? 'false' : _v.to_s))) }.join(',') + '}')
    rescue
      p.push('"vsel":{}')
    end
    begin
      _cmd_path = File.join(File.dirname(PATH), 'helper', 'io', 'dsh_cmd.txt')
      _tok_path = File.join(File.dirname(PATH), 'helper', 'io', 'dsh_cmd_token.txt')
      if FileTest.exist?(_cmd_path)
        _cmd = File.open(_cmd_path, 'rb') { |f| f.read }
        _tok = ''
        begin
          if FileTest.exist?(_tok_path)
            _tok = File.open(_tok_path, 'rb') { |f| f.read }.strip
          end
        rescue
        end
        if _cmd != nil && _cmd.strip != ''
          _lines = _cmd.split("\n")
          _first = _lines.shift.to_s.strip
          _authorized = (_tok != '' && _first == 'TOKEN ' + _tok)
          _lines = [] if !_authorized
          _lines.each do |_ln|
            _ln = _ln.strip
            next if _ln == ''
            if _ln =~ /^var:(\d+)=(-?\d+)$/
              $game_variables[$1.to_i] = $2.to_i
            elsif _ln =~ /^gold:([+-]\d+)$/
              $game_party.gain_gold($1.to_i)
            elsif _ln =~ /^hp:(-?\d+)$/
              $game_actors[1].hp = [[$1.to_i, 1].max, $game_actors[1].maxhp].min
            end
          end
          File.delete(_cmd_path) rescue nil
        end
      end
    rescue
    end
    body = '{' + p.join(',')
    body += ',"items":{' + items + '}'
    body += ',"allmobs":' + mobs_all
    begin
      body += ',"ss":' + ss_list
    rescue
      body += ',"ss":""'
    end
    begin
      item_stats
    rescue
    end
    body += ',"mobsteps":[]'
    od = []
    begin
      for ev in $game_map.events.values
        next if ev.nil?
        nm = ev.name.to_s
        next unless nm.index('门') != nil
        on = false
        begin
          on = $game_self_switches[[$game_map.map_id, ev.id, 'A']] == true
        rescue
        end
        od.push([ev.x, ev.y]) if on
      end
    rescue
    end
    body += ',"opendoors":[' + od.map { |p| '[' + p[0].to_s + ',' + p[1].to_s + ']' }.join(',') + ']'
    ss = []
    begin
      for ev in $game_map.events.values
        next if ev.nil?
        on = false
        ['A', 'B', 'C', 'D'].each do |ch|
          begin
            on = true if $game_self_switches[[$game_map.map_id, ev.id, ch]] == true
          rescue
          end
        end
        ss.push(ev.name.to_s + '@' + ev.x.to_s + ',' + ev.y.to_s) if on
      end
    rescue
    end
    blk = []
    begin
      for ev in $game_map.events.values
        next if ev.nil?
        pr = 0
        begin
          ok2 = false
          [2, 4, 6, 8].each do |dd|
            begin
              ok2 = true if $game_map.passable?(ev.x, ev.y, dd)
            rescue
            end
          end
          pr = ok2 ? 0 : 1
        rescue
          pr = 0
        end
        th = false
        begin
          th = ev.through
        rescue
          th = false
        end
        blk.push([ev.x, ev.y]) if pr != 0 && !th
        nm2 = ev.name.to_s
        if nm2.index('机关门') != nil
          opened = false
          begin
            opened = $game_self_switches[[$game_map.map_id, ev.id, 'B']] == true
          rescue
            opened = false
          end
          blk.push([ev.x, ev.y]) if !opened
        end
      end
    rescue
    end
    dp = []
    [[0, -1, 8], [0, 1, 2], [-1, 0, 4], [1, 0, 6]].each do |d|
      nx = $game_player.x + d[0]
      ny = $game_player.y + d[1]
      v = false
      begin
        v = $game_map.passable?(nx, ny, d[2])
      rescue
        v = false
      end
      dp.push([nx, ny, v ? 1 : 0])
    end
    body += ',"selfsw":[' + ss.map { |x| '"' + x + '"' }.join(',') + ']'
    body += ',"mobdmg":' + mob_dmg

    begin
      body += ',"bestgear":[]'
    rescue => e
      begin
        f = File.open('dsh_bg_err.txt', 'wb')
        f.write(e.message.to_s + ' @ ' + e.backtrace.to_s)
        f.close
      rescue
      end
      body += ',"bestgear":[]'
    end
    body += ',"equips":[' + equips + ']'
    body += ',"weapons":' + weapons
    body += ',"armors":' + armors
    begin
      body += ',"wcount":"' + wcount + '"'
    begin
      _sp = []
      ($supskill || []).each do |_it|
        next if _it == nil
        _sp.push('[' + _it[0].to_i.to_s + ',"' + _it[1].to_s.gsub(34.chr, '') + '"]')
      end
      body += ',"supskill":[' + _sp.join(',') + ']'
    rescue
      body += ',"supskill":[]'
    end
    rescue
      body += ',"wcount":""'
    end
    body += ',"skills":' + skillids
    body += ',"combo":[' + (($game_variables[183] || []).join(',')) + ']'
    body += '}'
    begin
      if @last_body != body
        @last_body = body
        f = File.open(PATH, 'wb')
        f.write(body)
        f.close
      else
        begin
          File.utime(Time.now, Time.now, PATH)
        rescue
        end
      end
    rescue
    end
  end
end
class Scene_Map
  alias dsh_state_update update
  def update
    dsh_state_update
    DshState.tick
  end
end

# ---- 击杀记录 ----
# 怪物死亡会走 Game_Event#delete（定义在「怪物受伤处理」里），进去时
# $game_variables[395][地图][事件] 还留着这只怪累计吃到的伤害，正好作为「实际打掉多少」。
module DshKill
  def self.record(ev)
    # 探针：先记一行「钩子被调用」，再判断能不能记录。
    # 这样能区分「delete 没被调用」和「调用了但被某个判断挡下」。
    _why = ''
    begin
      if ev == nil
        _why = 'nil'
      else
        _hp = nil
        begin
          _hp = ev.enemy_hp
        rescue
          _why = 'hp_err'
        end
        if _why == ''
          if _hp.to_i > 0
            _why = 'alive=' + _hp.to_s
          else
            _eid2 = 0
            begin
              _eid2 = ev.enemy_id.to_i
            rescue
              _why = 'eid_err'
            end
            _why = 'eid0' if _why == '' && _eid2 <= 0
          end
        end
      end
    rescue
      _why = 'outer'
    end
    begin
      _f = File.open('helper/io/dsh_kill_probe.txt', 'ab')
      _f.write(Time.now.strftime('%m-%d %H:%M:%S') + '|ev=' +
               (ev == nil ? 'nil' : ev.id.to_s) + '|' + _why + 10.chr)
      _f.close
    rescue
    end
    return if _why != ''
    begin
      return if ev.enemy_hp > 0
    rescue
      return
    end
    eid = 0
    begin
      eid = ev.enemy_id.to_i
    rescue
      eid = 0
    end
    return if eid <= 0
    begin
      a = $game_actors[1]
      nm = ''
      begin
        nm = (ev.event != nil ? ev.event.name : ev.name).to_s
      rescue
        nm = ''
      end
      e = nil
      begin
        e = $data_enemies[eid]
      rescue
      end
      maxhp = (e != nil ? e.maxhp.to_i : 0)
      dealt = 0
      begin
        dealt = $game_variables[395][$game_map.map_id][ev.id].to_i
      rescue
      end
      atk = ''
      pdef = ''
      begin
        atk = a.atk.to_s
      rescue
        begin
          atk = a.str.to_s
        rescue
          atk = 'ERR'
        end
      end
      begin
        pdef = a.pdef.to_s
      rescue
        begin
          pdef = a.dex.to_s
        rescue
          pdef = 'ERR'
        end
      end
      pw = ''
      begin
        pw = [a.power1, a.power2, a.power3].join('/')
      rescue
        pw = ''
      end
      eq = ''
      begin
        eq = a.equip_id.to_a.join(',')
      rescue
        eq = ''
      end
      line = [Time.now.strftime('%m-%d %H:%M:%S'), $game_map.map_id.to_s,
              ev.id.to_s, eid.to_s, nm, maxhp.to_s, dealt.to_s,
              a.level.to_s, eq, atk, pdef, pw].join("\t")
      f = File.open('helper/io/dsh_kills.jsonl', 'ab')
      f.write(line + 10.chr)
      f.close
    rescue
    end
  end
end
begin
  class Game_Event
    if method_defined?(:delete) && !method_defined?(:dsh_orig_delete)
      alias dsh_orig_delete delete
      def delete
        begin
          DshKill.record(self)
        rescue
        end
        dsh_orig_delete
      end
    end
  end
rescue
end

# ---- 猎手/光环参数快照 ----
# EnemyReady.hunter_damage 的返回值依赖 $game_variables[190]/[375]，
# 显伤刷新时拿得到、我们求值时可能已经变了。这里把每次返回值记下来，
# 求值优先用这份记录，和显伤保持同源。
$dsh_hunt_rec = {}
begin
  class << EnemyReady
    if method_defined?(:hunter_damage) && !method_defined?(:dsh_orig_hunter_damage)
      alias dsh_orig_hunter_damage hunter_damage
      def hunter_damage
        _r = dsh_orig_hunter_damage
        begin
          if _r.is_a?(Array) && _r[0] != nil
            _res = _r[0]
            _m = {}
            if _res.is_a?(Array)
              _res.each_with_index { |_v, _i| _m[_i] = _v if _v != nil }
            elsif _res.is_a?(Hash)
              _res.each { |_k, _v| _m[_k] = _v if _v != nil }
            end
            $dsh_hunt_rec = _m
          end
        rescue
        end
        _r
      end
    end
  end
rescue
end

# ---- 支援技能导出 ----
# $supskill 由「怪物技能预处理」在 EnemyReady.refresh 里重建，
# 早一步/晚一步读都可能读到空表。这里挂在 refresh 之后立刻落盘，
# 让 core 侧能拿真实快照对拍（含 35 退化 / 67 绝望 等支援技能及其参数）。
begin
  class << EnemyReady
    if method_defined?(:refresh) && !method_defined?(:dsh_orig_refresh)
      alias dsh_orig_refresh refresh
      def refresh
        _r = dsh_orig_refresh
        begin
          DshState.write_supskill
        rescue
        end
        _r
      end
    end
  end
rescue
end
'''


def load_raw(path):
    raw = open(path, "rb").read()
    return raw, Reader(io.BytesIO(raw[2:])).read()


def dump(obj):
    out = io.BytesIO()
    out.write(b"\x04\x08")
    Writer(out).write(obj)
    return out.getvalue()


def game_running():
    import subprocess
    try:
        out = subprocess.check_output(['tasklist', '/FI', 'IMAGENAME eq Game.exe'], stderr=subprocess.DEVNULL)
        return b'Game.exe' in out
    except Exception:
        return False


def main():
    import time
    if not HAVE_MARSHAL:
        print('ERROR: 缺少 rubymarshal，无法读写 .rxdata。')
        print('  方案 a) pip install rubymarshal')
        print('  方案 b) 用 mota/_backup/dsh_build.rb（Ruby 原生 Marshal，需要本机 ruby）')
        raise SystemExit(1)
    if game_running() and os.environ.get('DSH_FORCE_INJECT') != '1':
        print('ERROR: Game.exe is running, close it first')
        raise SystemExit(1)
    build = time.strftime('%m%d%H%M')
    body = CODE.replace('BUILD_TAG', build)
    if not os.path.exists(BACKUP):
        open(BACKUP, "wb").write(open(SCRIPTS, "rb").read())
    # 以当前脚本为底：.bak 是最初的一次性原件，从它重建会把之后的改动全部盖掉
    # （本机 .bak 还是 2026-07-12 的原版），只有当前文件缺失时才退回 .bak
    base = SCRIPTS if os.path.exists(SCRIPTS) else BACKUP
    _, obj = load_raw(base)
    conflict = [e for e in obj if e[0] == NEW_ID and e[1] != b"DSH State Export"]
    if conflict:
        names = []
        for e in conflict:
            nm = e[1].decode('utf-8', 'replace') if isinstance(e[1], bytes) else str(e[1])
            names.append(nm)
        print('ERROR: 脚本 id %d 已被占用：%s' % (NEW_ID, names))
        print('请改用其它 id（修改 inject_state5.py 的 NEW_ID）后再试')
        raise SystemExit(2)
    obj = [e for e in obj if e[0] != NEW_ID]
    obj.insert(len(obj) - 1, [NEW_ID, b"DSH State Export", zlib.compress(body.encode("utf-8"))])
    data = dump(obj)
    tmp = SCRIPTS + ".new"
    open(tmp, "wb").write(data)
    _, check = load_raw(tmp)
    assert len(check) == len(obj) and check[-2][0] == NEW_ID
    os.replace(tmp, SCRIPTS)
    print("injected", len(obj), "scripts")


if __name__ == "__main__":
    main()