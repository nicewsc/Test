# encoding: utf-8
# Ruby 侧参考导出器：用 Ruby 自己的 Marshal.load 读出数据，导出与 Python 侧
# 可直接比对的 JSON。
#
# 用法（便携 Ruby）：
#   ruby --disable-gems ruby_ref.rb --mode data --out ref.json Data/Weapons.rxdata
#   ruby --disable-gems ruby_ref.rb --mode save --out ref.json Save/motaSave1.rxdata
#   ruby --disable-gems ruby_ref.rb --mode auto Save/motaSave1.rxdata   # 打到 stdout
#
# 设计要点：
#   * 未知类：捕获 undefined class/module，动态 const_set 后重试；
#   * userdef：Table/Color/Tone/Rect/Bitmap/Font 定义 _load；
#   * U/d：动态类带 marshal_load/load_data，保留 payload；
#   * 字符串统一 force_encoding('UTF-8') + scrub；
#   * 输出规范化：对象带 __class__/attrs，Hash 带 __hash__，引用用 __ref__。
require 'json'
require 'zlib'
require 'stringio'

DIR = File.expand_path(__dir__)

class RawUserdef
  attr_reader :cls, :bytes
  def initialize(cls, bytes)
    @cls = cls
    @bytes = bytes
  end
end

# ---------------- RGSS 基础类型 ----------------
class Table
  attr_reader :dim, :xsize, :ysize, :zsize, :data
  def self._load(s)
    o = allocate
    dim, x, y, z, count = s.unpack('l<5')
    o.instance_variable_set(:@dim, dim)
    o.instance_variable_set(:@xsize, x)
    o.instance_variable_set(:@ysize, y)
    o.instance_variable_set(:@zsize, z)
    o.instance_variable_set(:@data, s[20, count * 2].to_s.unpack('s<*'))
    o
  end
end

class Color
  attr_reader :red, :green, :blue, :alpha
  def self._load(s)
    o = allocate
    r, g, b, a = s.unpack('E4')
    o.instance_variable_set(:@red, r)
    o.instance_variable_set(:@green, g)
    o.instance_variable_set(:@blue, b)
    o.instance_variable_set(:@alpha, a)
    o
  end
end

class Tone
  attr_reader :red, :green, :blue, :gray
  def self._load(s)
    o = allocate
    r, g, b, gray = s.unpack('E4')
    o.instance_variable_set(:@red, r)
    o.instance_variable_set(:@green, g)
    o.instance_variable_set(:@blue, b)
    o.instance_variable_set(:@gray, gray)
    o
  end
end

class Rect
  attr_reader :x, :y, :width, :height
  def self._load(s)
    o = allocate
    x, y, w, h = s.unpack('l<4')
    o.instance_variable_set(:@x, x)
    o.instance_variable_set(:@y, y)
    o.instance_variable_set(:@width, w)
    o.instance_variable_set(:@height, h)
    o
  end
end

class Bitmap
  attr_reader :__payload
  def self._load(s)
    o = allocate
    o.instance_variable_set(:@__payload, s)
    o
  end
  def marshal_load(obj)
    @__payload = obj
  end
end

class Font
  attr_reader :__payload
  def self._load(s)
    o = allocate
    o.instance_variable_set(:@__payload, s)
    o
  end
  def marshal_load(obj)
    @__payload = obj
  end
end

# ---------------- 动态类 ----------------
def define_path(name)
  parts = name.split('::')
  scope = Object
  parts.each do |part|
    if scope.const_defined?(part, false)
      scope = scope.const_get(part, false)
    else
      cls = Class.new
      full = name
      cls.define_singleton_method(:_load) { |s| RawUserdef.new(full, s) }
      cls.class_eval do
        define_method(:marshal_load) { |o| @__payload = o }
        define_method(:load_data) { |o| @__payload = o }
      end
      scope.const_set(part, cls)
      scope = cls
    end
  end
  scope
end

