p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

# 1) 世界快照写出后追加 CRC/大小
old = """      f = File.open('C:/Users/wsc/Desktop/MagicTower/helper/io/dsh_world.bin', 'wb')
      f.write(Marshal.dump(data))
      f.close"""
assert old in s, 'world write anchor'
new = """      _blob = Marshal.dump(data)
      f = File.open('C:/Users/wsc/Desktop/MagicTower/helper/io/dsh_world.bin', 'wb')
      f.write(_blob)
      f.close
      begin
        File.open('C:/Users/wsc/Desktop/MagicTower/helper/io/dsh_world.bin.crc', 'wb') { |g|
          g.write(Zlib.crc32(_blob).to_s + ':' + _blob.size.to_s)
        }
      rescue
      end"""
s = s.replace(old, new, 1)

# 2) 指令通道加令牌校验
old2 = """    begin
      _cmd_path = File.join(File.dirname(PATH), 'helper', 'io', 'dsh_cmd.txt')
      if FileTest.exist?(_cmd_path)
        _cmd = File.open(_cmd_path, 'rb') { |f| f.read }
        if _cmd != nil && _cmd.strip != ''
          _cmd.split("\\n").each do |_ln|"""
assert old2 in s, 'cmd anchor'
new2 = """    begin
      _cmd_path = File.join(File.dirname(PATH), 'helper', 'io', 'dsh_cmd.txt')
      _tok_path = File.join(File.dirname(PATH), 'helper', 'io', 'dsh_cmd_token.txt')
      if FileTest.exist?(_cmd_path)
        _cmd = File.open(_cmd_path, 'rb') { |f| f.read }
        _tok = ''
        begin
          if FileTest.exist?(_tok_path)
            _tok = File.open(_tok_path, 'rb') { |f| f.read }.strip
          end
        rescue
        end
        if _cmd != nil && _cmd.strip != ''
          _lines = _cmd.split("\\n")
          _first = _lines.shift.to_s.strip
          _authorized = (_tok != '' && _first == 'TOKEN ' + _tok)
          _lines.each do |_ln|"""
s = s.replace(old2, new2, 1)

# 2b) 结束处：未授权也删除文件，避免反复读取
old3 = """          File.delete(_cmd_path) rescue nil
        end
      end
    rescue
    end"""
assert old3 in s, 'cmd tail anchor'
new3 = """          File.delete(_cmd_path) rescue nil
        end
      end
    rescue
    end"""
s = s.replace(old3, new3, 1)

open(p, 'w', encoding='utf-8').write(s)
print('injector hardening patched')
