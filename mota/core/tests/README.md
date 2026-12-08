# mota/core/tests

跑测试：`python mota/core/tests/test_marshal.py`（没装 pytest 也能跑；装了 pytest 也可以 `python -m pytest mota/core/tests -q`，两种方式用的是同一套 `test_*` 函数）。

## 已知不支持 / 需要知道的点

- `Data/Challenge1~7.rxdata` 文件头是 `1f 8b 08`，是 **gzip 包着的 Marshal `Bitmap`**，不是裸 Marshal；按约定这里显式跳过。`mota.core.adapters.rxdata.read_rxdata()` 会自动 gunzip，所以需要时可以读出这个 Bitmap 对象。
- 真实存档不是“第一段就是 Game_* 集合”，而是两层容器：外层 gzip → 5 段连续 Marshal（`Bitmap / 标题 / 时间 / 校验 / 14 个 zlib 字符串`）→ 解压后才是 `Game_System / Game_Variables / ... / Game_Party`。适配器两种布局都认；`dump_all_chunks()` 会打印外层每段的偏移、大小和类名。
- `dump()` 是本期可选项，只保证 `loads(dump(x))` 能还原本模块解出来的类型；`Proc / IO / Thread / Binding` 这类 Ruby 自己就拒绝 `Marshal.dump` 的对象不在范围内。
- `Bitmap` / `Font` 等未知 userdef 不解析像素或字体，只保留类名和 `raw_bytes`；`U` / `d` 保留 `marshal_value`。
- `d` 类型（T_DATA + `dump_data`）按 `symbol(class) + 一个普通 Marshal 对象` 读取；实测的 Data/Save 文件里没有出现，属于防御性实现。
- Ruby 参考比对（`test_data_matches_ruby_reference` / `test_saves_match_ruby_reference`）依赖「Ruby 能写仓库内路径」：临时文件写到仓库内的 `.tmp/`，因为某些受限环境下 `ruby.exe` 子进程只能写仓库内路径、系统 Temp 不可写。

## 比对覆盖范围

测试里有三层「跟外部数据比对」的验证，覆盖深度不一样：

- `test_all_data_rxdata_load`：把 `Data/*.rxdata`（除 `Challenge1~7`，共 650 个文件）全部 `load()` 一遍，只验证「能解析、不抛异常」，**不比字段值**。
- `test_database_json_matches`：拿 `mota/panel/out/database.json` 比对 `Weapons / Armors / Enemies / Skills / States / Items` 这 6 个文件，但它是**浅比对**——`sanitize_database` 会把嵌套对象折叠成 `{"__cls__": ...}`，所以只比到「对象类型名 + 顶层标量」这一层，Enemies 的 `actions / element_ranks / state_ranks` 这类嵌套结构其实没有逐字段比到。
- `test_data_matches_ruby_reference`：拿便携 Ruby 的 `ruby_ref.rb` 做**逐字段**比对，覆盖同样这 6 个文件（`Weapons.rxdata / Armors.rxdata / Enemies.rxdata / Skills.rxdata / States.rxdata / Items.rxdata`），这才是字段级一致性的真正依据。

一句话：`database.json` 是浅比对（只到折叠层），逐字段一致性由 Ruby 参考比对保证；这 6 个文件之外的其余 Data 文件只验证了「能解析」。