def safe_load_blob(blob)
  tries = 0
  begin
    Marshal.load(blob)
  rescue ArgumentError => e
    m = e.message.match(/undefined class\/module (.+)\z/)
    raise e if m.nil? || tries > 500
    tries += 1
    define_path(m[1])
    retry
  end
end

def safe_load_io(io)
  start = io.pos
  tries = 0
  begin
    Marshal.load(io)
  rescue ArgumentError => e
    m = e.message.match(/undefined class\/module (.+)\z/)
    raise e if m.nil? || tries > 500
    tries += 1
    define_path(m[1])
    io.seek(start)
    retry
  end
end

# ---------------- 文件 / 容器 ----------------
def inflate_file(path)
  raw = File.binread(path)
  if raw.byteslice(0, 3) == "\x1f\x8b\x08".b
    [Zlib::GzipReader.new(StringIO.new(raw)).read, true]
  else
    [raw, false]
  end
end

def load_outer_chunks(inner)
  io = StringIO.new(inner)
  chunks = []
  while io.pos < inner.bytesize
    start = io.pos
    obj = safe_load_io(io)
    chunks << { offset: start, size: io.pos - start, obj: obj, class: obj.class.name }
  end
  chunks
end

def try_decode_sections(value)
  return nil unless value.is_a?(Array) && !value.empty?
  return nil unless value.all? { |x| x.is_a?(String) }

  out = []
  value.each do |packed|
    begin
      blob = Zlib::Inflate.inflate(packed)
      io = StringIO.new(blob)
      obj = safe_load_io(io)
      return nil unless io.pos == blob.bytesize
      out << obj
    rescue StandardError
      return nil
    end
  end
  out
end

def extract_sections(chunks)
  decoded = chunks.map { |c| try_decode_sections(c[:obj]) }
  if decoded.any? { |x| !x.nil? }
    decoded.compact.flatten(1)
  else
    chunks.map { |c| c[:obj] }
  end
end

def class_name(obj)
  case obj
  when RawUserdef then obj.cls
  when Table then 'Table'
  when Color then 'Color'
  when Tone then 'Tone'
  when Rect then 'Rect'
  when Array then 'Array'
  when Hash then 'Hash'
  when nil then 'NilClass'
  when true then 'TrueClass'
  when false then 'FalseClass'
  else obj.class.name
  end
end

def attr(obj, name)
  return nil unless obj.respond_to?(:instance_variable_get)
  iv = "@#{name}"
  obj.instance_variable_defined?(iv) ? obj.instance_variable_get(iv) : nil
end

def walk_objects(sections)
  out = []
  stack = sections.reverse
  seen = {}
  until stack.empty?
    obj = stack.pop
    oid = obj.object_id
    next if seen[oid]
    seen[oid] = true
    out << obj
    case obj
    when Array
      stack.concat(obj.reverse)
    when Hash
      stack.concat(obj.values.reverse)
    end
  end
  out
end

def find_object(sections, name)
  walk_objects(sections).find { |o| class_name(o) == name }
end

def as_pairs(value)
  case value
  when Hash
    value.map { |k, v| [k, v] }
  when Array
    value.map { |x| x.is_a?(Array) ? x.dup : x }
  else
    nil
  end
end

# ---------------- 规范化 ----------------
def sort_rank(value)
  case value
  when true, false then 0
  when Integer then 1
  when Float then 2
  when String, Symbol then 3
  else 4
  end
end

def sort_key(value)
  [sort_rank(value), value.to_s]
end

def utf8(value)
  s = value.to_s.dup.force_encoding(Encoding::UTF_8)
  s.scrub
end

