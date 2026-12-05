p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """def load_world
  raw = File.open(WORLD, 'rb') { |f| f.read }"""
assert old in s, 'world read anchor'
new = """def load_world
  if !FileTest.exist?(WORLD)
    calc_log('WORLD missing (skip)')
    return false
  end
  begin
    raw = File.open(WORLD, 'rb') { |f| f.read }
  rescue => e
    calc_log('WORLD read error: ' + e.message.to_s)
    return false
  end"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('calc: missing world handled')
