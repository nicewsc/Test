p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

# 移除 frame_rate 改动
old = """  begin
    Graphics.frame_rate = 5
  rescue
  end
"""
assert old in s
s = s.replace(old, '', 1)

# 主循环不再渲染
old2 = """    begin
      Graphics.update
    rescue
    end"""
new2 = """    begin
      sleep(0.02)
    rescue
    end"""
assert old2 in s, 'graphics update line missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('no rendering in calc loop')
