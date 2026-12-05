# 永不复苏 2.0 路线规划工具

一条命令重建全部数据并产出第一章路线：

```
python run_all.py
```

## 依赖

- Python 3.12（自带 json/zlib）
- pip install rubymarshal（用于读取存档的 Party/Actors 块）
- 游戏安装在 `C:\Users\wsc\Desktop\永不复苏2.0正式版`

## 产物

| 文件 | 内容 |
|---|---|
| `out/maps/*.json` | 634 张地图（图块、事件、条件） |
| `out/database.json` | 怪物 / 物品 / 武器 / 防具 / 技能 / 状态 |
| `out/priorities.json` | 图块通行性（priority） |
| `out/scripts/*.rb` | 184 个 RGSS 脚本（已解压，可搜索） |
| `out/gates.json` | 1992 条传送边 + 剧情开关 + 开关来源 |
| `out/shops.json` | 9 个商店的商品与价格 |
| `out/recipes.json` | 112 条合成配方 |
| `out/acquisition.json` | 宝箱/奖励的获取点 |
| `out/chapter1_detail.md` | 第一章逐格方向键路线 |
| `out/chapter1_plan.md` | 第一章汇总（步数/击杀/属性） |

## 模块

| 脚本 | 职责 |
|---|---|
| `rmarshal.py` | Ruby Marshal 4.8 读取（含 Table/Color、对象引用表） |
| `extract.py` | 地图与数据库导出 |
| `scripts.py` | 脚本导出（zlib 解压） |
| `gates.py` | 剧情门图（121 开关 / 201 传送） |
| `story.py` | 章节解锁链（迭代求解） |
| `shop.py` / `craft.py` / `avail.py` | 商店、合成、可得性 |
| `slots.py` | 装备格（变量 159，2→6 格） |
| `equip.py` / `advisor.py` | 词条解析与换装优化 |
| `rules.py` | 伤害模型（实测优先 + 公式兜底） |
| `plan.py` / `plan_chapter.py` | 单图 / 章节路线规划 |

## 常用命令

`ash
python run_all.py                       # 重建数据 + 第一章路线
python plan_from_save.py                # 按最新存档规划当前地图
python advisor.py <怪id> <章节> <等级> <金币> [--vampire=0.3] [--regen=2]
python battle.py                        # 查看吸血/每回合回复的战斗模型
`

## 已知限制

- 存档的 Party/Actors 两块编码未解（`i fe 19 fc` 变体），金币/装备需从画面读
- 技能参数写在技能名里（`寒霜攻击:a:1`），尚未接入战斗模型
- 装备流派、全价出售 ROI、唯一装备只做了记录，未进优化
- 伤害公式对软泥怪/荷依米战士偏差大，用实测表覆盖
