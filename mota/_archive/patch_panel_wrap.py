p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = """        begin
          _gsz = 13
          while _gsz > 9 && b.text_size(parts[2].to_s).width > 246
            _gsz -= 1
            b.font.size = _gsz
          end
        rescue
        end
        b.draw_text(4, y, 250, 18, parts[2].to_s)
        b.font.size = 13"""
assert old in s, 'shrink block missing'

new = """        _glab = parts[2].to_s
        _glines = []
        _gcur = ''
        _glab.each_char do |_gch|
          if _gcur != '' && b.text_size(_gcur + _gch).width > 246
            _glines.push(_gcur)
            _gcur = _gch
          else
            _gcur += _gch
          end
        end
        _glines.push(_gcur) unless _gcur == ''
        if _glines.size > 2
          _glines = _glines[0, 2]
          _glines[1] = _glines[1].to_s + '…'
        end
        b.draw_text(4, y, 246, 18, _glines[0].to_s)"""
s = s.replace(old, new, 1)

old2 = """        b.font.color = Color.new(120, 240, 255, 255)
        b.draw_text(320, y, 56, 18, parts[4].to_s)
      elsif tag == 'S'"""
assert old2 in s, 'spark anchor missing'
new2 = """        b.font.color = Color.new(120, 240, 255, 255)
        b.draw_text(320, y, 56, 18, parts[4].to_s)
        if _glines.size > 1
          b.draw_text(4, y + 18, 246, 18, _glines[1].to_s)
          y += 18
        end
      elsif tag == 'S'"""
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('G label wraps to a second line at font 13')
