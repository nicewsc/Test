# RGSS 最小壳：让 RMXP 脚本能在标准 Ruby 下运行（战斗用，不含图形实现）
require 'zlib'

Dir.chdir('C:/Users/wsc/Desktop/MagicTower')
DATA_DIR = 'C:/Users/wsc/Desktop/MagicTower/Data'

class RGSSError < StandardError; end

# ---------------- 基础类型 ----------------
class Table
  attr_reader :xsize, :ysize, :zsize
  def self._load(s)
    t = allocate
    # RGSS 的 Table payload 是 20 字节头：dim, xsize, ysize, zsize, count。
    # 原来从第 16 字节就开始取 data（少跳了 count），导致所有 Table
    # （element_ranks / state_ranks …）整体偏移 2 个 int16——
    # 表现为 $enemies_skills 的 id 全部 +2，227 凭空多出一个技能 77。
    _dim, xsize, ysize, zsize, _count = s[0, 20].unpack('l<5')
    t.instance_variable_set(:@xsize, xsize)
    t.instance_variable_set(:@ysize, ysize)
    t.instance_variable_set(:@zsize, zsize)
    total = xsize * ysize * zsize
    t.instance_variable_set(:@data, s[20, total * 2].unpack('s<*'))
    t
  end

  def [](x, y = 0, z = 0)
    @data[x + y * @xsize + z * @xsize * @ysize] || 0
  end

  def []=(_x, _y, _z, _v); end
end

class Color
  attr_accessor :red, :green, :blue, :alpha
  def initialize(*_a); end
  def self._load(s)
    o = allocate
    r, g, b, a = s.unpack('E4')
    o.instance_variable_set(:@red, r)
    o.instance_variable_set(:@green, g)
    o.instance_variable_set(:@blue, b)
    o.instance_variable_set(:@alpha, a)
    o
  end
  def marshal_load(_h); end
end

class Tone
  def initialize(*_a); end
  def self._load(s)
    o = allocate
    r, g, b, a = s.unpack('E4')
    o.instance_variable_set(:@red, r)
    o.instance_variable_set(:@green, g)
    o.instance_variable_set(:@blue, b)
    o.instance_variable_set(:@gray, a)
    o
  end
  def marshal_load(_h); end
end

class Rect
  attr_accessor :x, :y, :width, :height
  def initialize(*_a); end
  def self._load(s)
    o = allocate
    x, y, w, h = s.unpack('l<4')
    o.instance_variable_set(:@x, x)
    o.instance_variable_set(:@y, y)
    o.instance_variable_set(:@width, w)
    o.instance_variable_set(:@height, h)
    o
  end
  def marshal_load(_h); end
end

class Font
  attr_accessor :size, :color, :bold, :name, :italic
  def initialize(*_a); end
  def self._load(_s); allocate; end
  def marshal_load(_h); end
end

# ---------------- 图形/输入/音频 ----------------
module Graphics
  class << self
    attr_accessor :frame_rate, :frame_count, :brightness
    def update; end
    def width; 640; end
    def height; 480; end
    def freeze; end
    def transition(*_a); end
    def wait(*_a); end
    def snap_to_bitmap; Bitmap.new; end
  end
end

module Input
  class << self
    def update; end
    def trigger?(_k); false; end
    def press?(_k); false; end
    def repeat?(_k); false; end
    def dir4; 0; end
    def dir8; 0; end
  end
end

module Audio
  class << self
    def method_missing(*_a); nil; end
    def respond_to_missing?(*_a); true; end
  end
end

class Bitmap
  attr_accessor :font
  def initialize(*_a)
    @font = Font.new
  end
  def self._load(_s); allocate; end
  def marshal_load(_h); end
  def method_missing(*_a); nil; end
  def respond_to_missing?(*_a); true; end
end

class Sprite
  def method_missing(*_a); self; end
  def respond_to_missing?(*_a); true; end
end

