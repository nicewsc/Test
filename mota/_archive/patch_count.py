p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old_w = "def self.weapons\n    h = $game_party.instance_variable_get(:@weapons) || {}\n    '[' + h.keys.join(',') + ']'\n  end"
new_w = ("def self.weapons\n    h = $game_party.instance_variable_get(:@weapons) || {}\n"
         "    ks = []\n    h.each { |k, v| ks.push(k) if v.to_i > 0 }\n    '[' + ks.join(',') + ']'\n  end")
old_a = "def self.armors\n    h = $game_party.instance_variable_get(:@armors) || {}\n    '[' + h.keys.join(',') + ']'\n  end"
new_a = ("def self.armors\n    h = $game_party.instance_variable_get(:@armors) || {}\n"
         "    ks = []\n    h.each { |k, v| ks.push(k) if v.to_i > 0 }\n    '[' + ks.join(',') + ']'\n  end")

assert old_w in s and old_a in s, 'export blocks missing'
s = s.replace(old_w, new_w, 1).replace(old_a, new_a, 1)
open(p, 'w', encoding='utf-8').write(s)
print('export filters count>0')
