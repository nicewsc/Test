p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()
old = "File.open(RESP, 'wb') { |f| f.write(out.join(10.chr)) }"
new = "File.open(RESP, 'wb') { |f| f.write(out.join(10.chr) + 10.chr + 'DONE|' + out.size.to_s) }"
if 'DONE|' not in s:
    assert old in s
    s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('DONE marker added')
else:
    print('already')
