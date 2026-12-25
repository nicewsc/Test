#!/usr/bin/env ruby
# encoding: utf-8
#==============================================================================
# 纯 Ruby 命令行参考计算器（battle_ref）
#------------------------------------------------------------------------------
# 不启动游戏、不启动 Game.exe，只加载「游戏脚本 + 世界快照」，
# 调用游戏自己的 Enemy_property 算出指定怪物的战斗结果。
# 行为对齐 mota/_archive/calc_server2.rb.txt 的 load_world / process_request。
#
# 用法：
#   ruby battle_ref.rb --world dsh_world.bin --req req.txt --out out.json
#   ruby battle_ref.rb --world dsh_world.bin --eid 225 --evid 57 --equips 150,147,140,145,22,21
#
# 详见同目录 README_battle_ref.md。
#==============================================================================
require 'zlib'
require 'stringio'

# rgss_shim 会 Dir.chdir 到游戏目录，命令行里的相对路径必须先锚定到原工作目录。
ORIG_PWD = Dir.pwd

# rgss_shim 会 Dir.chdir 到游戏目录，并定义 $data_* / Table / RPG 等。
# 优先用入库副本（mota/core/tests/rgss_shim.rb，随仓库走、换机器也在）；
# mota/_tools/ 被 .gitignore 掉，只在老环境里当 fallback。
SHIM = begin
  _local = File.expand_path('rgss_shim.rb', __dir__)
  if File.exist?(_local)
    _local
  else
    File.expand_path('../../_tools/rgss_shim.rb', __dir__)
  end
end
require SHIM

def resolve_path(path)
  return path if path.nil?
  File.absolute_path(path, ORIG_PWD)
end

#--- 计算副本跳过的脚本（与 mota/_tools/battle_test.rb 相同，185 - 2 = 183 ok）---
SKIP_SCRIPTS = ['灯光', 'VA?光', '动画和特殊攻击', '弹出文字', 'Main', '▲Window_SaveBitmap',
                '左侧状态面板', '存档图片错位修复'].freeze

DEFAULT_WORLD = 'C:/Users/wsc/Desktop/MagicTower/helper/io/dsh_world.bin'

# 灯光脚本（被跳过）里 Game_Map#effect_surface 返回的对象，只需要 alpha/color
class BattleEffectSurface
  attr_accessor :alpha, :color

  def initialize
    @alpha = 0
    @color = Color.new
  end

  def change_color(*_a); end
end

