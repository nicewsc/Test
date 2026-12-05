p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
lines = open(p, encoding='utf-8').read().split('\n')

# 1) 记录标签颜色
for i, l in enumerate(lines):
    if l.strip() == '_glab = parts[2].to_s':
        lines.insert(i, '        _gcol = b.font.color')
        break
else:
    raise SystemExit('label anchor missing')

# 2) 替换换行块（按 token 换行，不拆词）
start = next(i for i, l in enumerate(lines) if l.strip() == '_glab = parts[2].to_s')
end = next(i for i, l in enumerate(lines) if l.strip() == "b.draw_text(4, y, 246, 18, _glines[0].to_s)")
block = [
    '        _glab = parts[2].to_s',
    "        _gtoks = _glab.split(' ').reject { |t| t == '' }",
    '        _glines = []',
    "        _gcur = ''",
    '        _gtoks.each do |_gt|',
    "          _gtry = _gcur == '' ? _gt : _gcur + '  ' + _gt",
    '          if _gcur != \'\' && b.text_size(_gtry).width > 246',
    '            _glines.push(_gcur)',
    '            _gcur = _gt',
    '          else',
    '            _gcur = _gtry',
    '          end',
    '        end',
    "        _glines.push(_gcur) unless _gcur == ''",
    '        if _glines.size > 2',
    '          _glines = _glines[0, 2]',
    "          _glines[1] = _glines[1].to_s + '…'",
    '        end',
]
lines[start:end] = block

# 3) 第二行恢复标签颜色
for i, l in enumerate(lines):
    if l.strip() == 'b.draw_text(4, y + 18, 246, 18, _glines[1].to_s)':
        lines.insert(i, '          b.font.color = _gcol')
        break
else:
    raise SystemExit('second line anchor missing')

open(p, 'w', encoding='utf-8').write('\n'.join(lines))
print('token wrap + color restore applied')
