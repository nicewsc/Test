p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
lines = open(p, encoding='utf-8').read().split('\n')

# 找到标签第一行绘制的位置
i1 = next(i for i, l in enumerate(lines) if l.strip() == 'b.draw_text(4, y, 246, 18, _glines[0].to_s)')

# 在它后面紧接着插入第二行绘制（同色）
lines[i1 + 1:i1 + 1] = [
    '        if _glines.size > 1',
    '          b.draw_text(4, y + 18, 246, 18, _glines[1].to_s)',
    '        end',
]

# 删除原来「改色后画第二行」的块
start = next(i for i, l in enumerate(lines) if l.strip() == 'if _glines.size > 1' and i > i1 + 3)
# 该块结构：if / color / draw / y+=18 / end
assert lines[start + 1].strip() == 'b.font.color = _gcol', lines[start + 1]
end = start + 4
assert lines[end].strip() == 'end', lines[end]
del lines[start:end + 1]

# 末尾把 y 推进放在数字之后：找到 spark 绘制行之后插入
sp = next(i for i, l in enumerate(lines) if l.strip() == 'b.draw_text(320, y, 56, 18, parts[4].to_s)')
lines[sp + 1:sp + 1] = [
    '        if _glines.size > 1',
    '          y += 18',
    '        end',
]

open(p, 'w', encoding='utf-8').write('\n'.join(lines))
print('label lines drawn together, y advanced after numbers')