module BattleRef
  module_function

  # -------------------------------------------------------------------------
  # 日志 / 输出
  # -------------------------------------------------------------------------
  def log(msg)
    @verbose ||= false
    $stderr.puts(msg.to_s) if @verbose
  end

  def verbose=(v)
    @verbose = v
  end

  def note_err(tag, e)
    $stderr.puts("[warn] #{tag}: #{e.class}: #{e.message}")
  end

  # DSH_ECHO_COUNT=1：打印回音击的事件计数明细（调试用）
  def echo_count_debug
    return unless ENV['DSH_ECHO_COUNT']
    return if $game_map.nil? || $game_map.events.nil?
    focus = ENV['DSH_ECHO_EV']
    if focus
      ev = $game_map.events[focus.to_i]
      if ev
        $stderr.puts("  [echo] focus ev=#{focus} name=#{ev.name.inspect} x=#{ev.x} char=#{ev.character_name.inspect}")
        ev.event.pages.each_with_index do |pg, idx|
          c = pg.condition
          $stderr.puts(format("    page%d graphic=%s sw1=%s/%s sw2=%s/%s var=%s/%s/%s self=%s/%s",
                              idx, pg.graphic.character_name.inspect,
                              c.switch1_valid, c.switch1_id,
                              c.switch2_valid, c.switch2_id,
                              c.variable_valid, c.variable_id, c.variable_value,
                              c.self_switch_valid, c.self_switch_ch))
        end
      end
      return
    end
    n = 0
    $game_map.events.each do |id, ev|
      ok = ev.character_name != "" && !ev.name.include?("EV") && ev.x >= 5
      n += 1 if ok
      $stderr.puts(format("  [echo] ev=%s x=%s name=%s char=%s -> %s",
                          id, ev.x, ev.name.inspect, ev.character_name.inspect, ok))
    end
    $stderr.puts("  [echo] total=#{n} events=#{$game_map.events.size}")
  end

  # -------------------------------------------------------------------------
  # 最小 JSON 编码（只覆盖本程序用到的类型，避免依赖 json gem 的告警）
  # -------------------------------------------------------------------------
  def json_escape(str)
    s = str.to_s.dup.force_encoding(Encoding::UTF_8)
    s = s.scrub unless s.valid_encoding?
    out = +'"'
    s.each_char do |c|
      case c
      when '"'  then out << '\\"'
      when '\\' then out << '\\\\'
      when "\n" then out << '\\n'
      when "\r" then out << '\\r'
      when "\t" then out << '\\t'
      when /[\x00-\x1f]/ then out << format('\\u%04x', c.ord)
      else out << c
      end
    end
    out << '"'
    out
  end

  def json_encode(v)
    case v
    when nil        then 'null'
    when true       then 'true'
    when false      then 'false'
    when Integer    then v.to_s
    when Float      then v.finite? ? v.to_s : 'null'
    when String     then json_escape(v)
    when Symbol     then json_escape(v.to_s)
    when Array      then '[' + v.map { |x| json_encode(x) }.join(',') + ']'
    when Hash       then '{' + v.map { |k, x| json_escape(k.to_s) + ':' + json_encode(x) }.join(',') + '}'
    else json_escape(v.to_s)
    end
  end

  # -------------------------------------------------------------------------
  # Marshal：Ruby 1.8 存档里可能遇到没 eval 到的类 → 动态 const_set 后重试
  # -------------------------------------------------------------------------
  def define_stub(name)
    parts = name.split('::')
    mod = Object
    parts[0...-1].each do |pname|
      mod = mod.const_defined?(pname, false) ? mod.const_get(pname, false) : mod.const_set(pname, Module.new)
    end
    return if mod.const_defined?(parts[-1], false)

    mod.const_set(parts[-1], Class.new do
      def self._load(_s); allocate; end
      def marshal_load(_h); end
      def method_missing(*_a); nil; end
      def respond_to_missing?(*_a); true; end
    end)
  end

  def marshal_load_with_stubs(raw, tag = 'marshal')
    tries = 0
    begin
      Marshal.load(raw)
    rescue ArgumentError => e
      raise unless e.message =~ /undefined class\/module (.+)/
      st = Regexp.last_match(1).strip
      log("#{tag}: stub class #{st}")
      define_stub(st)
      tries += 1
      retry if tries < 500
      raise
    end
  end

  # -------------------------------------------------------------------------
  # 1) eval 游戏脚本
  # -------------------------------------------------------------------------
  def load_scripts
    scripts = Marshal.load(File.binread(File.join(DATA_DIR, 'Scripts.rxdata')))
    fails = []
    scripts.each_with_index do |s, i|
      name = s[1].to_s
      bname = name.dup.force_encoding('BINARY')
      next if SKIP_SCRIPTS.any? { |k| bname.include?(k.dup.force_encoding('BINARY')) }

      src = Zlib::Inflate.inflate(s[2])
      begin
        eval("class Object\n#{src}\nend", TOPLEVEL_BINDING, "script_#{i}_#{name}")
      rescue Exception => e
        fails << [i, name, e]
      end
    end
    log("scripts: #{scripts.size - fails.size}/#{scripts.size} ok")
    fails.each { |f| log("  FAIL #{f[0]} #{f[1]} #{f[2].class}: #{f[2].message.to_s[0, 120]}") }
    [scripts.size, fails.size]
  end

  # -------------------------------------------------------------------------
  # 2) 计算副本自带的 NilClass 补丁（calc_server2.rb.txt:3-20）
  #    缺失事件（影子/分身）返回安全默认值，避免整场评估崩掉。
  # -------------------------------------------------------------------------
  def patch_nilclass
    NilClass.class_eval do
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
  end

  # -------------------------------------------------------------------------
  # 3) 补 RGSS 运行时里缺的东西（都属于「被跳过的图形/灯光脚本」提供的）
  #    --strict 时不打这些补丁，用于对照「原始 shim 行为」。
  # -------------------------------------------------------------------------
  def patch_runtime(strict = false)
    # RGSS 的 Table#[]= 支持 table[x]=v / table[x,y]=v / table[x,y,z]=v 三种元数。
    # rgss_shim 里的 []= 固定 4 个参数，会让「怪物技能预处理」直接抛 ArgumentError。
    Table.class_eval do
      def []=(*args)
        v = args.pop
        @data ||= []
        x = args[0].to_i
        y = args[1].to_i
        z = args[2].to_i
        @data[x + y * @xsize + z * @xsize * @ysize] = v
      end
    end
    return if strict

    # 灯光脚本（被跳过）给 Game_Map 加了 effect_surface / lantern；
    # 战斗脚本用它判断「黑暗」加成（alpha>50 时 +40% 基础攻/敏）。
    # 快照里没有灯光状态，只能按「不黑」处理（alpha=0）。
    unless Game_Map.method_defined?(:effect_surface)
      Game_Map.class_eval do
        def effect_surface
          @battle_effect_surface ||= BattleEffectSurface.new
        end
        def effect_surface=(v)
          @battle_effect_surface = v
        end
      end
    end
    unless Game_Map.method_defined?(:lantern)
      Game_Map.class_eval do
        def lantern; nil; end
        def lantern=(v); @battle_lantern = v; end
      end
    end

    # 灯光脚本里的精灵克隆辅助函数（$sandstorm 用）
    %w[spr_clone spr_clone2 spr_clone3 spr_clone4 spr_clone5 spr_clone6 spr_clone7 spr_clone8 spr_clone9].each do |m|
      next if Object.method_defined?(m)
      Object.send(:define_method, m) { |spr, *_a| spr }
    end

    # RPG::Cache 在 shim 里没有实现；refresh 会拿它取图标
    unless defined?(RPG::Cache)
      c = Module.new do
        def self.method_missing(*_a); nil; end
        def self.respond_to_missing?(*_a); true; end
      end
      RPG.const_set(:Cache, c)
    end

    # 怪物技能预处理里前置攻击的 debuff 计时器会走到 0 后继续 -1，
    # 触发作者留的 exit 断言（script_118:6-9），把整个进程干掉。
    # 实机不会走到（正常流程里 0 时刻就被移除），这里把 0 钳到 1 绕过。
    Enemy_property.class_eval do
      prepend(Module.new do
        def mcleardebuff
          @mdebuff.each { |i| i[0] = 1 if i[0] == 0 } if @mdebuff
          super
        end
      end)
    end
    true
  end

  # -------------------------------------------------------------------------
  # 4) load_world：逐行对齐 calc_server2.rb.txt:148-301
  # -------------------------------------------------------------------------
  def load_world(path, map_override = nil)
    raw = File.binread(path)
    data = marshal_load_with_stubs(raw, 'world')

    $game_actors = data[:actors]
    begin
      $game_actors[1].instance_variable_set('@states', data[:mstates]) if data[:mstates].is_a?(Array)
    rescue StandardError => e
      note_err('mstates', e)
    end
    $game_party = data[:party]
    $game_variables = data[:vars]
    $game_switches = data[:switches]

    # 支援技能列表（被动修正；实机由怪物技能预处理生成，只能靠快照带过来）
    begin
      $supskill = data[:supskill].is_a?(Array) ? data[:supskill] : []
    rescue StandardError
      $supskill = []
    end

    $game_self_switches = if !data[:self_switches].nil?
                            data[:self_switches]
                          else
                            Game_SelfSwitches.new
                          end

    begin
      $new_map = data[:new_map] if !data[:new_map].nil?
    rescue StandardError
    end
    $new_map = [] if $new_map.nil?
    $movedevents = {} if $movedevents.nil?

    begin
      $game_system = Game_System.new
      $game_temp = Game_Temp.new
      $game_screen = Game_Screen.new
      $game_player = Game_Player.new
    rescue StandardError => e
      note_err('engine globals', e)
    end

    begin
      $data_actors         ||= load_data('Data/Actors.rxdata')
      $data_classes        ||= load_data('Data/Classes.rxdata')
      $data_skills         ||= load_data('Data/Skills.rxdata')
      $data_items          ||= load_data('Data/Items.rxdata')
      $data_weapons        ||= load_data('Data/Weapons.rxdata')
      $data_armors         ||= load_data('Data/Armors.rxdata')
      $data_enemies        ||= load_data('Data/Enemies.rxdata')
      $data_troops         ||= load_data('Data/Troops.rxdata')
      $data_states         ||= load_data('Data/States.rxdata')
      $data_animations     ||= load_data('Data/Animations.rxdata')
      $data_tilesets       ||= load_data('Data/Tilesets.rxdata')
      $data_common_events  ||= load_data('Data/CommonEvents.rxdata')
      $data_system         ||= load_data('Data/System.rxdata')
      $data_mapinfos       ||= load_data('Data/MapInfos.rxdata')
      $data_mapname        ||= load_data('Data/MapInfos.rxdata')
    rescue StandardError => e
      note_err('DATA', e)
    end

    $dsh_syn163 = nil
    begin
      $dsh_syn163 = data[:vars][163]
    rescue StandardError
    end

    $game_map = Game_Map.new
    $dsh_syn = nil
    begin
      $dsh_syn = [$game_variables[163], $game_variables[292]]
    rescue StandardError
    end
    syn_saved = $dsh_syn
    log("SYN load=#{$dsh_syn.inspect}")

    map_id = map_override || data[:map_id] || 1
    begin
      $game_map.setup(map_id)
      begin
        if syn_saved
          $game_variables[163] = syn_saved[0]
          $game_variables[292] = syn_saved[1]
        end
      rescue StandardError
      end
      log("WORLD map=#{map_id} (snapshot map=#{data[:map_id].inspect}) ev=#{$game_map.events.nil? ? 'nil' : $game_map.events.size}")
      echo_count_debug
    rescue StandardError => e
      # calc_server2 也是吞掉这个异常继续跑（例如灯光脚本对 nil events 报错）
      note_err('MAP', e)
    end

    begin
      $game_player.moveto(0, 0)
    rescue StandardError
    end

    begin
      Monster.Load
    rescue StandardError => e
      note_err('MLOAD', e)
    end
    begin
      Monster.equipLoad
    rescue StandardError => e
      note_err('ELOAD', e)
    end

    # 实机里由「怪物技能预处理」生成 $enemies_skills 等表，这里直接调用同一个函数
    begin
      EnemyReady.refresh
      log('EnemyReady.refresh OK')
    rescue Exception => e
      note_err('EREADY', e)
      log('  ' + (e.backtrace || []).first(6).join("\n  "))
    end

    # 旁路文件：实机 EnemyReady.refresh 之后的导出（kind<TAB>value，一行一条）。
    # 必须放在 refresh 之后——refresh 第 24 行会把 $supskill 清空，
    # 而快照里的 data[:supskill] 字段目前恒为空 []。
    begin
      _side = File.join(File.dirname(path), 'dsh_supskill.txt')
      if File.exist?(_side)
        _arr = []
        File.open(_side, 'r:bom|utf-8') do |fh|
          fh.each_line do |ln|
            ln = ln.chomp
            next if ln.strip.empty?
            cols = ln.split("\t")
            next if cols.size < 2
            _arr << [cols[0].to_i, cols[1]]
          end
        end
        $supskill = _arr
        $stderr.puts("[supskill] 从 #{_side} 读到 #{_arr.size} 条: #{_arr.inspect}") if ENV['DSH_TRACE_SUPSKILL']
      end
    rescue StandardError
    end

    begin
      @pristine_actor = Marshal.dump($game_actors[1])
    rescue StandardError => e
      note_err('PRISTINE', e)
      @pristine_actor = nil
    end

    data
  end

  # -------------------------------------------------------------------------
  # 4) load_save：从 RMXP 存档读（对齐 mota/_tools/battle_test.rb:24-72）
  #    gzip → 5 段 Marshal → 末段 14 个 zlib 字符串 → 逐个 inflate 成全局对象
  # -------------------------------------------------------------------------
  def inflate_section(packed)
    return nil if packed.nil?
    marshal_load_with_stubs(Zlib::Inflate.inflate(packed), 'save')
  end

  # battle_test.rb:73-109 —— 复刻 EnemyReady.refresh 的全局初始化
  def refresh_replica
    $floorenemies = []
    $fleinfo = []
    $fledam = []
    $fleres = []
    $flenum = []
    $fleicon = []
    $flespcost = []
    $flelibra = []
    $flehavedam = []
    $supskill = []
    $event_damage = {}
    $sandstorm = []
    $tuihua = false
    $tuihua1 = 0
    $tuihua2 = 0
    $juewang = 0
    $juewang1 = 0
    $jinmo = [0, 0]
    $fanzhuan = false
    $revenge = []
    $kuosan = []
    $sleep = false
    $godshooter = 0
    $ymjl = nil
    $yzzf = nil
    $emkr = nil
    $bbcy = 0
    $jjc = {}
    [[114, []], [51, []], [72, []], [119, []], [129, []], [121, []],
     [163, 0], [190, []], [142, []], [140, []], [139, []], [211, {}],
     [222, []], [223, []], [242, []], [280, []], [292, 0]].each do |idx, val|
      $game_variables[idx] = val
    end
    [303, 312, 335, 336, 389, 388, 281].each do |idx|
      $game_variables[idx] = {} unless $game_variables[idx].is_a?(Hash)
    end
    true
  end

  def load_save(path, map_override = nil)
    raw = Zlib::GzipReader.open(path) { |gz| gz.read }
    io = StringIO.new(raw)
    # 外层 5 段：Bitmap / 标题 / 时间 / 校验 / 14 个 zlib 字符串
    outer = []
    5.times { outer << Marshal.load(io) }
    sections = outer[4]
    raise "存档格式不对：第 5 段不是数组（#{sections.class}）" unless sections.is_a?(Array)

    $game_system        = inflate_section(sections[0])
    $game_variables     = inflate_section(sections[1])
    $game_self_switches = inflate_section(sections[2])
    $game_switches      = inflate_section(sections[3])
    $game_troop         = inflate_section(sections[4])
    saved_map           = inflate_section(sections[5])
    $game_player        = inflate_section(sections[6])
    $game_screen        = inflate_section(sections[7])
    $game_actors        = inflate_section(sections[8])
    $game_party         = inflate_section(sections[9])
    $floorenemies       = inflate_section(sections[10])
    $fledam             = inflate_section(sections[11])
    $movedevents        = inflate_section(sections[12])
    $new_map            = sections.size > 13 ? inflate_section(sections[13]) : []

    $game_temp = Game_Temp.new
    begin
      Monster.Load
    rescue StandardError => e
      note_err('MLOAD', e)
    end

    # 与 battle_test.rb 一致：手动复刻 EnemyReady.refresh 的全局初始化
    refresh_replica
    $dsh_syn = nil  # 存档模式没有 calc 的 SYN 还原

    map_id = map_override || (saved_map.map_id rescue 1)
    $game_map = Game_Map.new
    begin
      $game_map.setup(map_id)
      begin
        sm_es = saved_map.instance_variable_get(:@effect_surface)
        if sm_es
          sm_alpha = sm_es.instance_variable_get(:@a)
          $game_map.effect_surface.alpha = sm_alpha if sm_alpha
        end
      rescue StandardError => e
        note_err('EFFECTALPHA', e)
      end
      log("SAVE map=#{map_id} ev=#{$game_map.events.nil? ? 'nil' : $game_map.events.size}")
      echo_count_debug
    rescue StandardError => e
      note_err('MAP', e)
    end

    begin
      @pristine_actor = Marshal.dump($game_actors[1])
    rescue StandardError => e
      note_err('PRISTINE', e)
      @pristine_actor = nil
    end

    { map_id: map_id }
  end

  # -------------------------------------------------------------------------
  # 3) 装备替换：对齐 calc_server2.rb.txt:821-869
  # -------------------------------------------------------------------------
  def equip_apply(a, arr)
    saved_eq = nil
    begin
      saved_eq = a.equip_id.clone
    rescue StandardError
    end
    saved_w = nil
    begin
      saved_w = $game_party.instance_variable_get('@weapons').clone
    rescue StandardError
    end
    i = 0
    while i < arr.size
      v = arr[i].nil? ? 0 : arr[i]
      begin
        $game_party.gain_weapon(v, 1) if v != 0 && $game_party.weapon_number(v) <= 0
        a.equip(i, v)
      rescue StandardError
      end
      i += 1
    end
    [saved_eq, saved_w]
  end

  def equip_restore(a, saved)
    saved_eq = saved[0]
    saved_w = saved[1]
    begin
      if !saved_eq.nil?
        i = 0
        while i < saved_eq.size
          begin
            a.equip(i, saved_eq[i].nil? ? 0 : saved_eq[i])
          rescue StandardError
          end
          i += 1
        end
      end
    rescue StandardError
    end
    begin
      $game_party.instance_variable_set('@weapons', saved_w) if !saved_w.nil?
    rescue StandardError
    end
    saved
  end

  # -------------------------------------------------------------------------
  # 5) 静态属性（--attrs）：Enemy_property.new(eid, evid, [], false)
  #    最后一个参数 battlesw=false → 只跑 battle_init，不进回合循环
  # -------------------------------------------------------------------------
  def attrs_row(eid, evid, pr)
    pick = lambda do |iv|
      begin
        v = pr.instance_variable_get(iv)
        next nil if v.nil?
        v.is_a?(Array) ? v[0] : v
      rescue StandardError
        nil
      end
    end
    raw = lambda do |iv|
      begin
        pr.instance_variable_get(iv)
      rescue StandardError
        nil
      end
    end
    {
      'eid' => eid,
      'evid' => evid,
      'ea' => pick.call('@ea'),
      'ed' => pick.call('@ed'),
      'emaxhp' => pick.call('@emaxhp'),
      'ehp' => pick.call('@ehp'),
      'emiss' => pick.call('@emiss'),
      'edex' => pick.call('@edex'),
      'eshield' => pick.call('@eshield'),
      'enomagic' => pick.call('@enomagic'),
      'ecombo' => pick.call('@ecombo'),
      'espcomp' => pick.call('@espcomp'),
      'turncount' => pick.call('@turncount'),
      'elist' => raw.call('@elist'),
      'evlist' => raw.call('@evlist'),
      'kind' => pick.call('@kind'),
      'bkb' => pick.call('@ebkb'),
      # 行动列表（调试用）：看 efight 和 efightvalue 是否一一对应
      'efight' => raw.call('@efight'),
      'efightvalue' => raw.call('@efightvalue'),
      'scopes' => ($enemies_skills[eid] || []).map { |x| $data_skills[x].scope }
    }
  end

  # -------------------------------------------------------------------------
  # 7) --trace：用 TracePoint 记录某个实例变量在 battle_init 里的每次变化
  #    只跟 Enemy_property 的 battle_init，不跟回合循环。
  # -------------------------------------------------------------------------
  class Tracer
    # eval 时源码是 "class Object\n<src>\nend"，所以 eval 行号 = 原脚本行号 + 1
    EVAL_LINE_OFFSET = 1

    attr_reader :records, :initial, :entry

    def initialize(attrs)
      @attrs = attrs.map { |a| a.to_s.start_with?('@') ? a.to_s : "@#{a}" }
      @records = {}
      @attrs.each { |a| @records[a] = [] }
      @initial = {}
      @prev = {}
      @entry = {}
      @obj = nil
      @depth = 0
      @in_init = false
      @last = nil

      @call_tp = TracePoint.new(:call, :return) do |t|
        next unless t.defined_class == Enemy_property && t.method_id == :battle_init
        if t.event == :call
          @depth += 1
          next if @depth > 1  # battle_init 里又造了别的 Enemy_property，忽略
          @obj = t.self
          @in_init = true
          @last = nil
          @attrs.each do |a|
            v = BattleRef.snap(t.self.instance_variable_get(a))
            @initial[a] = v
            @prev[a] = v
            @entry[a] = [t.path.to_s, real_line(t.path.to_s, t.lineno)]
          end
        else
          # battle_init 的最后一行如果改了值，不会再有下一条 line 事件，
          # 这里补一次结算。
          if @depth == 1 && @obj && @in_init
            @attrs.each do |a|
              cur = BattleRef.snap(@obj.instance_variable_get(a))
              next if cur == @prev[a]
              loc = @last || [t.path.to_s, real_line(t.path.to_s, t.lineno)]
              @records[a] << [loc[0], loc[1], BattleRef.snap(cur), BattleRef.snap(@prev[a])]
              @prev[a] = cur
            end
          end
          @depth -= 1
          @in_init = false if @depth <= 0
        end
      end

      # :line 事件在「执行该行之前」触发，所以上一行造成的改动要到下一行才看得见。
      # 归属行号用 @last（上一条执行过的行），而不是当前事件的行。
      @line_tp = TracePoint.new(:line) do |t|
        next unless @in_init
        next unless t.self.equal?(@obj)
        here = [t.path.to_s, real_line(t.path.to_s, t.lineno)]
        @attrs.each do |a|
          cur = BattleRef.snap(t.self.instance_variable_get(a))
          next if cur == @prev[a]
          loc = @last || here
          @records[a] << [loc[0], loc[1], BattleRef.snap(cur), BattleRef.snap(@prev[a])]
          @prev[a] = cur
        end
        @last = here
      end
    end

    def real_line(path, lineno)
      path.start_with?('script_') ? lineno - EVAL_LINE_OFFSET : lineno
    end

    # eval 的脚本名来自 Marshal（ASCII-8BIT），拼接前统一成 UTF-8
    def utf8(s)
      s.to_s.dup.force_encoding(Encoding::UTF_8).scrub
    end

    def enable
      @call_tp.enable
      @line_tp.enable
      self
    end

    def disable
      @line_tp.disable
      @call_tp.disable
      self
    end

    def render(eid, evid)
      out = []
      @attrs.each do |a|
        e = @entry[a] || ['?', '?']
        out << "# ===== trace #{a}  eid=#{eid} evid=#{evid}  (battle_init only) ====="
        out << "# initial #{a} = #{@initial[a].inspect}   (battle_init 入口 #{utf8(e[0])}:#{e[1]})"
        recs = @records[a]
        if recs.empty?
          out << "# #{a} 在 battle_init 期间没有变化"
        else
          recs.each do |path, line, cur, before|
            out << format('%s:%s  %s = %s   (前一值 %s)', utf8(path), line, a, cur.inspect, before.inspect)
          end
        end
        final = @prev[a]
        out << "# final #{a} = #{final.inspect}   (共 #{recs.size} 次变化)"
      end
      out.join("\n")
    end
  end

  def snap(v)
    v.dup
  rescue TypeError, NoMethodError
    v
  end

  # -------------------------------------------------------------------------
  # 8) 单条请求 → 结果哈希
  # -------------------------------------------------------------------------
  def calc_one(eid, evid, equips, attrs_mode = false)
    return { 'eid' => eid, 'evid' => evid, 'equips' => equips,
             'error' => 'invalid eid' } if eid <= 0

    # process_request 对每个 equip 串的第一条都会从 pristine actor 复制
    # （注意：Game_Actors 只有 [] 没有 []=，calc_server2 也是在 begin/rescue 里
    #  静默失败的，所以这里保持同样的行为——同一个 actor 对象被原地复用）
    begin
      $game_actors[1] = Marshal.load(@pristine_actor) if @pristine_actor
    rescue StandardError => e
      # 与 calc_server2 一致：Game_Actors 只有 [] 没有 []=，这一步本来就失败，
      # 同一个 actor 对象会被原地复用。这里只记 verbose 日志。
      log("ACTOR restore skipped (expected): #{e.class}")
    end
    a = $game_actors[1]
    saved0 = equip_apply(a, equips)

    dmg = nil
    spcost = nil
    nowin = nil
    havedamage = nil
    hprate = nil
    turncount = nil
    ea = nil
    ed = nil
    pr = nil
    err = nil
    begin
      # process_request 在算之前会把「亡灵协同 / 机械行军」变量恢复成快照值
      begin
        if $dsh_syn
          $game_variables[163] = $dsh_syn[0]
          $game_variables[292] = $dsh_syn[1]
        end
      rescue StandardError
      end
      if attrs_mode
        pr = Enemy_property.new(eid, evid, [], false)
        return attrs_row(eid, evid, pr)
      end
      # DSH_LOOP_TRACE=1：追踪回合循环里的关键方法（调试 Python 复刻的差异用）。
      # 默认关闭，不影响正常输出。
      if ENV['DSH_LOOP_TRACE']
        _lt = TracePoint.new(:call, :return) do |t|
          next unless t.defined_class == Enemy_property
          next unless %i[mturn_damage mcleardebuff player_first_active mtd_extra mrecover mrecover2 battle_init normal_battle_eattack enemy_skill].include?(t.method_id)
          if t.event == :call
            $stderr.puts "[#{t.method_id}] mhitrate=#{t.self.instance_variable_get(:@mhitrate).inspect} " \
                         "mdebuff=#{t.self.instance_variable_get(:@mdebuff).inspect} " \
                         "ehp=#{t.self.instance_variable_get(:@ehp).inspect} " \
                         "edamage=#{t.self.instance_variable_get(:@edamage).inspect} " \
                         "spcost=#{t.self.instance_variable_get(:@spcost).inspect} " \
                         "turn=#{t.self.instance_variable_get(:@turncount).inspect} " \
                         "poison=#{t.self.instance_variable_get(:@poison).inspect} " \
                         "mhpre=#{t.self.instance_variable_get(:@mhpre).inspect} " \
                         "mhprerate=#{t.self.instance_variable_get(:@mhprerate).inspect} " \
                         "mequip=#{t.self.instance_variable_get(:@mequip).inspect} " \
                         "lsvar=#{t.self.instance_variable_get(:@lsvar).inspect} " \
                         "getd=#{t.self.instance_variable_get(:@getd).inspect} " \
                         "eskill=#{t.self.instance_variable_get(:@eskill)&.first.inspect} " \
                         "md=#{t.self.instance_variable_get(:@md).inspect} " \
                         "mvampire=#{t.self.instance_variable_get(:@mvampire).inspect} " \
                         "eturn=#{t.self.instance_variable_get(:@eturn).inspect} " \
                         "efight=#{t.self.instance_variable_get(:@efight).inspect} " \
                         "efightvalue=#{t.self.instance_variable_get(:@efightvalue).inspect} " \
                         "est233=#{t.self.instance_variable_get(:@estatus)&.dig(233).inspect} " \
                         "est398=#{t.self.instance_variable_get(:@estatus)&.dig(398).inspect} " \
                         "ebkb=#{t.self.instance_variable_get(:@ebkb).inspect} " \
                         "mshield=#{t.self.instance_variable_get(:@mshield).inspect} ma=#{t.self.instance_variable_get(:@ma).inspect} mtd_extra=#{t.self.mtd_extra(t.self.instance_variable_get(:@rtarget)) rescue nil} combo=#{t.self.mturn_combo_ok?(t.self.instance_variable_get(:@rtarget)) rescue nil} sw206=#{$game_switches[206].inspect} tuihua=#{$tuihua.inspect} oldmcombo=#{t.self.instance_variable_get(:@oldmcombo).inspect} ecanspell=#{t.self.instance_variable_get(:@ecanspell).inspect} ecombo=#{t.self.instance_variable_get(:@ecombo).inspect} oldecombo=#{t.self.instance_variable_get(:@oldecombo).inspect} emakedamage=#{t.self.instance_variable_get(:@emakedamage).inspect} ecrit=#{t.self.instance_variable_get(:@ecrit).inspect} pmiss=#{t.self.player_miss(t.self.instance_variable_get(:@rtarget)) rescue nil} enodamage=#{t.self.instance_variable_get(:@enodamage).inspect} eshield=#{t.self.instance_variable_get(:@eshield).inspect} mhitrate=#{t.self.instance_variable_get(:@mhitrate).inspect} " \
                         "mphysicaldef=#{t.self.instance_variable_get(:@mphysicaldef).inspect} " \
                         "v163=#{$game_variables[163].inspect} " \
                         "vraw=#{$game_variables.instance_variable_get(:@data)&.dig(163).inspect} " \
                         "vrange=#{$game_variables.instance_variable_get(:@data)&.slice(155, 12).inspect} " \
                         "vsize=#{$game_variables.instance_variable_get(:@data)&.size.inspect} " \
                         "maxhp=#{t.self.instance_variable_get(:@actor)&.maxhp.inspect}"
          else
            $stderr.puts "  => #{t.return_value.inspect}"
          end
        end
        pr = nil
        _lt.enable { pr = Enemy_property.new(eid, evid) }
      else
        pr = Enemy_property.new(eid, evid)
      end
      dmg = pr.got_damage
      nowin = pr.got_nowin
      spcost = pr.got_spcost
      havedamage = pr.have_damage
      begin; hprate = pr.got_hprate; rescue StandardError; hprate = nil; end
      begin; turncount = pr.got_turncount; rescue StandardError; turncount = nil; end
      begin; ea = pr.got_ea; rescue StandardError; ea = nil; end
      begin; ed = pr.got_ed; rescue StandardError; ed = nil; end
    rescue Exception => e
      err = "#{e.class}: #{e.message}"
      note_err("CALC eid=#{eid} evid=#{evid}", e)
      log('  ' + (e.backtrace || []).first(8).join("\n  "))
      if attrs_mode
        # 静态属性模式：拿不到的字段给 null，不因为一只怪崩整批
        row = attrs_row(eid, evid, nil)
        row['error'] = err
        return row
      end
    ensure
      equip_restore(a, saved0)
    end

    {
      'eid' => eid,
      'evid' => evid,
      'equips' => equips,
      'damage' => dmg,
      'spcost' => spcost,
      'nowin' => nowin,
      'havedamage' => havedamage,
      'hprate' => hprate,
      '_turncount' => turncount,
      '_ea' => ea,
      '_ed' => ed,
      '_est87' => (pr ? (begin; st = pr.instance_variable_get(:@estatus); st.is_a?(Hash) ? st[87] : (st[87] if st.is_a?(Array)); rescue StandardError; nil; end) : nil),
      '_oldeshield' => (pr ? (pr.instance_variable_get(:@oldeshield) rescue nil) : nil),
      '_eshield' => (pr ? (pr.instance_variable_get(:@eshield) rescue nil) : nil),
      '_eatimes' => (pr ? (pr.instance_variable_get(:@eatimes) rescue nil) : nil),
      '_etd' => (pr ? (pr.instance_variable_get(:@etd) rescue nil) : nil),
      '_enomagic' => (pr ? (pr.instance_variable_get(:@enomagic) rescue nil) : nil),
      '_edecmagic' => (pr ? (pr.instance_variable_get(:@edecmagic) rescue nil) : nil),
      '_mhitrate2' => (pr ? (pr.instance_variable_get(:@mhitrate) rescue nil) : nil),
      '_mofang' => (pr ? (pr.instance_variable_get(:@mofang) rescue nil) : nil),
      '_alldamage' => (pr ? (pr.instance_variable_get(:@alldamage) rescue nil) : nil),
      '_havedamage' => (pr ? (pr.instance_variable_get(:@havedamage) rescue nil) : nil),
      '_edamage' => (pr ? (pr.instance_variable_get(:@edamage) rescue nil) : nil),
      '_etdc' => (pr ? (pr.instance_variable_get(:@etdc) rescue nil) : nil),
      '_getd' => (pr ? (pr.instance_variable_get(:@getd) rescue nil) : nil),
      '_esd' => (pr ? (pr.instance_variable_get(:@esd) rescue nil) : nil),
      '_pcs' => (pr ? (pr.instance_variable_get(:@pcs) rescue nil) : nil),
      '_rtarget' => (pr ? (pr.instance_variable_get(:@rtarget) rescue nil) : nil),
      '_ehp' => (pr ? (pr.instance_variable_get(:@ehp) rescue nil) : nil),
      '_eall_fin' => (pr ? (pr.eall_fin rescue nil) : nil),
      '_mshield' => (pr ? (pr.instance_variable_get(:@mshield) rescue nil) : nil),
      '_mphysicaldef' => (pr ? (pr.instance_variable_get(:@mphysicaldef) rescue nil) : nil),
      '_mdecdamage' => (pr ? (pr.instance_variable_get(:@mdecdamage) rescue nil) : nil),
      '_ecombo' => (pr ? (pr.instance_variable_get(:@ecombo) rescue nil) : nil),
      '_enormal_attack' => (pr ? (pr.instance_variable_get(:@enormal_attack) rescue nil) : nil),
      '_player_miss' => (pr ? (pr.player_miss(pr.instance_variable_get(:@rtarget)) rescue nil) : nil),
      '_eturn_damage' => (pr ? (pr.eturn_damage(pr.instance_variable_get(:@rtarget)) rescue nil) : nil),
      '_mtd' => (pr ? (pr.instance_variable_get(:@mtd) rescue nil) : nil),
      '_error' => err,
      'oldmshield' => (pr ? (pr.instance_variable_get(:@oldmshield) rescue nil) : nil),
      'mshield' => (pr ? (pr.instance_variable_get(:@mshield) rescue nil) : nil),
      'mmagicdef' => (pr ? (pr.instance_variable_get(:@mmagicdef) rescue nil) : nil)
    }
  end

  # -------------------------------------------------------------------------
  # 5) 变量覆盖（--var 130=370 这种），用于补快照里缺的瞬时状态
  # -------------------------------------------------------------------------
  def apply_var_overrides(pairs)
    return if pairs.nil? || pairs.empty?
    pairs.each do |idx, val|
      begin
        $game_variables[idx] = val
        log("VAR override [#{idx}] = #{val.inspect}")
      rescue StandardError => e
        note_err("VAR #{idx}", e)
      end
    end
  end

  # -------------------------------------------------------------------------
  # 9) --trace 单条：只跑 battle_init（battlesw=false），记录属性变化
  # -------------------------------------------------------------------------
  def trace_one(eid, evid, equips, attrs)
    begin
      $game_actors[1] = Marshal.load(@pristine_actor) if @pristine_actor
    rescue StandardError => e
      log("ACTOR restore skipped (expected): #{e.class}")
    end
    a = $game_actors[1]
    saved0 = equip_apply(a, equips)
    err = nil
    tracer = Tracer.new(attrs)
    begin
      begin
        if $dsh_syn
          $game_variables[163] = $dsh_syn[0]
          $game_variables[292] = $dsh_syn[1]
        end
      rescue StandardError
      end
      tracer.enable
      Enemy_property.new(eid, evid, [], false)
    rescue Exception => e
      err = "#{e.class}: #{e.message}"
      note_err("TRACE eid=#{eid} evid=#{evid}", e)
      log('  ' + (e.backtrace || []).first(8).join("\n  "))
    ensure
      tracer.disable
      equip_restore(a, saved0)
    end
    text = tracer.render(eid, evid)
    text += "\n# error: #{err}" if err
    { '_trace_text' => text }
  end

  # -------------------------------------------------------------------------
  # 10) --actor-attrs：当前角色的派生属性（Game_Actor 的方法，不是实例变量）
  #     逐个 rescue，拿不到的给 nil，绝不因为一个方法抛异常整行失败。
  # -------------------------------------------------------------------------
  def actor_attrs
    idx = 1
    begin
      idx = $game_variables[1] + 1
    rescue StandardError
      idx = 1
    end
    a = begin
      $game_actors[idx]
    rescue StandardError
      nil
    end
    a ||= begin
      $game_actors[1]
    rescue StandardError
      nil
    end
    return nil if a.nil?

    pick = lambda do |meth|
      begin
        a.send(meth)
      rescue Exception
        nil
      end
    end
    scalar = lambda do |v|
      case v
      when nil, true, false, Integer, Float, String, Symbol then v
      when Array then v.map { |x| (x.is_a?(Integer) || x.is_a?(Float) || x.is_a?(String)) ? x : nil }
      else nil
      end
    end

    names = %w[name level hp sp maxhp maxsp str dex agi int armorbreak atkspeed
               hprecover sprecover vampire magicvp shield hitrate miss defence
               magicdef skilldam eva hit sprecover2 magicpower]
    out = {}
    names.each { |n| out[n] = scalar.call(pick.call(n.to_sym)) }
    %w[equip_id skills states states_turn].each do |n|
      v = pick.call(n.to_sym)
      # states_turn 没有 attr_accessor（010 只有 attr_reader :states），退回实例变量
      iv = "@#{n}"
      v = a.instance_variable_get(iv) if v.nil? && a.instance_variable_defined?(iv)
      out[n] = v.is_a?(Array) || v.is_a?(Hash) ? v.dup : nil
    end
    out['actor_id'] = pick.call(:id)
    out['class_id'] = pick.call(:class_id)
    out
  end

  # -------------------------------------------------------------------------
  # 11) 请求解析
  # -------------------------------------------------------------------------
  def parse_line(line)
    parts = line.split('|')
    return nil if parts.size < 3
    eid = parts[0].to_i
    slots = parts[2].to_i
    slots = 6 if slots <= 0
    return nil if eid <= 0 || eid > 5000 || slots > 12

    evid = parts.size > 3 ? parts[3].to_i : 0
    arr = parts[1].to_s.split(',').map { |x| x.to_i }
    arr = arr.map { |v| (v < 0 || v > 3000) ? 0 : v }
    arr = arr[0, slots]
    arr = Array.new(slots, 0) if arr.nil?
    arr = arr + Array.new(slots - arr.size, 0) if arr.size < slots
    [eid, evid, arr]
  end
