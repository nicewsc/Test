p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = "  $new_map = [] if $new_map.nil?"
assert old in s, 'new_map anchor'
new = """  begin
    $new_map = data[:new_map] if data[:new_map] != nil
  rescue
  end
  $new_map = [] if $new_map.nil?"""

if 'data[:new_map]' not in s:
    s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('calc uses new_map snapshot')
else:
    print('already')
