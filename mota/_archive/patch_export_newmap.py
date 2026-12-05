p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = "  data[:v130] = $game_variables[130]"
assert old in s, 'v130 anchor'

new = """  data[:v130] = $game_variables[130]
  begin
    data[:new_map] = $new_map
  rescue
    data[:new_map] = []
  end"""

if 'data[:new_map]' not in s:
    s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('new_map export added')
else:
    print('already')
