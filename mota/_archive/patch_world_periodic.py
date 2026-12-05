p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = """    return if @dump_sig == sig"""
new = """    return if @dump_sig == sig && (Time.now.to_i - (@dump_time || 0) < 5)
    @dump_time = Time.now.to_i"""
assert old in s, 'dump_world sig guard missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('world dump forced every 5s')