end

#==============================================================================
# CLI
#==============================================================================
def usage
  $stderr.puts <<~TXT
    用法:
      ruby battle_ref.rb --world <dsh_world.bin> --req <请求文件> --out <输出json>
      ruby battle_ref.rb --save  <存档.rxdata>    --req <请求文件> --out <输出json>
      ruby battle_ref.rb --world <dsh_world.bin> --eid 225 --evid 57 --equips 150,147,140,145,22,21
      ruby battle_ref.rb --world <dsh_world.bin> --eid 225 --evid 57 --attrs

    选项:
      --world PATH    世界快照（默认 #{DEFAULT_WORLD}），与 --save 二选一
      --save PATH     RMXP 存档（gzip + 14 段 zlib），与 --world 二选一
      --req PATH      请求文件，每行 eid|equips|slots|evid
      --out PATH      输出文件（默认 stdout）
      --attrs         只输出静态属性（Enemy_property.new(eid, evid, [], false)）
      --actor-attrs   输出当前角色的派生属性（Game_Actor 的方法，逐项 rescue）
      --trace ATTR    追踪某个实例变量在 battle_init 里的每次变化（可重复，如 --trace @ea）
      --map N         覆盖快照/存档里的 map_id（请求里的 evid 是「当地图」的事件 id）
      --var IDX=VAL   覆盖某个 $game_variables 项（可重复，用于补瞬时状态）
      --repeat N      同一批请求重复算 N 遍（每遍重新加载快照），校验稳定性
      --extra         输出里额外带 turncount / ea / ed
      --strict        不打环境补丁（Table#[]= 除外），用于对照原始 shim 行为
      --verbose       把加载与计算过程打到 stderr
      -h, --help
  TXT
