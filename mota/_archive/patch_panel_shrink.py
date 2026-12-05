p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = """        b.draw_text(4, y, 250, 18, parts[2].to_s)
        palG = [Color.new(120, 235, 140, 255), Color.new(235, 235, 255, 255), Color.new(250, 215, 90, 255), Color.new(25"""
assert old in s, 'G label anchor missing'

new = """        begin
          _gsz = 13
          while _gsz > 9 && b.text_size(parts[2].to_s).width > 246
            _gsz -= 1
            b.font.size = _gsz
          end
        rescue
        end
        b.draw_text(4, y, 250, 18, parts[2].to_s)
        b.font.size = 13
        palG = [Color.new(120, 235, 140, 255), Color.new(235, 235, 255, 255), Color.new(250, 215, 90, 255), Color.new(25"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('G label auto-shrink added to injector source')