class Viewport < Sprite; end
class Plane < Sprite; end
class Tilemap < Sprite; end
class Window < Sprite; end
class Window_Base < Window; end

class Win32API
  def initialize(*_a); end
  def call(*_a); 0; end
  def method_missing(*_a); 0; end
end

# ---------------- RPG 数据类 ----------------
module RPG
  @@base_class = nil

  def self.base_class
    return @@base_class if @@base_class

    @@base_class = ::Class.new(::Object) do
      def self._load(arr)
        obj = allocate
        arr.each { |k, v| obj.instance_variable_set("@#{k}", v) }
        obj
      end

      def method_missing(name, *args)
        s = name.to_s
        if s.end_with?('=') && args.size == 1
          instance_variable_set("@#{s[0..-2]}", args[0])
        elsif args.empty?
          iv = "@#{s}"
          return instance_variable_get(iv) if instance_variable_defined?(iv) && !instance_variable_get(iv).nil?
          # RGSS 结构体缺字段时按类型给默认值
          return '' if %w[name description icon_name].include?(s)
          return 0 if s.end_with?('_plus', '_fix') || %w[atk pdef mdef str dex int agi eva hit price power
                                                       variance sp_cost scope occasion plus_state_set
                                                       minus_state_set guard_element_set guard_state_set
                                                       element_set animation1_id animation2_id
                                                       common_event_id recover_hp recover_sp
                                                       recover_hp_rate recover_sp_rate parameter_type
                                                       parameter_points battler_hue].include?(s)
          nil
        else
          super
        end
      end

      def respond_to_missing?(_n, _p = false); true; end
    end
  end

  NAMES = %w[Actor Animation Armor Class CommonEvent Enemy EventCommand Item Map
             MapInfo MoveRoute MoveCommand Skill State System Tileset Troop Weapon
             AudioFile Event].freeze
  NAMES.each do |n|
    const_set(n, ::Class.new(base_class)) unless const_defined?(n, false)
  end

  {
    'Enemy' => %w[Action],
    'Map' => %w[Encounter],
    'Event' => %w[Page],
    'Troop' => %w[Member Page],
    'Animation' => %w[Frame Timing],
    'System' => %w[Words TestBattler],
  }.each do |par, kids|
    pc = const_get(par)
    kids.each do |k|
      pc.const_set(k, ::Class.new(base_class)) unless pc.const_defined?(k, false)
    end
    if kids.include?('Page')
      page = pc.const_get('Page')
      page.const_set('Condition', ::Class.new(base_class)) unless page.const_defined?('Condition', false)
      page.const_set('Graphic', ::Class.new(base_class)) unless page.const_defined?('Graphic', false)
    end
  end

  def self.const_missing(name)
    c = ::Class.new(base_class)
    const_set(name, c)
  end
end

# ---------------- 全局函数 ----------------
def save_data(obj, path)
  File.binwrite(path, Marshal.dump(obj))
end

def load_data(path)
  Marshal.load(File.binread(path))
end

def load_rx(name)
  Marshal.load(File.binread(File.join(DATA_DIR, name)))
end

# ---------------- 数据 ----------------
$data_actors = load_rx('Actors.rxdata')
$data_classes = load_rx('Classes.rxdata')
$data_skills = load_rx('Skills.rxdata')
$data_items = load_rx('Items.rxdata')
$data_weapons = load_rx('Weapons.rxdata')
$data_armors = load_rx('Armors.rxdata')
$data_enemies = load_rx('Enemies.rxdata')
$data_troops = load_rx('Troops.rxdata')
$data_states = load_rx('States.rxdata')
$data_animations = load_rx('Animations.rxdata')
$data_tilesets = load_rx('Tilesets.rxdata')
$data_common_events = load_rx('CommonEvents.rxdata')
$data_system = load_rx('System.rxdata')
$data_mapname = load_rx('MapInfos.rxdata') rescue nil
