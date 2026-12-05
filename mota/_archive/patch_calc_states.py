p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """  $game_actors = data[:actors]"""
assert old in s, 'actors anchor'
new = """  $game_actors = data[:actors]
  begin
    if data[:mstates].is_a?(Array)
      $game_actors[1].instance_variable_set('@states', data[:mstates])
    end
  rescue
  end"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('calc applies snapshot states to actor')
