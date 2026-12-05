p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

# 1) 快照签名加入 buff 列表
old = """ + '|U' + (($game_actors[1].states || []).join(','))"""
assert old in s, 'sig anchor'
new = old + """ + '|B' + ($game_variables[232].is_a?(Array) ? $game_variables[232].map { |b| b[0].to_s + ':' + b[2].to_s }.join(',') : '0')"""
s = s.replace(old, new, 1)

# 2) state.json 导出 buff 列表
old2 = """      p.push('"states":[' + (($game_actors[1].states || []).join(',')) + ']')"""
assert old2 in s, 'states push anchor'
new2 = old2 + """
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
      end"""
s = s.replace(old2, new2, 1)
open(p, 'w', encoding='utf-8').write(s)
print('buff list exported and in snapshot signature')