def norm(value, seen = {}, counter = [0])
  case value
  when nil, true, false
    value
  when Integer
    value
  when Float
    if value.nan?
      { '__float__' => 'nan' }
    elsif value.infinite? == 1
      { '__float__' => 'inf' }
    elsif value.infinite? == -1
      { '__float__' => '-inf' }
    else
      value
    end
  when Symbol
    { '__symbol__' => utf8(value) }
  when String
    utf8(value)
  when Table
    {
      '__class__' => 'Table',
      'dim' => value.dim,
      'xsize' => value.xsize,
      'ysize' => value.ysize,
      'zsize' => value.zsize,
      'data' => value.data
    }
  when Color
    { '__class__' => 'Color', 'r' => value.red, 'g' => value.green,
      'b' => value.blue, 'a' => value.alpha }
  when Tone
    { '__class__' => 'Tone', 'r' => value.red, 'g' => value.green,
      'b' => value.blue, 'gray' => value.gray }
  when Rect
    { '__class__' => 'Rect', 'x' => value.x, 'y' => value.y,
      'width' => value.width, 'height' => value.height }
  when Regexp
    { '__class__' => 'Regexp', 'source' => utf8(value.source), 'options' => value.options }
  when Array
    return { '__ref__' => seen[value.object_id] } if seen.key?(value.object_id)
    seen[value.object_id] = counter[0]
    counter[0] += 1
    value.map { |x| norm(x, seen, counter) }
  when Hash
    return { '__ref__' => seen[value.object_id] } if seen.key?(value.object_id)
    seen[value.object_id] = counter[0]
    counter[0] += 1
    pairs = value.map { |k, v| [k, v] }.sort_by { |k, _| sort_key(k) }
    out = { '__hash__' => pairs.map { |k, v| [norm(k, seen, counter), norm(v, seen, counter)] } }
    out['__default__'] = norm(value.default, seen, counter) if value.default
    out
  when RawUserdef
    return { '__ref__' => seen[value.object_id] } if seen.key?(value.object_id)
    seen[value.object_id] = counter[0]
    counter[0] += 1
    { '__class__' => value.cls, '__userdef_hex__' => value.bytes.unpack1('H*') }
  when Class, Module
    { '__class_ref__' => value.name }
  else
    return { '__ref__' => seen[value.object_id] } if seen.key?(value.object_id)
    seen[value.object_id] = counter[0]
    counter[0] += 1
    h = { '__class__' => value.class.name }
    if value.instance_variable_defined?(:@__payload)
      h['__marshal_value__'] = norm(value.instance_variable_get(:@__payload), seen, counter)
    else
      attrs = {}
      value.instance_variables.sort_by(&:to_s).each do |iv|
        attrs[iv.to_s.sub(/\A@/, '')] = norm(value.instance_variable_get(iv), seen, counter)
      end
      h['attrs'] = attrs
    end
    h
  end
end

def norm_attrs(obj, seen = {}, counter = [0])
  attrs = {}
  obj.instance_variables.sort_by(&:to_s).each do |iv|
    attrs[iv.to_s.sub(/\A@/, '')] = norm(obj.instance_variable_get(iv), seen, counter)
  end
  attrs
end

# ---------------- 导出 ----------------
def export_data(path)
  inner, gz = inflate_file(path)
  io = StringIO.new(inner)
  obj = safe_load_io(io)
  raise 'trailing bytes after data Marshal' unless io.pos == inner.bytesize

  {
    'source' => path,
    'kind' => 'data',
    'gzip' => gz,
    'value' => norm(obj)
  }
end

