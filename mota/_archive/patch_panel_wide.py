p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

reps = [
    ("@sp.bitmap = Bitmap.new(302, 462)", "@sp.bitmap = Bitmap.new(400, 462)"),
    ("@sp.x = w - 306", "@sp.x = w - 404"),
    ("b.fill_rect(0, 0, 302, 462, Color.new(0, 0, 0, 165))",
     "b.fill_rect(0, 0, 400, 462, Color.new(0, 0, 0, 165))"),
    # M 行布局：名字更宽、右侧三列右移
    ("b.draw_text(4, y, 120, 18, parts[1].to_s)",
     "b.draw_text(4, y, 200, 18, parts[1].to_s)"),
    ("b.draw_text(112, y, 58, 18, parts[2].to_s, 2)",
     "b.draw_text(210, y, 58, 18, parts[2].to_s, 2)"),
    ("b.draw_text(172, y, 56, 18, parts[5].to_s)",
     "b.draw_text(270, y, 56, 18, parts[5].to_s)"),
    ("b.draw_text(230, y, 66, 18, parts[3].to_s, 2)",
     "b.draw_text(330, y, 66, 18, parts[3].to_s, 2)"),
]

count = 0
for old, new in reps:
    if old in s:
        s = s.replace(old, new, 1)
        count += 1
    else:
        print('miss:', old[:60])

# 所有整行文本宽度 294 -> 392
s = s.replace("b.draw_text(4, y, 294, 18,", "b.draw_text(4, y, 392, 18,")

open(p, 'w', encoding='utf-8').write(s)
print('panel widened, replaced', count)
