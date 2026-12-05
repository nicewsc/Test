p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

# 在正常评估分支前插入调试 tag
old = """      if first_flag"""
new = """      if tag == 'd'
        begin
          pr2 = Enemy_property.new(eid, evid)
          fields = ['@efight', '@efightvalue', '@atk', '@eatk', '@ecanattack',
                    '@ebkb', '@ehp', '@edamage', '@estatus', '@mequip',
                    '@mlevel', '@turncount', '@ecombo', '@nowin']
          buf = []
          fields.each do |fv|
            begin
              buf.push(fv + '=' + pr2.instance_variable_get(fv).inspect.to_s[0, 200])
            rescue
            end
          end
          out.push(eid.to_s + '|' + evid.to_s + '|' + buf.join(' ;; ') + '|0')
        rescue => e
          out.push(eid.to_s + '|' + evid.to_s + '|ERR ' + e.message.to_s + '|0')
        end
        next
      end
      if first_flag"""
assert old in s, 'eval branch missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('debug tag d added')