end

world_path = nil
save_path = nil
req_path = nil
out_path = nil
repeat = 1
extra = false
strict = false
attrs_mode = false
actor_attrs_mode = false
trace_attrs = nil
map_override = nil
var_overrides = nil
single = nil
argv = ARGV.dup
until argv.empty?
  switch = argv.shift
  case switch
  when '--world'   then world_path = resolve_path(argv.shift)
  when '--save'    then save_path = resolve_path(argv.shift)
  when '--req'     then req_path = resolve_path(argv.shift)
  when '--out'     then out_path = resolve_path(argv.shift)
  when '--repeat'  then repeat = argv.shift.to_i
  when '--extra'   then extra = true
  when '--strict'  then strict = true
  when '--attrs'   then attrs_mode = true
  when '--actor-attrs' then actor_attrs_mode = true
  when '--trace'
    # 支持两种写法：
    #   --trace @ea --trace @ed      （多次传参；PowerShell 有时会把 @ 开头的参数吞掉）
    #   --trace ea,ed                （逗号分隔，推荐在 PowerShell 下用）
    argv.shift.to_s.split(',').each do |t|
      t = t.strip
      next if t.empty?
      (trace_attrs ||= []) << (t.start_with?('@') ? t : "@#{t}")
    end
  when '--map'     then map_override = argv.shift.to_i
  when '--var'
    spec = argv.shift.to_s
    k, v = spec.split('=', 2)
    vs = spec.include?('=') ? v : ''
    val = if vs =~ /\A-?\d+\z/
            vs.to_i
          elsif vs == 'true' then true
          elsif vs == 'false' then false
          else vs
          end
    (var_overrides ||= []) << [k.to_i, val]
  when '--verbose' then BattleRef.verbose = true
  when '--eid'     then (single ||= {})[:eid] = argv.shift.to_i
  when '--evid'    then (single ||= {})[:evid] = argv.shift.to_i
  when '--equips'  then (single ||= {})[:equips] = argv.shift
  when '--slots'
    argv.shift
  when '-h', '--help' then usage; exit 0
  else
    $stderr.puts("未知参数: #{switch}")
    usage
    exit 2
  end
