import os

A = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'
p = os.path.join(A, 'calc_server2.rb.txt')
s = open(p, encoding='utf-8').read()

old = """      elsif cache.key?(key)
        d = cache[key]
        hit += 1"""
new = """      elsif cache.key?(key)
        v = cache[key]
        if v.is_a?(Array)
          d = v[0]
          sp2 = v[1]
        else
          d = v
        end
        hit += 1"""
assert old in s, 'cache hit branch missing'
s = s.replace(old, new, 1)

old2 = """        cache[key] = d
      end"""
new2 = """        cache[key] = [d, (defined?(sp2) ? sp2 : nil)]
      end"""
assert old2 in s, 'cache store missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('cache stores sp too')
