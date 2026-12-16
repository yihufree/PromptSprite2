# PromptSprite 下一阶段施工计划报告（V2）

- 日期：2026-09-13（V1 同日修订）
- 版本：V2（规划稿，**不含任何代码改动**；V1 保留不覆盖）
- 依据：2026-09-13 与用户的全部讨论（详见 `20260913_PromptSprite_15_开发工作记录.md` 第 ①~⑩ 条）
- 适用项目：`d:\YifreeProject\Project_dev\10_Prompt‌Sprite\99_20260911_PromptSprite_99_edit`（当前 APP_VERSION = 1.9.0）
- V1 报告：[20260913_PromptSprite_下一阶段施工计划报告_v1.md](file:///d:/YifreeProject/Project_dev/10_Prompt‌Sprite/99_20260911_PromptSprite_99_edit/docs/20260913_PromptSprite_下一阶段施工计划报告_v1.md)

## 本版（V2）修订要点

1. **标签入口与"标签页面"布局定案**（新增第 6.2 节专章）：
   - 工具栏"⭐ 常用"右侧新增"🏷 标签"命令按钮（打开/关闭标签页面）；
   - 详情区左下在"🗂 打开/关闭四级目录"与"💬 打开/关闭浮动提示"**中间**新增"🏷 打开/关闭标签页面"快捷按钮（无文字标签 + 悬浮提示），**紫/橙两态**；
   - 切换到标签页面时**自动关闭四级目录**，由原四级目录区域（左侧四列）**改为标签页面区域**（设置 + 标签列表），选中标签后在条目区显示相关条目，点名称看详情；
   - 标签页面与四级目录**互斥**（打开一个即关闭另一个）。
2. **条目卡片标签 chips 默认不显示**（改为可选设置，默认关），理由见第 6.2 节。
3. 第 3 期列表框：确认"**先序列型、后补两类**"。
4. 复制"分类子树"时**标签一并复制**。
5. 第 4 期向导**同时把 `json_io` 扩为四层**。
6. 补充"新增工具栏按钮对窗口最小宽度的连带影响"。

---

## 一、背景与目标

本轮规划解决四件事：

1. **详情区"板块（字段）"可编辑**：现 10 个区块固定不可增删改，用户希望可增/改/删/改名，并支持"类型"（文本/图像/链接/列表框/数字/日期/标签/附件/音频等），使内容组织自由。
2. **第⑦项"代表高清配图"支持多图**，并修复"新建条目态看不到选择/移除图片"的问题。
3. **"网上资源结构化"做成功能**：内置向导，把网上资源按用户指定的层级映射结构化，存为数据文件并可导入。
4. **新增"标签"功能**：为条目打标签，并支持按标签聚合、浏览、查询条目（含专属"标签页面"）。

设计约束（用户明确）：风险最小、向前兼容（现 1~10 区块不可删除、可改名）；一处一测、逐项验证；尽量不新增依赖。

---

## 二、现状取证摘要（只读静态分析结论）

**数据规模（`data/prompts.db`）**：entries 2556、categories 173（一级 81 + 二级 92）、domains 10、projects 4；条目仅挂一级/二级；`image_path` 全库为空；第⑩项"图像获取方案"2552/2556 条为图片 URL。

**详情区字段**（`app/ui/main_window.py`）：`_FIELDS`（56–66）为硬编码常量（仅 ②~⑩）；`_FIELD_STYLE`（89–100）；`_INFO_GROUP_KEYS`（132）。"感知字段列表"约 14 处。

**图片**：`entries.image_path TEXT` 单值（`database.py` 90）；`set_entry_image`（1497）；命名 `data/images/entry_{id}.{ext}`；`_build_image_area`（2386）唯一调用点在浏览详情折叠组（2274），新增表单从不构建；`_pick_image`(2956)/`_remove_image`(2987)/`_render_image_preview`(2934) 均有 `_detail_entry_id is None` 短路。

**导入/解析**：`json_io` v4 全结构（但分类父级仅两级、条目仅取 path[0]/path[1]）；`md_parser` 两级仅导入；`excel_io` 导出丢三级以下；`html_export` 仅导出。无联网抓取代码；历史结构化脚本在 `%TEMP%` 已丢失、不可复现。

**既有偏差**：`self._detail_hidden` 从未被赋值、`_ADD_FOLD_KEYS` 无引用 → 详情显示模式设置**当前无实际效果**。

**界面锚点（V2 新增取证，用于标签页面设计）**：
- 工具栏 `bar`（`_build_toolbar`，344 行起）网格列：0 标题 / 1 🔒 锁定 / 2 🗂 目录隐藏 / 3 📂 无类条目 / 4 **⭐ 常用** / 5 ✚ 新建 / 6 ⇩ 导入 / 7 ⇧ 导出 / 8 ⚙ 设置 / 9 搜索框（`grid_columnconfigure(9, weight=1, minsize=171)`）。
- 详情区底部 `detail_foot`（580 行）左侧 pack 顺序：🗂 `dir_toggle_btn`（**绿/黄**两态，`_apply_dir_toggle_style` 997）→ 💬 `tip_toggle_btn`（**蓝/灰**两态，`_apply_tip_toggle_style` 1033）。
- 左侧四列 `_nav_cols = [project_frame, l0_frame, l1_frame, l2_frame]`（457–470），列宽 `_NAV_COL_WIDTHS = (112,112,168,168)`（合计 560px）；显隐唯一入口 `apply_nav_visibility(hidden_count)`（985 起，用 `grid_remove` 隐藏前缀列）。
- 条目区 `entry_frame`（col 4，宽 224）与详情区 `detail_root`（col 5，weight=1）。
- 视图机制：`self._view = (kind, ref)`，kind ∈ project/domain/cat/uncat/**fav**/search（228、1341、1400）；`_render_entries(entries, title)`（1443）；`db.list_favorites()`（1187）为"跨分类聚合视图"的现成先例。

**打包**：单 EXE（onefile + windowed），`build.py` 第 4 步内嵌 `data/prompts.db` → `builtin_prompts.db`；当前产物 22.88 MB（内嵌库 7.25 MB）。

---

## 三、总体设计原则

1. **混合模式（路线乙）**：保留 `entries` 现有 10 列为"系统字段"，自定义字段走独立表；存量零迁移，既有导入导出/搜索/判重不变。
2. **结构一次定义到位**：字段类型、列表框数据源判别结构、标签命名空间一次设计完整。
3. **单点收口**：字段读写层、图片仓储层、标签读写层统一供详情/导出/复制/回收站/备份消费。
4. **复用既有机制**：标签浏览复用"收藏视图"（`_view`）机制；标签页面复用"四级目录显隐"（`apply_nav_visibility`）机制，最大限度降低改动面与风险。
5. **标准库优先**：新增第三方依赖 = 0。
6. **兼容优先**：DB 迁移幂等；JSON 升版但旧包必须可导入。

---

## 四、数据模型变更总览（schema v3 → v4）

> 全部为"新增表"，不改动 `entries` 既有列；迁移幂等、可重复执行。

### 4.1 第 1 期新增

```sql
-- 字段定义（元数据）
CREATE TABLE IF NOT EXISTS field_defs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    field_key     TEXT NOT NULL UNIQUE,   -- 内置用既有键（intro/...）；自定义用 custom_xxx
    display_name  TEXT NOT NULL,          -- 可改名（改名不影响兼容）
    field_type    TEXT NOT NULL,          -- text/textarea/link/image/list/number/date/bool/tag/file/audio
    is_builtin    INTEGER DEFAULT 0,      -- 1=内置 10 项，不可删除
    sort_order    INTEGER DEFAULT 0,
    config_json   TEXT DEFAULT '',        -- 默认值/必填/校验/单位/格式/列表框 DataSource
    archived      INTEGER DEFAULT 0,      -- 仅非内置项可归档
    created_at    TEXT, updated_at TEXT
);

-- 自定义字段取值（键值对；内置字段不写入本表）
CREATE TABLE IF NOT EXISTS entry_field_values (
    entry_id   INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    field_key  TEXT NOT NULL,
    value_text TEXT DEFAULT '',
    value_json TEXT DEFAULT '',
    updated_at TEXT,
    PRIMARY KEY (entry_id, field_key)
);
CREATE INDEX IF NOT EXISTS idx_efv_key ON entry_field_values(field_key, entry_id);

-- 列表框"关联型"取值（本期 sequence 型亦写入，统一结构便于后期扩展）
CREATE TABLE IF NOT EXISTS entry_ref_links (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id   INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    field_key  TEXT NOT NULL,
    ref_type   TEXT NOT NULL,            -- static/category/entry/project/domain
    ref_id     TEXT DEFAULT '',
    label      TEXT DEFAULT '',
    label_snapshot TEXT DEFAULT '',
    sort_order INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_erl_entry ON entry_ref_links(entry_id, field_key);

-- 标签（命名空间区分"全局标签"与"字段级标签"）
CREATE TABLE IF NOT EXISTS tags (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    namespace  TEXT NOT NULL DEFAULT '__global__',
    name       TEXT NOT NULL,
    color      TEXT DEFAULT '',
    created_at TEXT, updated_at TEXT,
    UNIQUE(namespace, name)
);

-- 条目↔标签（多对多）
CREATE TABLE IF NOT EXISTS entry_tags (
    entry_id   INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    tag_id     INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    created_at TEXT,
    PRIMARY KEY (entry_id, tag_id)
);
CREATE INDEX IF NOT EXISTS idx_entry_tags_tag ON entry_tags(tag_id, entry_id);
```

### 4.2 第 2 期新增

```sql
CREATE TABLE IF NOT EXISTS entry_images (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id   INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    kind       TEXT NOT NULL DEFAULT 'local',  -- local | url
    path       TEXT DEFAULT '',                -- images/entry_{id}_{n}.{ext}
    source_url TEXT DEFAULT '',                -- 原始外链（local 时保留以备追溯）
    is_primary INTEGER DEFAULT 0,              -- 封面（与 entries.image_path 一致）
    sort_order INTEGER DEFAULT 0,
    caption    TEXT DEFAULT '',
    created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_entry_images_entry ON entry_images(entry_id, sort_order);
```

### 4.3 meta

- `schema_version` `"3"` → `"4"`；`_migrate_v3_to_v4` 幂等（仅建表 + 预置 `field_defs`，不搬动既有数据）。

---

## 五、字段类型体系（第 1 期实施范围）

原则：**类型 = 渲染控件 + 输入校验 + 导出/导入表示**。

| 类型 | 渲染 | 校验 | 导出表示 |
|---|---|---|---|
| `text` | 单行输入 | 长度 | 纯文本 |
| `textarea` | 多行文本框（现有⑧⑨⑩） | — | 纯文本 |
| `link` | 文本框 + "打开"（现有⑩） | http(s) 前缀 | URL |
| `image` | 图片预览 + 选择/移除（第 2 期扩多图） | 文件存在 | 路径 / URL |
| `list` | 下拉/多选（本期仅"序列型"） | 取值在候选内 | 文本（多选 JSON） |
| `number` | 数字输入 | 数值/精度/单位 | 数值串 |
| `date` | 文本 + 格式校验 | `YYYY-MM-DD` | 文本 |
| `bool` | 勾选框 | — | `"1"/"0"` |
| `tag` | 标签输入（补全，命名空间=该字段） | — | 名称列表 |
| `file` | 选择文件 + 打开 | 文件存在 | 路径 |
| `audio` | 选择音频 + 试听/打开 | 文件存在 | 路径 |

**`audio` 实施说明**（第 1 期纳入，难度低、零依赖）：存 `data/audio/entry_{id}.{ext}`；WAV 用标准库 `winsound.PlaySound(..., SND_FILENAME|SND_ASYNC)` 内置试听，非 WAV 用标准库 `os.startfile(path)` 交系统默认程序；与 `image`/`file` 共用"文件类字段"组件。

**暂不实现**：`rating`/`color`，`table` 子字段（远期谨慎）。

---

## 六、标签功能专章

### 6.1 设计定位

标签为**跨分类的第一类能力**（与"收藏"同级），并以命名空间兼容"字段级标签"：
- 全局标签：`tags.namespace='__global__'`，条目级多标签，用于全局聚合浏览；
- 字段级标签：`tags.namespace=<field_key>`，即 `tag` 类型字段自带的独立维度。

数据模型见 4.1（`tags` + `entry_tags`，多对多，反查索引 `idx_entry_tags_tag`）。

### 6.2 标签入口与"标签页面"布局（V2 定案）

**（1）工具栏"🏷 标签"命令按钮**：位于 **"⭐ 常用"右侧**（现 toolbar 第 4 列与第 5 列"✚ 新建"之间）。
- 实现：在 `_build_toolbar` 中把新按钮插入为 column 5，将原"✚ 新建/⇩ 导入/⇧ 导出/⚙ 设置/搜索框"顺移至 6/7/8/9/10，并把 `bar.grid_columnconfigure(9, …)` 改为列 10；建议文案"🏷 标签"、宽度约 68px。
- 作用：打开/关闭"标签页面"（与下述快捷按钮同一动作）。
- **连带影响（必须同步）**：工具栏多一个按钮后整条工具栏所需最小宽度增加约 76px，需重新复核并相应上调 `_BASE_MIN_WIDTH`（1420）与 `_MIN_WIDTH_FLOOR`（1028），否则窗口缩小时"导入/导出/设置/搜索框"会被挤出可视区（V1 取证：原工具栏完整显示约需 1012px）。

**（2）详情区左下"🏷 打开/关闭标签页面"快捷按钮**：位置在 **"🗂 打开/关闭四级目录"与"💬 打开/关闭浮动提示"之间**。
- 实现：在 `_build_body` 的 `detail_foot` 中，**先 pack 🗂 → 再 pack 🏷 → 最后 pack 💬**（均为 `side="left"`，按调用顺序自左向右排列）；新按钮无文字标签、宽高 32×32、字号 15，并用现有 `_FieldTooltip` 挂"打开/关闭标签页面"提示（与 🗂/💬 一致）。
- **两态配色（紫 / 橙）**：`_TAG_OPEN_BG = "#7A4FBF"`（标签页面打开＝紫）、`_TAG_CLOSED_BG = "#E08A00"`（关闭＝橙），各配 hover 深色；新增 `_apply_tag_toggle_style()` 与 🗂 的 `_apply_dir_toggle_style()` 同构。

**（3）标签页面本身：复用"四级目录显隐"机制（可行，且难度低）**
- **可行性结论：可行**。现左侧四列的显隐由唯一入口 `apply_nav_visibility(hidden_count)` 用 `grid_remove` 控制；把四列隐藏后其在 `body` 中占据的"左侧区域"正好空出，可让新容器占用同一空间。
- 实现要点：
  - 新增 `self.tag_frame = ctk.CTkFrame(body, width=sum(_NAV_COL_WIDTHS)=560)`，置于 `body` 第 0 行、**column=0、columnspan=4**、`sticky="nsew"`，初始 `grid_remove()`；
  - 打开标签页面：`apply_nav_visibility(len(_nav_cols))`（等价"全部隐藏四级目录"）→ `tag_frame.grid(...)` 显示；关闭：`tag_frame.grid_remove()` → 按用户上次状态恢复目录（建议恢复为"显示"）；
  - **互斥规则**：标签页面与四级目录互斥——打开标签页面即关闭目录，点 🗂"目录显示"即关闭标签页面；两个按钮的配色状态随互斥关系同步刷新；
  - 复用点：条目区（col 4，224px）与详情区（col 5）**位置与宽度完全不变**，只有最左 560px 的区域在"四级目录 / 标签页面"之间切换——与用户"基本和原设置相同、减小难度"的设想一致。
- **标签页面内容（左起 560px 区域内）**：
  1. **顶部设置区**：标签搜索框、排序方式（名称/计数）、"新建标签"按钮；
  2. **标签列表（含计数）**：每个标签显示 `名称 + 条目数`，支持多选；配"且 / 或"逻辑切换（多标签组合过滤）；
  3. **管理操作**：重命名 / 合并（A→B）/ 删除 / 清理未使用（选中标签后可用）；
  4. **联动行为**：选中标签（或组合）→ 立刻以 `self._view = ("tag", …)` 刷新条目区；条目区列出**所有带该标签的条目（跨分类）**；点击任一条目名称 → 详情区显示该条目详情（完全复用现有详情渲染）。
- **数据库侧**：新增 `list_entries_by_tag(tag_ids, mode)`（mode = and/or）与 `list_tags_with_counts()`；`_restore_view` 增加 `tag` 分支；`_render_entries` 复用不变。

**（4）条目卡片是否显示标签 chips —— 定案：默认不显示**
- 理由：① 条目区仅 224px 宽，卡片再挂 chips 会明显拥挤、影响"条目名"可读性（正是你担心的点）；② 标签页面已提供专门的浏览/聚合入口，"卡片上必须露标签"的必要性下降；③ "收藏"视图等既有观感不必被打乱。
- 折中方案：**新增设置项"在条目处显示标签（默认关）"**，仅当用户主动开启时才在卡片/列表名称下渲染小号 chips；开启后自动适当加宽条目区或截断显示。悬浮"条目名称一览"浮层的标签显示同样受该开关控制。

### 6.3 打标签（How to tag）

1. 详情区新增固定"🏷 标签"区块：已选标签以彩色 chip 展示（可 ×移除）；输入框**自动补全既有标签**、回车可**新建**；保存跟随现有 `_save_detail` 流程。新建条目态同样可打标签（内存暂存，落库后写 `entry_tags`）。
2. 标签治理：重命名 / 合并 / 删除 / 清理未使用（存 id，改名与合并对既有条目自动生效）。
3. 导入导出：JSON v5 条目载荷增加 `tags` 与自定义字段值；Excel 追加可选"标签"列；第 4 期向导可把源的"标签/关键词列"直接映射为标签（**结构化即打标**）。

### 6.4 必须一并处理的联动（否则丢数据）

| 模块 | 需处理 |
|---|---|
| 复制条目副本 `copy_entry_to` | 复制 `entry_tags` + 自定义字段值 |
| 复制分类子树 `_copy_subtree_tx` | **标签一并复制**（V2 确认：复制条目↔标签关联，标签本体按命名空间复用） |
| 回收站 `trash_entry`/`restore_from_trash` | 快照 `payload` 含标签与自定义字段值；恢复时还原 |
| 每日变更包 `incremental_backup`/`json_io` | 载荷增加标签与自定义字段值；删除同步覆盖标签 |
| 数据比对 `compare_dialog` | 增加标签差异（可选） |
| 全局搜索 | 匹配标签名与自定义字段值 |
| Excel/HTML 导出 | 增加标签列/展示 |

### 6.5 成本 / 收益 / 风险

- **收益（高）**：跨分类聚合与发现、按主题关联、专属标签页面便于管理。
- **成本（中）**：2 张新表 + 详情区标签块 + 标签页面（含工具栏/快捷按钮/互斥逻辑）+ 标签管理 + 上述 7 处联动 + 导入导出扩展。
- **风险（中）**：联动遗漏导致标签丢失（→ 标签读写层收口 + 回归）；标签泛滥（→ 合并/清理）；标签页面与目录显隐的互斥状态错乱（→ 统一由 `apply_nav_visibility` 与 `_apply_*_style` 两处收口，做状态组合测试）。
- **建议**：作为**第 1 期第三个独立子步骤**实施（先"全局标签 + 标签页面 + 按标签浏览"，字段级标签随 `tag` 类型字段一并提供）。

---

## 七、分期施工计划

> 顺序：**第 1 期（地基）→ 第 2 期（图片）→ 第 3 期（列表框扩展）→ 第 4 期（T1 向导）**；每期内部按独立子步骤推进，**每步完成单独自测/冒烟通过再进下一步**。

### 第 1 期：字段元数据地基 + 标签 + 详情显示模式修复

**子步骤 1-A：字段元数据与搜索**
- 新增 `field_defs` + `entry_field_values` + `entry_ref_links`；schema v3→v4 幂等迁移；内置 10 项 `is_builtin=1`（可改名、不可删）。
- 新增统一读取层 `get_entry_fields(entry_id)`（系统 10 项 + 自定义项合并）。
- 详情区渲染**元数据驱动**（按 `field_defs` 的类型/排序/显示名），内置字段保持既有观感与配色路径。
- 新增"字段管理"对话框：自定义字段增/改/删/改名/排序/类型；内置项只允许改名与排序。
- 全局搜索纳入 `entry_field_values.value_text` 与标签名；**自定义字段不纳入 `content_key`**。
- 涉及：`database.py`、`models.py`、`main_window.py`、`settings_dialog.py`(+字段管理对话框)、`quick_add.py`、`compare_dialog.py`、`parser/*`、`incremental_backup.py`。
- 验收：迁移后旧库数据完整；字段增删改生效；搜索命中自定义字段；既有 10 字段行为不变；自测全绿。

**子步骤 1-B：详情显示模式修复**
- "元数据驱动 + 会话覆盖"：`full`=②~⑦ 全含默认展开；`compact`=只留 ②；`auto`=按根目录取；头部"⏵ 显示全部字段/⏸ 精简显示"＝会话内临时覆盖。
- 由 `_detail_hidden` 真正承载；校正 `DETAIL_FULL_FIELDS_DOMAINS`（移除已不存在的"视觉风格分类"）；折叠组统计与"另有 N 项已隐藏"提示联动。
- 验收：切换设置后字段显隐**可见**变化；三模式与根目录策略正确；头部按钮临时覆盖与回退正常。

**子步骤 1-C：标签系统（含标签页面）**
- `tags` + `entry_tags` + 标签读写层；详情区"🏷 标签"区块（补全/新建/移除）；新建态打标签。
- **界面**：工具栏"🏷 标签"按钮（插入"⭐ 常用"右侧，顺移后续列并复核最小宽度）；`detail_foot` 在 🗂 与 💬 之间插入"🏷"快捷按钮（紫/橙两态）；`tag_frame`（columnspan=4、宽 560、初始隐藏）承载标签页面；与四级目录**互斥**，共用 `apply_nav_visibility` 收口。
- **浏览**：`_view=("tag", ids)` + `list_entries_by_tag(tag_ids, and/or)` + `list_tags_with_counts()`；标签列表（含计数、多选、且/或）；选中即刷新条目区，点名称进详情。
- **治理**：重命名/合并/删除/清理未使用；设置项"在条目处显示标签（默认关）"控制 chips。
- **联动**：6.4 清单全部处理（含**复制子树一并复制标签**）。
- 验收：打标签、标签页面切换、按标签浏览、多标签过滤、`#标签` 搜索均正确；标签页面与四级目录互斥且状态色同步；复制/还原/子树复制/导出/变更包中标签不丢。

### 第 2 期：图片（封面 + 图集）

- 新增 `entry_images`；封面与 `entries.image_path` 保持一致（主图）。
- 详情区 ⑦ 改为"封面 + 图集"：本地文件与 URL 外链双源；新增"**下载到本地**"（`urllib.request`，失败即保持外链并保留 `source_url`）。
- **新建条目态（做法 B）**：内存记录所选源文件路径，保存成功后复制为 `entry_{id}_{n}.{ext}` 并落库；放弃不产生文件。
- 浏览态：给图片按钮保存控件引用，**真正置灰**。
- 联动：复制/回收站/彻底删除/变更包/JSON·Excel·HTML 导出（多图循环、base64 内嵌）。
- 验收：单图→多图不丢数据；新建态可选图并成功落库；外链可下载转本地；浏览态按钮置灰；无孤儿文件。

### 第 3 期：列表框数据源扩展

- **确认**：仍按"**先序列型、后补两类**"推进；本期补 `tree_level`（项目类别/根目录/一级/二级；整棵子树或指定节点）与 `entries`（全部/某分类下）两个分支（判别字段与公共能力在前置步骤已就绪，无需改表）。
- 失联引用显示"该项已经被删除（原：<快照名>）"，可移除或重新指定；删除目录/条目时提示被引用情况。
- 验收：三类数据源均可选择并保存；被引用对象删除后显示占位而非报错/丢项。

### 第 4 期：T1 离线"网上资源结构化"向导

- 新增**通用层级导入器**（四层：项目类别/根目录/一级/二级），直接调用 `add_project/ensure_project/add_domain/link_domain_category/add_category/add_entries_batch`。
- **确认**：本期**同时把 `json_io` 的父子解析与条目 `path` 深度扩到四层**，确保"保存的数据文件"与"导入"两侧完全对称。
- 向导流程：源（粘贴文本 / 本地 MD·HTML 表格·CSV）→ **层级映射** → **字段映射**（源字段 ↔ 内置字段/自定义字段/标签）→ 树预览 + 新增/判重统计 → 出口（保存为数据文件 / 直接导入）。
- 复用：进度条、导入前快照、`content_key` 判重。
- T2 联网抓取（`urllib` + 标准库 `html.parser`）留待下一阶段。
- 验收：四层资源可结构化并正确入库；保存 v5 文件可再导入；判重/快照/进度正常；层级错配可一键回滚。

---

## 八、兼容性、迁移与格式版本

- **数据库**：新增表 + `schema_version` 3→4；迁移幂等；不动 `entries` 既有列。
- **JSON**：v4→v5，新增 `field_defs`、条目载荷 `custom_fields` 与 `tags`、`entry_images`；**必须兼容读取 v2/v3/v4 旧包**。
- **变更包**：载荷升 v5，删除同步覆盖标签/自定义字段；旧变更包仍可读。
- **Excel**：既有 14 列不变，追加可选列（自定义字段/标签），导入按表头名匹配、缺列按空。
- **HTML**：导出可展示标签（可选）。
- **打包**：流程与 spec 不变（新增表随主库内嵌）。
- **回滚**：每期开工前做数据库快照；格式升版前保留旧版导出能力。

---

## 九、风险登记与缓解

| # | 风险 | 等级 | 缓解 |
|---|---|---|---|
| 1 | 复制/移动/还原/变更包**漏带**自定义字段、标签、多图 | 高 | 统一读写层收口；逐模块回归用例；快照 |
| 2 | 元数据驱动渲染改动大，影响既有 10 字段观感/行为 | 中 | 内置字段保持既有渲染与配色；先只读渲染，再开自定义字段增删 |
| 3 | 详情显示模式修复与折叠组/头部按钮交互冲突 | 中 | 统一由 `_detail_hidden` 承载 + 会话覆盖；单独子步骤验证 |
| 4 | **标签页面与四级目录互斥状态错乱** | 中 | 显隐唯一入口 `apply_nav_visibility` + 两个 `_apply_*_style` 收口；做"打开/关闭 × 目录显/隐"组合测试 |
| 5 | **新增工具栏按钮挤压既有按钮/搜索框** | 中 | 复核并上调 `_BASE_MIN_WIDTH`/`_MIN_WIDTH_FLOOR`；工具栏最小宽度回归（缩到最窄不裁切） |
| 6 | 标签泛滥、近义重复 | 中 | 自动补全 + 重命名/合并/清理未使用 |
| 7 | 图片孤儿文件 / 备份体积 | 中 | 图片仓储层收口 + 孤儿清理；图片不随变更包携带 |
| 8 | 导入导出格式升版致旧包/旧版不兼容 | 中 | 版本号 + 兼容读取；升版前快照与导入演练 |
| 9 | T1 层级映射配错污染分类树 | 中 | 树预览 + 判重统计 + 导入前快照 + 一键回滚 |
| 10 | 搜索性能 | 低 | `entry_field_values`/`entry_tags` 建索引；限定只搜启用字段 |
| 11 | 新增依赖与 EXE 体积 | 低 | 全程标准库；见第十章 |

---

## 十、依赖与 EXE 体积

- **新增第三方依赖：0**（全部标准库）：结构化解析 `json/csv/re/html.parser`；图片下载 `urllib.request`；短音频 `winsound`/`os.startfile`；日期 `datetime`。
- **EXE 体积预估**（当前实测 22.88 MB，含内嵌库 7.25 MB）：改造后（零新增依赖）预计 **≈ 23–24 MB（最多 +1 MB 左右）**；若加 BeautifulSoup+requests 约 24–25 MB（可选、不推荐）；lxml/pygame（+4 / +10 MB 以上）不采用。
- **图集/音频/附件不进入 EXE**（`data\` 从不被 spec 收集）。
- 最终以改造后实际 `python build.py` 输出为准。

---

## 十一、测试与验收

- **数据库自测**：`python -m app.self_test`（同步更新既有断言，如 `schema_version`、`Entry` 构造）。
- **GUI 冒烟/手工清单（每期通用）**：①迁移后计数一致；②字段增/改/删/改名；③打标签 + 标签页面切换 + 按标签浏览 + 多标签且/或 + `#标签`搜索；④**标签页面与四级目录互斥及状态色同步**；⑤工具栏最窄宽度不裁切；⑥多图上传与新建态选图；⑦复制（含子树，标签一并复制）/移动/回收站恢复/彻底删除；⑧JSON·Excel·HTML 导出与旧包导入；⑨变更包生成与导入；⑩备份恢复；⑪设置项（含详情显示模式）生效；⑫打包 EXE 首启建库与自检。
- **发布前**：按《打包发布指南》第 4 章自检；记录 EXE 名称/大小/SHA256。

---

## 十二、未决事项

1. 标签页面内"标签列表"的呈现形式（纯列表 / 标签云 / 列表+计数徽标），建议实施前先出界面小样确认。
2. 标签页面关闭后，四级目录是"恢复为显示"还是"保持关闭"（报告默认：恢复为显示）。
3. "在条目处显示标签"设置项开启后，条目区是否需要自动加宽（默认：不改宽，超长截断 + 悬浮查看）。
4. 标签颜色（chip 配色）是否由用户自定（默认：系统按名称哈希分配柔和色）。
5. 第 4 期向导的"字段映射"是否允许映射到**标签**（默认：允许）。
6. 用户明确确认后进入施工；届时按"一期一子步骤"逐项实施与验证。

---

> 本报告为规划性文档，不含任何代码改动。后续如需修订，请新增 `_v3` 版本，不覆盖本文件与 V1。