end

if world_path && save_path
  $stderr.puts("--world 和 --save 只能二选一")
  exit 2
end
world_path ||= DEFAULT_WORLD unless save_path

unless single || req_path || actor_attrs_mode
  usage
  exit 2
end
repeat = 1 if repeat < 1
if trace_attrs && !trace_attrs.empty? && repeat > 1
  $stderr.puts("[warn] --trace 与 --repeat 一起用没有意义，repeat 强制为 1")
  repeat = 1
end

requests = []
if single
  eid = single[:eid].to_i
  evid = single[:evid].to_i
  raw = single[:equips].to_s
  slots = raw.split(',').size
  slots = 6 if slots <= 0
  line = "#{eid}|#{raw}|#{slots}|#{evid}"
  requests << line
end
if req_path
  unless File.exist?(req_path)
    $stderr.puts("请求文件不存在: #{req_path}")
    exit 2
  end
  File.read(req_path).each_line do |ln|
    ln = ln.strip
    next if ln.empty?
    next if ln.start_with?('#')
    requests << ln
  end
end

if save_path
  unless File.exist?(save_path)
    $stderr.puts("存档不存在: #{save_path}")
    exit 2
  end
elsif !File.exist?(world_path)
  $stderr.puts("世界快照不存在: #{world_path}")
  exit 2
