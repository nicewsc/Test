p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = "    body = '{' + p.join(',')"
assert old in s, 'body anchor missing'

new = """    begin
      _v181 = {}
      _h181 = $game_variables[181]
      if _h181.is_a?(Array)
        _h181.each_index do |_i181|
          _v181[_i181.to_s] = _h181[_i181] if _h181[_i181] != nil
        end
      elsif _h181.is_a?(Hash)
        _h181.each do |_k181, _v181v|
          _v181[_k181.to_s] = _v181v if _v181v != nil
        end
      end
      p.push('"v181":{' + _v181.map { |_k181, _v181v| '"' + _k181.to_s + '":' + _v181v.to_s }.join(',') + '}')
    rescue
      p.push('"v181":{}')
    end
    body = '{' + p.join(',')"""

if 'v181' not in s:
    s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('v181 export added')
else:
    print('already')
