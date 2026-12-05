p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\patch_inject_hardening.py'
s = open(p, encoding='utf-8').read()

old = """        _lines = _cmd.split("\\n")
          _first = _lines.shift.to_s.strip
          _authorized = (_tok != '' && _first == 'TOKEN ' + _tok)
          _lines.each do |_ln|"""
# 该文件是要被执行的补丁，这里修正其内容里的 _lines.each 前加授权判断
s = s.replace("""          _authorized = (_tok != '' && _first == 'TOKEN ' + _tok)
          _lines.each do |_ln|""",
"""          _authorized = (_tok != '' && _first == 'TOKEN ' + _tok)
          _lines = [] if !_authorized
          _lines.each do |_ln|""")
open(p, 'w', encoding='utf-8').write(s)
print('injector patch gating fixed')
