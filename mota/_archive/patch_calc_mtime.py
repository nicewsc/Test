p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """  load_world
  cache = load_cache
  last_world = File.mtime(WORLD).to_f"""
assert old in s, 'startup anchor'
new = """  load_world
  cache = load_cache
  last_world = (File.exist?(WORLD) ? File.mtime(WORLD).to_f : 0)"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('startup mtime guarded')
