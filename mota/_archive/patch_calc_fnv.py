p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

# 1) 用纯 Ruby FNV-1a 替代 Zlib.crc32
old = """      _want = _spec.split(':')
      _ok = (_want.size == 2 &&
             _want[0].to_i == Zlib.crc32(raw) &&
             _want[1].to_i == raw.size)"""
assert old in s, 'crc block'
new = """      _want = _spec.split(':')
      _ok = (_want.size == 2 &&
             _want[0].to_i == dsh_fnv(raw) &&
             _want[1].to_i == raw.size)"""
s = s.replace(old, new, 1)

# 2) 定义 dsh_fnv（放在 load_world 之前）
old2 = "def load_world"
helper = """def dsh_fnv(str)
  h = 2166136261
  str.each_byte do |b|
    h = ((h ^ b) * 16777619) & 0xffffffff
  end
  h
end

def load_world"""
assert old2 in s
s = s.replace(old2, helper, 1)

# 3) Ruby 1.8 无 bytesize
s = s.replace("req.bytesize > 4000000", "req.size > 4000000")
s = s.replace("calc_log('REQ too large: ' + req.bytesize.to_s)", "calc_log('REQ too large: ' + req.size.to_s)")

open(p, 'w', encoding='utf-8').write(s)
print('calc: fnv + size fixed')