end

#------------------------------------------------------------------ 加载
BattleRef.load_scripts
BattleRef.patch_nilclass
BattleRef.patch_runtime(strict)
if save_path
  BattleRef.load_save(save_path, map_override)
else
  BattleRef.load_world(world_path, map_override)
end
BattleRef.apply_var_overrides(var_overrides)

if ENV['DSH_V284']
  $game_variables[284] = ENV['DSH_V284'].to_i
  $stderr.puts("V284 set to #{$game_variables[284].inspect}")
end
if ENV['DSH_SW69']
  $game_switches[69] = (ENV['DSH_SW69'] == '1')
  $stderr.puts("SW69 set to #{$game_switches[69].inspect}")
end


if ENV['DSH_V183']
  $game_variables[183] = ENV['DSH_V183'].split(',').map(&:to_i)
  $stderr.puts("V183 set to #{$game_variables[183].inspect}")
end


#------------------------------------------------------------------ 角色属性
if actor_attrs_mode
  # 给了 --equips 就先换上再看（不还原：算完就退出）
  if single && single[:equips]
    begin
      arr = single[:equips].to_s.split(',').map { |x| x.to_i }
      arr = arr.reject { |v| v < 0 || v > 3000 }
      a0 = $game_actors[1]
      BattleRef.equip_apply(a0, arr) if a0 && !arr.empty?
    rescue StandardError => e
      $stderr.puts("[warn] 应用 --equips 失败: #{e.class}: #{e.message}")
    end
  end
  aa = BattleRef.actor_attrs
  if aa.nil?
    $stderr.puts('[warn] 取不到 $game_actors 里的角色')
    exit 3
  end
  text = BattleRef.json_encode(aa) + "\n"
  if out_path
    File.binwrite(out_path, text)
    $stderr.puts("wrote #{out_path} (1 行)")
  else
    STDOUT.write(text)
  end
  exit 0
