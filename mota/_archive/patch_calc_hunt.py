p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

# 1) 读取光环参数
anchor = "def load_world"
add = '''HUNT = CALC_HOME + '/dsh_hunt.txt'
$dsh_hunt = {}
$dsh_hunt_mt = nil
def load_hunt
  begin
    return unless File.exist?(HUNT)
    mt = File.mtime(HUNT).to_i
    return if mt == $dsh_hunt_mt
    $dsh_hunt_mt = mt
    h = {}
    File.open(HUNT, 'rb') { |f| f.read }.split(10.chr).each do |ln|
      next if ln.strip == ''
      a = ln.split("\\t")
      next if a.size < 2
      h[a[0].to_i] = a[1]
    end
    $dsh_hunt = h
  rescue
  end
end
def mk_prop(eid, evid)
  h = $dsh_hunt[eid]
  if h != nil && h.to_s.size > 0
    i = h.index('|')
    if i == nil
      return Enemy_property.new(h, evid)
    else
      return Enemy_property.new(h[0, i], evid, h[i + 1, h.size - i - 1])
    end
  end
  Enemy_property.new(eid, evid)
end

def load_world'''
assert anchor in s
s = s.replace(anchor, add, 1)

# 2) 求值处用 mk_prop
s = s.replace("          pr0 = Enemy_property.new(eid, evid)", "          load_hunt\n          pr0 = mk_prop(eid, evid)", 1)
s = s.replace("          prx = Enemy_property.new(eid, evid)", "          load_hunt\n          prx = mk_prop(eid, evid)", 1)
open(p, 'w', encoding='utf-8').write(s)
print('calc applies hunt parameters')
