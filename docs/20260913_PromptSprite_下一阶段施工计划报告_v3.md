# PromptSprite 下一阶段施工计划报告（V3）

- 日期：2026-09-13（V1/V2 同日修订）
- 版本：V3（规划稿，**不含任何代码改动**；V1、V2 保留不覆盖）
- 依据：2026-09-13 与用户的全部讨论（详见 `20260913_PromptSprite_15_开发工作记录.md` 第 ①~⑫ 条）
- 适用项目：`d:\YifreeProject\Project_dev\10_Prompt‌Sprite\99_20260911_PromptSprite_99_edit`（当前 APP_VERSION = 1.9.0）
- 前版：[V1](file:///d:/YifreeProject/Project_dev/10_Prompt‌Sprite/99_20260911_PromptSprite_99_edit/docs/20260913_PromptSprite_下一阶段施工计划报告_v1.md)、[V2](file:///d:/YifreeProject/Project_dev/10_Prompt‌Sprite/99_20260911_PromptSprite_99_edit/docs/20260913_PromptSprite_下一阶段施工计划报告_v2.md)

## 本版（V3）修订要点

1. **标签列表呈现形式定案**：标签页面**同时提供"标签云"与"列表 + 计数徽标"两种呈现**，页内可切换（并记住上次选择）；**实施前先出界面小样供确认**（新增子步骤 1-C-0）。
2. **标签页面关闭后：目录恢复显示**（默认，已确认）。
3. **"在条目处显示标签"设置项开启后，条目区不自动加宽**（超长截断 + 悬浮查看，已确认）。
4. **标签 chip 颜色由系统按名称哈希分配柔和色，不提供用户自定**（已确认）。
5. **第 4 期"字段映射"允许映射到标签**（已确认）。
6. 其余章节沿用 V2（含标签入口/标签页面布局定案、第 3 期先序列型后补两类、复制子树一并复制标签、第 4 期同时把 `json_io` 扩为四层）。

---

## 一、背景与目标

1. **详情区"板块（字段）"可编辑**：现 10 个区块固定，用户希望可增/改/删/改名，并支持类型（文本/图像/链接/列表框/数字/日期/标签/附件/音频等）。
2. **第⑦项"代表高清配图"支持多图**，并修复"新建条目态看不到选择/移除图片"。
3. **"网上资源结构化"做成功能**（内置向导，按用户指定的层级映射结构化 → 存文件/导入）。
4. **新增"标签"功能**：打标签 + 按标签聚合浏览查询 + 专属"标签页面"。

约束：风险最小、向前兼容（现 1~10 区块不可删除、可改名）；一处一测、逐项验证；尽量不新增依赖。

---

## 二、现状取证摘要（只读静态分析结论）

**数据规模（`data/prompts.db`）**：entries 2556、categories 173（一级 81 + 二级 92）、domains 10、projects 4；条目仅挂一级/二级；`image_path` 全库为空；第⑩项 2552/2556 条为图片 URL。

**详情区字段**（`app/ui/main_window.py`）：`_FIELDS`（56–66）硬编码（仅 ②~⑩）；`_FIELD_STYLE`（89–100）；`_INFO_GROUP_KEYS`（132）；"感知字段列表"约 14 处。

**图片**：`entries.image_path TEXT` 单值（`database.py` 90）；`set_entry_image`（1497）；`data/images/entry_{id}.{ext}`；`_build_image_area`（2386）唯一调用点在浏览详情折叠组（2274），新增表单从不构建；`_pick_image`(2956)/`_remove_image`(2987)/`_render_image_preview`(2934) 均有 `_detail_entry_id is None` 短路。

**导入/解析**：`json_io` v4（分类父级仅两级、条目仅取 path[0]/path[1]）；`md_parser` 两级仅导入；`excel_io` 导出丢三级以下；`html_export` 仅导出；无联网抓取代码；历史脚本在 `%TEMP%` 已丢失。

**既有偏差**：`self._detail_hidden` 从未被赋值、`_ADD_FOLD_KEYS` 无引用 → 详情显示模式设置**当前无效**。

**界面锚点（标签页面设计依据）**：
- 工具栏列：0 标题 / 1 🔒锁定 / 2 🗂目录隐藏 / 3 📂无类条目 / **4 ⭐常用** / 5 ✚新建 / 6 ⇩导入 / 7 ⇧导出 / 8 ⚙设置 / 9 搜索框（`grid_columnconfigure(9, weight=1, minsize=171)`）。
- 详情底部 `detail_foot`（580）左侧 pack：🗂 `dir_toggle_btn`（绿/黄，997）→ 💬 `tip_toggle_btn`（蓝/灰，1033）。
- 左侧四列 `_nav_cols`（457–470），宽合计 560px；显隐唯一入口 `apply_nav_visibility`（985）。
- 条目区 `entry_frame`（col 4，224px）；详情区 `detail_root`（col 5，weight=1）。
- 视图机制 `self._view=(kind, ref)`，含 **fav**（1341、1400）；`_render_entries`（1443）；`db.list_favorites()`（1187）为跨分类聚合先例。

**打包**：单 EXE，`build.py` 第 4 步内嵌 `data/prompts.db`；当前 22.88 MB（内嵌库 7.25 MB）。

---

## 三、总体设计原则

1. 混合模式（路线乙）：`entries` 现有 10 列作"系统字段"，自定义字段走独立表；存量零迁移。
2. 结构一次定义到位：字段类型、列表框数据源判别结构、标签命名空间一次设计完整。
3. 单点收口：字段读写层、图片仓储层、标签读写层。
4. 复用既有机制：标签浏览复用"收藏视图"（`_view`）；标签页面复用"四级目录显隐"（`apply_nav_visibility`）。
5. 标准库优先（新增第三方依赖 = 0）；兼容优先（DB 迁移幂等、JSON 升版但旧包可读）。

---

## 四、数据模型变更总览（schema v3 → v4）

> 全部为"新增表"，不改动 `entries` 既有列；迁移幂等。

### 4.1 第 1 期新增

```sql
CREATE TABLE IF NOT EXISTS field_defs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    field_key     TEXT NOT NULL UNIQUE,   -- 内置用既有键；自定义 custom_xxx
    display_name  TEXT NOT NULL,          -- 可改名（不影响兼容）
    field_type    TEXT NOT NULL,          -- text/textarea/link/image/list/number/date/bool/tag/file/audio
    is_builtin    INTEGER DEFAULT 0,      -- 1=内置 10 项，不可删除
    sort_order    INTEGER DEFAULT 0,
    config_json   TEXT DEFAULT '',        -- 默认值/必填/校验/单位/格式/列表框 DataSource
    archived      INTEGER DEFAULT 0,
    created_at    TEXT, updated_at TEXT
);

CREATE TABLE IF NOT EXISTS entry_field_values (
    entry_id   INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    field_key  TEXT NOT NULL,
    value_text TEXT DEFAULT '',
    value_json TEXT DEFAULT '',
    updated_at TEXT,
    PRIMARY KEY (entry_id, field_key)
);
CREATE INDEX IF NOT EXISTS idx_efv_key ON entry_field_values(field_key, entry_id);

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

CREATE TABLE IF NOT EXISTS tags (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    namespace  TEXT NOT NULL DEFAULT '__global__',
    name       TEXT NOT NULL,
    color      TEXT DEFAULT '',
    created_at TEXT, updated_at TEXT,
    UNIQUE(namespace, name)
);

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
    path       TEXT DEFAULT '',
    source_url TEXT DEFAULT '',
    is_primary INTEGER DEFAULT 0,
    sort_order INTEGER DEFAULT 0,
    caption    TEXT DEFAULT '',
    created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_entry_images_entry ON entry_images(entry_id, sort_order);
```

### 4.3 meta

- `schema_version` `"3"` → `"4"`；`_migrate_v3_to_v4` 幂等（仅建表 + 预置 `field_defs`）。

---

## 五、字段类型体系（第 1 期实施范围）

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

**`audio`**（第 1 期纳入，零依赖）：存 `data/audio/entry_{id}.{ext}`；WAV 用标准库 `winsound.PlaySound(..., SND_FILENAME|SND_ASYNC)` 内置试听，非 WAV 用 `os.startfile` 交系统默认程序；与 `image`/`file` 共用"文件类字段"组件。

**暂不实现**：`rating`/`color`；`table` 子字段（远期谨慎）。

---

## 六、标签功能专章

### 6.1 设计定位

标签为跨分类第一类能力（与"收藏"同级），以命名空间兼容字段级标签：
- 全局标签 `namespace='__global__'`；字段级标签 `namespace=<field_key>`。

### 6.2 标签入口与"标签页面"布局（定案）

**（1）工具栏"🏷 标签"按钮**：位于 **"⭐ 常用"右侧**（现列 4 与列 5 之间）。
- 插入为 column 5，原"✚新建/⇩导入/⇧导出/⚙设置/搜索框"顺移至 6/7/8/9/10，`weight=1` 交给列 10；文案"🏷 标签"、宽约 68px。
- **连带影响**：工具栏最小宽度约 +76px，须复核并上调 `_BASE_MIN_WIDTH`(1420) 与 `_MIN_WIDTH_FLOOR`(1028)（原工具栏完整显示约需 1012px）。

**（2）详情区左下"🏷 打开/关闭标签页面"快捷按钮**：在 **🗂 与 💬 之间**。
- `detail_foot` 中 pack 顺序改为：🗂 → 🏷 → 💬（均 `side="left"`）；无文字标签、32×32、字号 15，挂 `_FieldTooltip("打开/关闭标签页面")`。
- **配色：打开＝紫 `#7A4FBF`、关闭＝橙 `#E08A00`**（各配 hover 深色）；新增 `_apply_tag_toggle_style()`（与 `_apply_dir_toggle_style` 同构）。

**（3）标签页面实现方式（复用四级目录显隐机制，可行且难度低）**
- 新增 `self.tag_frame`（`body` 第 0 行、**column=0、columnspan=4**、宽 560、初始 `grid_remove()`）。
- 打开：`apply_nav_visibility(len(_nav_cols))`（等价"全部隐藏四级目录"）+ 显示 `tag_frame`；关闭：隐藏 `tag_frame` + **恢复目录显示**（定案）。
- **互斥**：标签页面与四级目录互斥（打开其一即关闭另一）；两按钮配色随状态同步；条目区(224px)与详情区位置宽度完全不变。

**（4）标签页面内容**
1. **顶部设置区**：标签搜索框；**"呈现方式"切换：标签云 ⇄ 列表 + 计数徽标**（记住上次选择，存 meta）；"新建标签"按钮。
2. **数据源**：两者共用 `list_tags_with_counts()`（标签名 + 条目数 + 哈希柔和色）。
3. **标签云**：按条目计数分 3~5 档字号/字重；颜色为按名称哈希分配的柔和色；悬停显示"标签名（N 条）"；点击即选中。
4. **列表 + 计数徽标**：每行 `标签名 + 徽标(条目数)`，支持按名称/计数排序，带多选复选框。
5. **多标签组合过滤**："且 / 或"逻辑切换；选中集合在两种呈现间共享。
6. **管理操作**：重命名 / 合并（A→B）/ 删除 / 清理未使用。
7. **联动**：选中标签 → `self._view = ("tag", ids)` 刷新条目区，列出**所有带该标签的条目（跨分类）**；点击条目名 → 详情区显示详情（复用现有渲染）。

**（5）条目卡片标签 chips —— 定案：默认不显示**
- 理由：条目区仅 224px，挂 chips 拥挤且影响名称可读性；标签页面已是专门入口。
- 折中：新增设置项"在条目处显示标签（**默认关**）"；开启后才渲染小号 chips；**开启后条目区不自动加宽**（超长截断 + 悬浮查看，定案）。
- **chip 配色**：由系统按标签名哈希分配柔和色，**不提供用户自定**（定案）。

**（6）实施前先出界面小样（新增子步骤 1-C-0）**
- 在 1-C 编码前，先产出"标签页面"界面小样（含：工具栏/快捷按钮位置与配色、标签云与列表两种呈现、且/或过滤、管理操作入口、与四级目录互斥的状态表现），供确认后再实施，降低返工。

### 6.3 打标签（How to tag）

1. 详情区新增固定"🏷 标签"区块：已选标签以 chip 展示（×可移除）；输入框**自动补全既有标签**、回车可**新建**；保存跟随 `_save_detail`。新建条目态同样可打标签（内存暂存，落库后写 `entry_tags`）。
2. 标签治理：重命名/合并/删除/清理未使用（存 id，改名合并自动生效）。
3. 导入导出：JSON v5 载荷加 `tags` 与自定义字段值；Excel 追加可选"标签"列；第 4 期向导**允许把源字段映射到标签**（定案）。

### 6.4 必须一并处理的联动（否则丢数据）

| 模块 | 需处理 |
|---|---|
| 复制条目副本 `copy_entry_to` | 复制 `entry_tags` + 自定义字段值 |
| 复制分类子树 `_copy_subtree_tx` | **标签一并复制**（复制关联，标签本体按命名空间复用） |
| 回收站 `trash_entry`/`restore_from_trash` | 快照 `payload` 含标签与自定义字段值；恢复时还原 |
| 每日变更包 `incremental_backup`/`json_io` | 载荷增加标签与自定义字段值；删除同步覆盖标签 |
| 数据比对 `compare_dialog` | 增加标签差异（可选） |
| 全局搜索 | 匹配标签名与自定义字段值 |
| Excel/HTML 导出 | 增加标签列/展示 |

### 6.5 成本 / 收益 / 风险

- 收益（高）：跨分类聚合与发现；标签页面便于专题管理与浏览。
- 成本（中）：2 表 + 详情区标签块 + 标签页面（工具栏/快捷按钮/互斥）+ 标签管理（含两种呈现）+ 7 处联动 + 导入导出扩展 + 界面小样。
- 风险（中）：联动遗漏（→ 标签读写层收口 + 回归）；标签泛滥（→ 合并/清理）；标签页面与目录互斥状态错乱（→ `apply_nav_visibility` 与 `_apply_*_style` 两处收口 + 组合测试）。
- 建议：作为**第 1 期第三个独立子步骤**（含 1-C-0 界面小样）。

---

## 七、分期施工计划

> 顺序：第 1 期（地基）→ 第 2 期（图片）→ 第 3 期（列表框扩展）→ 第 4 期（T1 向导）；每期按独立子步骤推进，**每步完成单独自测/冒烟通过再进下一步**。

### 第 1 期：字段元数据地基 + 标签 + 详情显示模式修复

**1-A 字段元数据与搜索**
- 新增 `field_defs` + `entry_field_values` + `entry_ref_links`；schema v3→v4 幂等迁移；内置 10 项 `is_builtin=1`（可改名、不可删）。
- 统一读取层 `get_entry_fields(entry_id)`；详情区渲染元数据驱动（内置字段保持既有观感与配色）。
- "字段管理"对话框（自定义字段增/改/删/改名/排序/类型）。
- 搜索纳入 `entry_field_values.value_text` 与标签名；**自定义字段不纳入 `content_key`**。
- 涉及：`database.py`、`models.py`、`main_window.py`、`settings_dialog.py`(+字段管理)、`quick_add.py`、`compare_dialog.py`、`parser/*`、`incremental_backup.py`。
- 验收：迁移后数据完整；字段增删改生效；搜索命中自定义字段；既有 10 字段行为不变；自测全绿。

**1-B 详情显示模式修复**
- "元数据驱动 + 会话覆盖"：`full`=②~⑦ 全含默认展开；`compact`=只留 ②；`auto`=按根目录取；头部按钮＝会话内临时覆盖；由 `_detail_hidden` 承载；校正 `DETAIL_FULL_FIELDS_DOMAINS`；折叠组统计与"另有 N 项已隐藏"联动。
- 验收：设置切换后字段显隐**可见**变化；三模式与根目录策略正确；头部按钮覆盖与回退正常。

**1-C 标签系统（含标签页面）**
- **1-C-0：标签页面界面小样**（编码前输出，供确认）。
- 数据层：`tags` + `entry_tags` + 标签读写层 + `list_tags_with_counts()` + `list_entries_by_tag(tag_ids, and/or)`。
- 详情区"🏷 标签"区块（补全/新建/移除）；新建态打标签。
- 界面：工具栏"🏷 标签"（插入"⭐常用"右侧并顺移列位 + 复核最小宽度）；`detail_foot` 在 🗂 与 💬 间插入"🏷"（紫/橙两态）；`tag_frame`（columnspan=4、宽560、初始隐藏）承载标签页面（**标签云 ⇄ 列表+计数徽标**双呈现、且/或、管理操作）；与四级目录**互斥**，关闭时**恢复目录显示**。
- 治理：重命名/合并/删除/清理未使用；设置项"在条目处显示标签（默认关，开启后条目区不改宽，超长截断+悬浮）"。
- 联动：6.4 全部（含**复制子树一并复制标签**）。
- 验收：打标签、标签页面切换（含两种呈现）、按标签浏览、多标签过滤、`#标签` 搜索均正确；互斥与状态色同步；工具栏最窄不裁切；复制/还原/子树复制/导出/变更包中标签不丢。

### 第 2 期：图片（封面 + 图集）

- 新增 `entry_images`；封面与 `entries.image_path` 一致（主图）。
- 详情区 ⑦ 改为"封面 + 图集"：本地文件与 URL 外链双源；"**下载到本地**"（`urllib.request`，失败保持外链并保留 `source_url`）。
- **新建态（做法 B）**：内存记录源文件路径，保存成功后复制为 `entry_{id}_{n}.{ext}` 并落库；放弃不产生文件。
- 浏览态：图片按钮保存控件引用并**真正置灰**。
- 联动：复制/回收站/彻底删除/变更包/JSON·Excel·HTML 导出（多图循环、base64）。
- 验收：单图→多图不丢数据；新建态可选图并落库；外链可下载转本地；无孤儿文件。

### 第 3 期：列表框数据源扩展

- **仍按"先序列型、后补两类"**；本期补 `tree_level`（项目类别/根目录/一级/二级；整棵子树或指定节点）与 `entries`（全部/某分类下）两个分支（判别字段与公共能力前置就绪，无需改表）。
- 失联引用显示"该项已经被删除（原：<快照名>）"，可移除或重新指定；删除目录/条目时提示被引用情况。
- 验收：三类数据源均可选择并保存；被引用对象删除后显示占位而非报错/丢项。

### 第 4 期：T1 离线"网上资源结构化"向导

- 新增**通用层级导入器**（四层：项目类别/根目录/一级/二级），直接调用 `add_project/ensure_project/add_domain/link_domain_category/add_category/add_entries_batch`。
- **同时把 `json_io` 的父子解析与条目 `path` 深度扩到四层**，保证"存文件/导入"两侧对称。
- 向导流程：源（粘贴文本 / 本地 MD·HTML 表格·CSV）→ **层级映射** → **字段映射（允许映射到内置字段、自定义字段与标签）** → 树预览 + 新增/判重统计 → 出口（保存数据文件 / 直接导入）。
- 复用：进度条、导入前快照、`content_key` 判重。T2 联网抓取留待下一阶段。
- 验收：四层资源可结构化并正确入库；保存 v5 文件可再导入；判重/快照/进度正常；层级错配可一键回滚。

---

## 八、兼容性、迁移与格式版本

- **数据库**：新增表 + `schema_version` 3→4；迁移幂等；不动 `entries` 既有列。
- **JSON**：v4→v5（新增 `field_defs`、条目载荷 `custom_fields`/`tags`、`entry_images`）；**兼容读取 v2/v3/v4 旧包**。
- **变更包**：载荷升 v5；删除同步覆盖标签/自定义字段；旧包仍可读。
- **Excel**：既有 14 列不变，追加可选列（自定义字段/标签），按表头名匹配、缺列按空。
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
| 4 | 标签页面与四级目录互斥状态错乱 | 中 | 显隐唯一入口 `apply_nav_visibility` + 两个 `_apply_*_style` 收口；组合测试 |
| 5 | 新增工具栏按钮挤压既有按钮/搜索框 | 中 | 复核并上调 `_BASE_MIN_WIDTH`/`_MIN_WIDTH_FLOOR`；工具栏最窄宽度回归 |
| 6 | 标签云/列表在标签量大时渲染变慢 | 低 | 计数排序 + 分页/懒渲染；标签量级（百级）当前无压力 |
| 7 | 标签泛滥、近义重复 | 中 | 自动补全 + 重命名/合并/清理未使用 |
| 8 | 图片孤儿文件 / 备份体积 | 中 | 图片仓储层收口 + 孤儿清理；图片不随变更包携带 |
| 9 | 导入导出格式升版致旧包/旧版不兼容 | 中 | 版本号 + 兼容读取；升版前快照与导入演练 |
| 10 | T1 层级映射配错污染分类树 | 中 | 树预览 + 判重统计 + 导入前快照 + 一键回滚 |
| 11 | 搜索性能 | 低 | `entry_field_values`/`entry_tags` 建索引；限定只搜启用字段 |
| 12 | 新增依赖与 EXE 体积 | 低 | 全程标准库；见第十章 |

---

## 十、依赖与 EXE 体积

- **新增第三方依赖：0**（全部标准库）：`json/csv/re/html.parser/urllib.request/winsound/os/datetime/sqlite3`。
- **EXE 体积预估**（当前实测 22.88 MB，含内嵌库 7.25 MB）：改造后（零新增依赖）预计 **≈ 23–24 MB（最多 +1 MB 左右）**；若加 BeautifulSoup+requests 约 24–25 MB（可选、不推荐）；lxml/pygame 不采用。
- **图集/音频/附件不进入 EXE**（`data\` 从不被 spec 收集）。最终以实际 `python build.py` 输出为准。

---

## 十一、测试与验收

- **数据库自测**：`python -m app.self_test`（同步更新既有断言，如 `schema_version`、`Entry` 构造）。
- **GUI 冒烟/手工清单（每期通用）**：①迁移后计数一致；②字段增/改/删/改名；③打标签 + 标签页面切换 + **标签云/列表两种呈现** + 多标签且/或 + `#标签` 搜索；④**标签页面与四级目录互斥及状态色同步（含关闭后目录恢复显示）**；⑤工具栏最窄宽度不裁切；⑥多图上传与新建态选图；⑦复制（含子树，标签一并复制）/移动/回收站恢复/彻底删除；⑧JSON·Excel·HTML 导出与旧包导入；⑨变更包生成与导入；⑩备份恢复；⑪设置项（含详情显示模式、条目处显示标签）生效；⑫打包 EXE 首启建库与自检。
- **发布前**：按《打包发布指南》第 4 章自检；记录 EXE 名称/大小/SHA256。

---

## 十二、未决事项

1. **标签页面界面小样**：需先产出并确认（子步骤 1-C-0），确认后方可实施 1-C。
2. 标签云的字号档位与配色具体取值（默认：3~5 档字号、按名称哈希的柔和色），随小样一并确认。
3. 其余条目均已在 V3 定案（标签列表双呈现、关闭恢复目录、条目区不改宽、chip 颜色系统分配、第 4 期允许映射到标签）。

---

> 本报告为规划性文档，不含任何代码改动。后续如需修订，请新增 `_v4` 版本，不覆盖 V1/V2/V3。