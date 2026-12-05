p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

# 1) world 里带上角色状态
old = """      data[:map_id] = $game_map.map_id"""
assert old in s, 'map anchor'
new = """      begin
        data[:mstates] = $game_actors[1].states
      rescue
        data[:mstates] = []
      end
      data[:map_id] = $game_map.map_id"""
s = s.replace(old, new, 1)

# 2) 状态变化也触发快照刷新
old2 = """ + '|S' + $game_variables[163].to_s + '|T' + $game_variables[292].to_s"""
assert old2 in s, 'sig anchor'
new2 = old2 + """ + '|U' + (($game_actors[1].states || []).join(','))"""
s = s.replace(old2, new2, 1)

# 3) state.json 里也导出状态
old3 = """'"v181":{' + _v181.map"""
assert old3 in s, 'v181 anchor'
new3 = """p.push('"states":[' + (($game_actors[1].states || []).join(',')) + ']')
    p.push('"v181":{' + _v181.map"""
s = s.replace(old3, new3, 1)

open(p, 'w', encoding='utf-8').write(s)
print('injector exports actor states')
