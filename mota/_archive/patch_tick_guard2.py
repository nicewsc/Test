p = r'C:\Users\wsc\Documents\deepseek-harness\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = """  def self.tick
    begin
      dump_world
    rescue
    end"""
new = """  def self.tick
    @dsh_frame = (@dsh_frame || 0) + 1
    if (@dsh_frame % 30) == 0
      begin
        dump_world
      rescue
      end
    end"""
if old in s:
    s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('tick dump_world frame-guarded')
else:
    print('pattern not found')
