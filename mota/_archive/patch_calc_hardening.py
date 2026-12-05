p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

# 1) 世界快照校验（CRC + 大小）
old = """def load_world
  raw = File.open(WORLD, 'rb') { |f| f.read }
  data = Marshal.load(raw)"""
new = """def load_world
  raw = File.open(WORLD, 'rb') { |f| f.read }
  begin
    _crc_path = WORLD + '.crc'
    if FileTest.exist?(_crc_path)
      _spec = File.open(_crc_path, 'rb') { |f| f.read }.strip
      _want = _spec.split(':')
      _ok = (_want.size == 2 &&
             _want[0].to_i == Zlib.crc32(raw) &&
             _want[1].to_i == raw.size)
      if !_ok
        calc_log('WORLD CRC MISMATCH (rejected)')
        File.rename(WORLD, WORLD + '.bad') rescue nil
        return false
      end
    else
      calc_log('WORLD CRC missing (unverified)')
    end
  rescue
  end
  data = Marshal.load(raw)"""
assert old in s, 'world anchor'
s = s.replace(old, new, 1)

# 2) 请求大小上限
old2 = """  req = File.read(REQ).strip"""
new2 = """  req = File.read(REQ).strip
  if req.bytesize > 4000000
    calc_log('REQ too large: ' + req.bytesize.to_s)
    req = ''
  end"""
assert old2 in s, 'req anchor'
s = s.replace(old2, new2, 1)

# 3) eid / slots 上限
old3 = """    eid = parts[0].to_i
    slots = parts[2].to_i
    slots = 6 if slots <= 0"""
new3 = """    eid = parts[0].to_i
    slots = parts[2].to_i
    slots = 6 if slots <= 0
    if eid <= 0 || eid > 5000 || slots > 12
      next
    end"""
assert old3 in s, 'eid anchor'
s = s.replace(old3, new3, 1)

# 4) 组合数与 id 范围限制
old4 = """    parts[1].split(';').each do |one|
      next if one.strip == ''
      arr = one.split(',').map { |x| x.to_i }"""
new4 = """    parts[1].split(';').first(200).each do |one|
      next if one.strip == ''
      next if one.size > 200
      arr = one.split(',').map { |x| x.to_i }
      arr = arr.map { |v| (v < 0 || v > 3000) ? 0 : v }"""
assert old4 in s, 'arr anchor'
s = s.replace(old4, new4, 1)

open(p, 'w', encoding='utf-8').write(s)
print('calc hardening applied')
