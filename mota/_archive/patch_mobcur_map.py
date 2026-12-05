p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

anchor = """  def self.mob_dmg
    # 游戏内不再做战斗模拟（交给外部计算器，避免卡帧）
    '[]'
  end"""
assert anchor in s, 'mob_dmg anchor'
new = """  def self.mob_dmg
    # 直接复用地图红字的数据（$event_enemy），与显示完全同源
    begin
      out = []
      $event_enemy.each_key do |_id|
        _e = $event_enemy[_id]
        next if _e == nil
        _ev = $game_map.events[_id]
        next if _ev == nil
        _nm = _ev.name.to_s
        next unless _nm[0, 6] == '怪物'
        _eid = _nm[6, 3].to_i
        out.push(_eid.to_s + '|' + (_e.got_nowin.to_i).to_s + '|' + (_e.got_spcost.to_i).to_s + '|' + (_e.got_damage.to_i).to_s)
      end
      if out.size > 0
        begin
          File.open('helper/io/dsh_mobcur.txt', 'wb') { |f| f.write(out.join(10.chr)) }
        rescue
        end
      end
    rescue
    end
    '[]'
  end"""
s = s.replace(anchor, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('mobcur now mirrors map damage numbers')
