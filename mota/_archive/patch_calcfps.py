p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """  beat('server')
  calc_log('SERVER start')
  loop do"""
new = """  begin
    Graphics.frame_rate = 5
  rescue
  end
  beat('server')
  calc_log('SERVER start')
  loop do"""
assert old in s, 'main loop header missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('calc frame_rate = 5')
