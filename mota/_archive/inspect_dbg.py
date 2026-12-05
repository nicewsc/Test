p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()
i = s.find("tag == 'd'")
print(s[i:i + 800] if i >= 0 else 'no debug branch')
