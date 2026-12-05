p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = """      begin
        File.open('C:/Users/wsc/Desktop/MagicTower/helper/io/dsh_world.bin.crc', 'wb') { |g|
          g.write(Zlib.crc32(_blob).to_s + ':' + _blob.size.to_s)
        }
      rescue
      end"""
assert old in s, 'crc write block'
new = """      begin
        _h = 2166136261
        _blob.each_byte { |_b| _h = ((_h ^ _b) * 16777619) & 0xffffffff }
        File.open('C:/Users/wsc/Desktop/MagicTower/helper/io/dsh_world.bin.crc', 'wb') { |g|
          g.write(_h.to_s + ':' + _blob.size.to_s)
        }
      rescue
      end"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('injector: fnv write')
