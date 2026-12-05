p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

anchor = """  def self.mob_dmg"""
assert anchor in s
add = """  def self.write_hunt
    # 导出每只怪的光环/猎手参数，供外部计算器使用
    begin
      _res, _ere = EnemyReady.hunter_damage
      out = []
      $game_map.events.each_value do |ev|
        next if ev == nil
        nm = ev.name.to_s
        next unless nm[0, 6] == '怪物'
        eid = nm[6, 3].to_i
        h = _res[ev.id]
        next if h == nil
        out.push(eid.to_s + '\\t' + h.to_s)
      end
      File.open('helper/io/dsh_hunt.txt', 'wb') { |f| f.write(out.join(10.chr)) }
    rescue
    end
  end
  def self.mob_dmg"""
s = s.replace(anchor, add, 1)

# 在 mob_dmg 里顺带写
old = """  def self.mob_dmg
    # 直接复用地图红字的数据"""
assert old in s
new = """  def self.mob_dmg
    begin
      write_hunt
    rescue
    end
    # 直接复用地图红字的数据"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('hunt export added')