end

#------------------------------------------------------------------ 计算
# 注意：calc_server2 的 process_request 在每条请求前会尝试
# `$game_actors[1] = Marshal.load(pristine)`，但 Game_Actors 没有 []=，
# 异常被 begin/rescue 吞掉 —— 也就是说同一个 actor 对象会被原地复用。
# 为了 --repeat 真的能验证「无随机」，每轮都重新加载输入恢复初始状态。
reload_input = lambda do
  if save_path
    BattleRef.load_save(save_path, map_override)
  else
    BattleRef.load_world(world_path, map_override)
  end
  BattleRef.apply_var_overrides(var_overrides)
end

runs = []
repeat.times do |run|
  reload_input.call if run > 0
  rows = []
  requests.each do |ln|
    parsed = BattleRef.parse_line(ln)
    if parsed.nil?
      $stderr.puts("[warn] 跳过非法行: #{ln[0, 80]}")
      next
    end
    rows << if trace_attrs && !trace_attrs.empty?
              BattleRef.trace_one(parsed[0], parsed[1], parsed[2], trace_attrs)
            else
              BattleRef.calc_one(parsed[0], parsed[1], parsed[2], attrs_mode)
            end
  end
  runs << rows
  BattleRef.log("run #{run + 1}/#{repeat}: #{rows.size} 条")
