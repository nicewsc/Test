p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """    if FileTest.exist?(_crc_path)
      _spec = File.open(_crc_path, 'rb') { |f| f.read }.strip
      _want = _spec.split(':')
      _ok = (_want.size == 2 &&
             _want[0].to_i == dsh_fnv(raw) &&
             _want[1].to_i == raw.size)
      if !_ok
        calc_log('WORLD CRC MISMATCH (rejected)')
        File.rename(WORLD, WORLD + '.bad') rescue nil
        return false
      end
    else"""
assert old in s, 'verify anchor'
new = """    if FileTest.exist?(_crc_path)
      _ok = false
      2.times do |_try|
        _spec = File.open(_crc_path, 'rb') { |f| f.read }.strip
        _want = _spec.split(':')
        if _want.size == 2 && _want[0].to_i == dsh_fnv(raw) && _want[1].to_i == raw.size
          _ok = true
          break
        end
        sleep(0.15) if _try == 0
        begin
          raw = File.open(WORLD, 'rb') { |f| f.read }
        rescue
        end
      end
      if !_ok
        calc_log('WORLD CRC MISMATCH (skip this reload)')
        return false
      end
    else"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('world verify now retries without deleting file')
