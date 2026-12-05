p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = """    begin
      if @last_body != body
        @last_body = body
        f = File.open(PATH, 'wb')
        f.write(body)
        f.close
      end
    rescue
    end"""
new = """    begin
      if @last_body != body
        @last_body = body
        f = File.open(PATH, 'wb')
        f.write(body)
        f.close
      else
        begin
          File.utime(Time.now, Time.now, PATH)
        rescue
        end
      end
    rescue
    end"""
assert old in s, 'write block missing'
if 'File.utime' not in s:
    s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('mtime touch added')
else:
    print('already')
