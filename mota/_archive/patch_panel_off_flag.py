p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = """  def self.panel
    if @sp.nil?"""
assert old in s, 'panel anchor'
new = """  def self.panel
    begin
      _off_path = File.join(File.dirname(PATH), 'helper', 'io', 'panel_off.flag')
      if FileTest.exist?(_off_path)
        @sp.visible = false if @sp != nil
        return
      end
      @sp.visible = true if @sp != nil
    rescue
    end
    if @sp.nil?"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('in-game panel can be disabled by flag')