def export_save(path)
  inner, gz = inflate_file(path)
  chunks = load_outer_chunks(inner)
  sections = extract_sections(chunks)

  party = find_object(sections, 'Game_Party')
  player = find_object(sections, 'Game_Player')
  map = find_object(sections, 'Game_Map')
  variables = find_object(sections, 'Game_Variables')
  switches = find_object(sections, 'Game_Switches')
  self_switches = find_object(sections, 'Game_SelfSwitches')
  system = find_object(sections, 'Game_System')

  actor = nil
  if party
    list = attr(party, 'actors')
    actor = list.find { |a| a.is_a?(Object) && !a.nil? } if list.is_a?(Array)
  end
  unless actor
    game_actors = find_object(sections, 'Game_Actors')
    data = game_actors ? attr(game_actors, 'data') : nil
    actor = data.find { |a| a.is_a?(Object) && !a.nil? } if data.is_a?(Array)
  end

  equips = nil
  if actor
    equips = attr(actor, 'equips')
    equips = attr(actor, 'equip_id') if equips.nil?
  end

  party_ids = nil
  if party
    list = attr(party, 'actors')
    party_ids = list.map { |a| a.is_a?(Object) && a.respond_to?(:instance_variable_get) ? attr(a, 'actor_id') : a } if list.is_a?(Array)
  end

  # `$game_self_switches` 在有的存档里被游戏脚本替换成普通 Hash，
  # 此时按类名找不到对象；存档分段位置固定，第 3 段就是它。
  self_data = self_switches ? attr(self_switches, 'data') : nil
  if !self_data.is_a?(Hash) && sections.size > 2 && sections[2].is_a?(Hash)
    self_data = sections[2]
  end

  {
    'source' => path,
    'kind' => 'save',
    'gzip' => gz,
    'chunk_classes' => chunks.map { |c| c[:class] },
    'section_classes' => sections.map { |s| class_name(s) },
    'map_id' => map ? attr(map, 'map_id') : nil,
    'player_pos' => player ? [attr(player, 'x'), attr(player, 'y')] : nil,
    'gold' => party ? attr(party, 'gold') : nil,
    'actor' => actor ? norm_attrs(actor) : nil,
    'equips' => equips ? norm(equips) : nil,
    'variables' => variables ? norm(attr(variables, 'data')) : nil,
    'switches' => switches ? norm(attr(switches, 'data')) : nil,
    'self_switches' => self_data ? as_pairs(self_data) : nil,
    'items' => party ? as_pairs(attr(party, 'items')) : nil,
    'weapons' => party ? as_pairs(attr(party, 'weapons')) : nil,
    'armors' => party ? as_pairs(attr(party, 'armors')) : nil,
    'party_actor_ids' => party_ids,
    'steps' => party ? attr(party, 'steps') : nil,
    'save_count' => system ? attr(system, 'save_count') : nil,
    'chunks' => chunks.map.with_index do |c, i|
      item = { 'index' => i, 'offset' => c[:offset], 'size' => c[:size], 'ruby_class' => c[:class] }
      nested = try_decode_sections(c[:obj])
      item['sections'] = nested.map.with_index { |s, j| { 'index' => j, 'ruby_class' => class_name(s) } } if nested
      item
    end
  }
end

# ---------------- CLI ----------------
mode = 'auto'
out = nil
input = nil
i = 0
while i < ARGV.length
  case ARGV[i]
  when '--mode'
    i += 1
    mode = ARGV[i]
  when '--out'
    i += 1
    out = ARGV[i]
  when '--help', '-h'
    puts 'ruby_ref.rb [--mode auto|data|save] [--out FILE] INPUT'
    exit 0
  else
    input = ARGV[i]
  end
  i += 1
end

if input.nil?
  warn 'usage: ruby_ref.rb [--mode auto|data|save] [--out FILE] INPUT'
  exit 2
end

begin
  if mode == 'auto'
    raw = File.binread(input)
    mode = if raw.byteslice(0, 2) == "\x1f\x8b".b
             input =~ /[\\\/]Save[\\\/]/ ? 'save' : 'data'
           else
             input =~ /[\\\/]Save[\\\/]/ ? 'save' : 'data'
           end
  end
  obj = mode == 'save' ? export_save(input) : export_data(input)
  json = JSON.generate(obj)
  if out
    File.binwrite(out, json)
    warn "wrote #{out} (#{json.bytesize} bytes)"
  else
    STDOUT.write(json)
  end
rescue StandardError => e
  warn "#{e.class}: #{e.message}"
  warn e.backtrace.first(8).join("\n")
  exit 1
end
