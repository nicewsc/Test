p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = """        nm = ev.name.to_s
        next unless nm[0, 6] == '怪物'"""
assert old in s, 'name anchor'
new = """        nm = ''
        begin
          nm = (ev.event != nil ? ev.event.name : ev.name).to_s
        rescue
          nm = ''
        end
        next unless nm[0, 6] == '怪物'"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('hunt writer uses event definition name')
