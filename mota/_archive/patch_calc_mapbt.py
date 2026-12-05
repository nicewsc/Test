p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()
old = "    calc_log('MAP ' + e.message.to_s)"
assert old in s, 'map err anchor'
new = """    calc_log('MAP ' + e.message.to_s)
    begin
      calc_log('MAPBT ' + (e.backtrace || []).first(4).join(' | '))
    rescue
    end"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('map backtrace logging added')
