# 多设备部署与数据回传

目标：在另一台 Windows 电脑上也能用面板/计算器，并把数据打包回传。

## 需要准备

```
1. 游戏目录（含 Game.exe、Data 文件夹）
2. mota\panel 文件夹（本目录）
3. Python 3.8+（安装时勾选 tcl/tk，面板窗口需要）
```

## 新设备部署（3 步）

```
1. 把游戏目录和 mota\panel 一起拷到新电脑（路径随意）
2. 打开命令行，进入 panel 目录：
      python setup_device.py "D:\Games\MagicTower"
   （参数是游戏目录）
3. 双击游戏目录下生成的「启动面板.bat」
```

setup_device 会自动：
```
· 写 panel/config.json（游戏/IO/计算目录）
· 注入 Data/Scripts.rxdata（自动备份）
· 重建 helper/calc 计算实例
· 生成启动脚本
```

## 数据回传（手动打包）

```
python export_data.py           # 常规包（约 0.2 MB）
python export_data.py --full    # 含缓存数据库/训练集（约 20 MB）
```

输出在用户目录：`mota-data-<设备名>-<时间>.zip`

包内容：
```
io/calc_cache.txt        伤害缓存（真源）
io/dsh_gear.txt          最近推荐
io/phase_times.json      阶段耗时
io/calc_log.txt          计算日志（尾部）
panel/out/*.json         装备池/流派/公式配置
panel/config.json        路径配置
health.txt               健康检查
```

把 zip 发回来即可；我解压后能直接读，不需要实时连接。

## 注意事项

```
· 注入/重建计算实例时游戏必须关闭
· 每台设备的 config.json 各自独立，不要互相同步
· 面板的「最优」依赖计算实例，和游戏窗口是分开的
```

## 纯游戏回传（不改代码）

只要面板在跑，数据就写在本机，和改不改代码无关：

```
玩 → 双击游戏目录下「导出数据.bat」
  → 生成 mota-export\mota-data-<设备名>-<时间>.zip
  → 把 zip 发回来即可
```

也可以手动指定输出目录：

```
python export_data.py --to "D:\U盘\mota"
```

## 我这边怎么用

```
解压 zip → 读 io/calc_cache.txt、io/dsh_gear.txt、panel/out/*.json
  → 合并进当前工作区的缓存/统计
  → 不需要新设备联网，也不需要 DSH
```
