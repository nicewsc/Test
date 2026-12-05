p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

anchor = "    body = '{' + p.join(',')"
assert anchor in s, 'body anchor'

patch = """    begin
      _cmd_path = File.join(File.dirname(PATH), 'helper', 'io', 'dsh_cmd.txt')
      if FileTest.exist?(_cmd_path)
        _cmd = File.open(_cmd_path, 'rb') { |f| f.read }
        if _cmd != nil && _cmd.strip != ''
          _cmd.split("\\n").each do |_ln|
            _ln = _ln.strip
            next if _ln == ''
            if _ln =~ /^var:(\\d+)=(-?\\d+)$/
              $game_variables[$1.to_i] = $2.to_i
            elsif _ln =~ /^gold:([+-]\\d+)$/
              $game_party.gain_gold($1.to_i)
            elsif _ln =~ /^hp:(-?\\d+)$/
              $game_actors[1].hp = [[$1.to_i, 1].max, $game_actors[1].maxhp].min
            end
          end
          File.delete(_cmd_path) rescue nil
        end
      end
    rescue
    end
    body = '{' + p.join(',')"""

if 'dsh_cmd' not in s:
    s = s.replace(anchor, patch, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('command channel added')
else:
    print('already')
