import os

A = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'
P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'

# CALC：结果行附加 sp
p = os.path.join(A, 'calc_server2.rb.txt')
s = open(p, encoding='utf-8').read()

old = """          d = Enemy_property.new(eid, evid).got_damage
        rescue => e
          calc_log('ERR ' + e.message.to_s)
        end"""
new = """          prx = Enemy_property.new(eid, evid)
          d = prx.got_damage
          sp2 = prx.got_spcost
        rescue => e
          calc_log('ERR ' + e.message.to_s)
        end"""
assert old in s, 'eval branch missing'
s = s.replace(old, new, 1)

old2 = """      out.push(eid.to_s + '|' + evid.to_s + '|' + arr.join(',') + '|' + d.to_s + (tag == '' ? '' : '|' + tag))"""
new2 = """      out.push(eid.to_s + '|' + evid.to_s + '|' + arr.join(',') + '|' + d.to_s + '|' + (defined?(sp2) && sp2 != nil ? sp2.to_s : '') + '|' + tag)"""
assert old2 in s, 'result push missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('calc response includes sp')

# gear_calc：从响应读取 sp
p2 = os.path.join(P, 'gear_calc.py')
t = open(p2, encoding='utf-8').read()

old3 = """                    want = line
                    if want in text or not tag:
                        return _read_exact_sp()
                    break"""
new3 = """                    for row in text.splitlines():
                        cols = row.rsplit('|', 2)
                        if len(cols) >= 3:
                            body, spv, tg = cols[0], cols[1], cols[2]
                            if tg == (tag or ''):
                                try:
                                    return int(float(spv)) if spv else 0
                                except ValueError:
                                    return 0
                    break"""
assert old3 in t, 'probe verify block missing'
t = t.replace(old3, new3, 1)
open(p2, 'w', encoding='utf-8').write(t)
print('probe reads sp from response')
