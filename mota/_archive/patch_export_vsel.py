p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

old = "    body = '{' + p.join(',')"
assert old in s, 'body anchor'

new = """    begin
      _vsel = {}
      (1..420).each do |_vi|
        begin
          _vv = $game_variables[_vi]
        rescue
          _vv = nil
        end
        next if _vv == nil or _vv == 0 or _vv == false or _vv == ''
        if _vv.is_a?(Integer) or _vv == true or _vv == false
          _vsel[_vi.to_s] = _vv
        elsif _vv.is_a?(Array) and _vv.size <= 20 and _vv.all? { |x| x.is_a?(Integer) or x == nil }
          _vsel[_vi.to_s] = _vv
        end
      end
      p.push('"vsel":{' + _vsel.map { |_k, _v| '"' + _k + '":' + (_v.is_a?(Array) ? '[' + _v.map { |x| x.nil? ? 'null' : x.to_s }.join(',') + ']' : (_v == true ? 'true' : (_v == false ? 'false' : _v.to_s))) }.join(',') + '}')
    rescue
      p.push('"vsel":{}')
    end
    body = '{' + p.join(',')"""

if 'vsel' not in s:
    s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('vsel export added')
else:
    print('already')