end

if repeat > 1
  base = runs[0]
  unstable = []
  runs.each_with_index do |rows, i|
    next if i == 0
    rows.each_with_index do |row, j|
      b = base[j]
      next if b.nil?
      if attrs_mode
        unstable << [j, 'attrs', b, row] if BattleRef.json_encode(b) != BattleRef.json_encode(row)
      else
        %w[damage spcost nowin havedamage hprate].each do |k|
          unstable << [j, k, b[k], row[k]] if b[k] != row[k]
        end
      end
    end
  end
  if unstable.empty?
    $stderr.puts("[repeat] #{repeat} 遍结果完全一致（无随机）")
  else
    $stderr.puts("[repeat] 发现 #{unstable.size} 处不一致：")
    unstable.first(20).each { |u| $stderr.puts("  row#{u[0]} #{u[1]}: #{u[2].inspect} vs #{u[3].inspect}") }
  end
end

#------------------------------------------------------------------ 输出
lines =
  if trace_attrs && !trace_attrs.empty?
    runs[0].map { |row| row['_trace_text'].to_s }
  elsif attrs_mode
    runs[0].map { |row| BattleRef.json_encode(row) }
  else
    runs[0].map do |row|
      out = {
        'eid' => row['eid'],
        'evid' => row['evid'],
        'equips' => row['equips'],
        'damage' => row['damage'],
        'spcost' => row['spcost'],
        'nowin' => row['nowin'],
        'havedamage' => row['havedamage'],
        'hprate' => row['hprate']
      }
      if extra
        out['turncount'] = row['_turncount']
        out['ea'] = row['_ea']
        out['ed'] = row['_ed']
        out['oldmshield'] = row['oldmshield']
        out['mshield'] = row['mshield']
        out['mmagicdef'] = row['mmagicdef']
        out['est87'] = row['_est87']
        out['oldeshield'] = row['_oldeshield']
        out['eshield'] = row['_eshield']
        out['eatimes'] = row['_eatimes']
        out['etd'] = row['_etd']
        out['mtd'] = row['_mtd']
        out['supskill'] = $supskill
      end
      out['error'] = row['_error'] if row['_error']
      BattleRef.json_encode(out)
    end
  end

text = lines.join("\n")
text << "\n" unless text.empty?

if out_path
  File.binwrite(out_path, text)
  $stderr.puts("wrote #{out_path} (#{lines.size} 行)")
else
  STDOUT.write(text)
end

errors = runs[0].count { |r| r['_error'] }
$stderr.puts("[warn] #{errors} 条计算抛出异常") if errors > 0
exit(errors > 0 ? 3 : 0)
