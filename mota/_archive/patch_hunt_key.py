p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """    key = sig + '|' + eid.to_s + '|' + evid.to_s + '|' + arr.join(',') + '|' + tag + '|P' + (pas == nil ? '-' : pas.to_s) + '|G' + (chrgs == nil ? '-' : chrgs.flatten.join('-'))"""
assert old in s, 'key anchor'
new = old + """ + '|H' + (($dsh_hunt[eid] || '').to_s[0, 60])"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('hunt added to cache key')
