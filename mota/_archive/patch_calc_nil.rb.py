p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

anchor = "CALC_HOME = ENV['CALC_IO']"
assert anchor in s

patch = """# 计算副本专用：缺失事件（影子/分身）返回安全默认值，避免整场评估崩掉
class NilClass
  def hunt; 0; end
  def enemy_fuck; 0; end
  def enemy_blacktea; 0; end
  def enemy_hp; 0; end
  def enemy_snake; false; end
  def enemy_freeze; false; end
  def rape?; false; end
  def dead?; true; end
  def enemy?; false; end
  def x; 0; end
  def y; 0; end
  def id; 0; end
  def name; ''; end
  def level; 0; end
  def enemy_id; 0; end
  def enemy_level; 0; end
end

"""

if 'class NilClass' not in s:
    s = s.replace(anchor, patch + anchor, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('nil-safety shim added to CALC')
else:
    print('already')
