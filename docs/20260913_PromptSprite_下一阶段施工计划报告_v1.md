# PromptSprite 下一阶段施工计划报告（V1）

- 日期：2026-09-13
- 版本：V1（规划稿，**不含任何代码改动**）
- 依据：2026-09-13 与用户的全部讨论（详见 `20260913_PromptSprite_15_开发工作记录.md` 第 ①~⑧ 条）
- 适用项目：`d:\YifreeProject\Project_dev\10_Prompt‌Sprite\99_20260911_PromptSprite_99_edit`（当前 APP_VERSION = 1.9.0）

---

## 一、背景与目标

本轮规划要解决四件事：

1. **详情区"板块（字段）"可编辑**：现 10 个区块固定不可增删改，用户希望可增/改/删/改名，并支持"类型"（文本/图像/链接/列表框/数字/日期/音频等），使内容组织自由。
2. **详情区第⑦项"代表高清配图"支持多图**，并修复"新建条目态看不到选择/移除图片"的问题。
3. **"网上资源结构化"做成功能**：内置向导，把网上资源按用户指定的层级映射结构化，存为数据文件并可导入。
4. **新增"标签"功能**：为条目打标签，并支持按标签聚合、浏览、查询条目。

设计约束（用户明确）：
- **风险最小、向前兼容**：现 1~10 区块固定不被删除、可改名；数据库与既有导入导出不得破坏。
- **一处一测、逐项验证**；每项改完单独验证通过再进入下一项。
- **尽量不新增依赖**；如新增需评估 EXE 体积。

---

## 二、现状取证摘要（只读静态分析结论）

**数据规模（`data/prompts.db`）**：entries 2556 条、categories 173 个（一级 81 + 二级 92）、domains 10 个、projects 4 个；条目仅挂"一级/二级"两级；`image_path` 全库为空；第⑩项"图像获取方案"2552/2556 条为图片 URL（外链池）。

**详情区字段**（`app/ui/main_window.py`）：`_FIELDS`（第 56–66 行）为模块级硬编码常量（仅含 ②~⑩）；字段配色 `_FIELD_STYLE`（89–100）；折叠组 `_INFO_GROUP_KEYS`（132）。"感知字段列表"的位置约 14 处（UI/数据层/导入导出/比对/自测）。

**图片**：`entries.image_path TEXT`（单值，`database.py` 第 90 行）；`set_entry_image`（第 1497 行）；命名 `data/images/entry_{id}.{ext}`；`_build_image_area`（2386）唯一调用点在浏览详情折叠组（2274），新增表单从不构建 → 新增态无图片按钮（`_detail_entry_id is None` 守卫短路）。

**导入/解析**：`json_io`（v4，全结构，但分类父级只解析两级、条目只取 path[0]/path[1]）；`md_parser`（两级，仅导入）；`excel_io`（领域+一级+二级，导出丢三级以下）；`html_export`（仅导出）。仓库无联网抓取代码；历史结构化脚本写在系统 `%TEMP%`、已丢失、不可复现。

**既有偏差**：`self._detail_hidden` 全仓库从未被赋值；`_ADD_FOLD_KEYS` 定义后无引用 → 设置"自动/全部显示/精简"三种详情显示模式**当前无实际效果**。

**打包**：单 EXE（onefile + windowed），`build.py` 第 4 步把开发态 `data/prompts.db` 复制为 `app/resources/builtin_prompts.db` 内嵌。当前产物 `dist\PromptSprite_260912_V1.9.0.exe` = **22.88 MB**，其中内嵌库 7.25 MB。

---

## 三、总体设计原则

1. **混合模式（路线乙）**：保留 `entries` 现有 10 列作为"系统字段"，新增自定义字段走独立表；存量数据零迁移，既有导入导出/搜索/判重保持不变。
2. **一次定义到位**：字段类型、列表框数据源判别结构、标签命名空间等"结构"一次设计完整，避免后期改表/迁移。
3. **单点收口**：新增"条目字段读写层（`get_entry_fields`）""图片仓储层""标签读写层"，供详情区、导出、复制、回收站、备份统一消费，杜绝漏字段/漏图/漏标签。
4. **标准库优先**：全部功能用 Python 标准库实现，新增第三方依赖 = 0。
5. **兼容优先**：数据库迁移幂等；JSON 格式升版但**旧包必须可导入**。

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
    config_json   TEXT DEFAULT '',        -- 类型参数：默认值/必填/校验/单位/格式/列表框 DataSource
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

-- 列表框"关联型"取值（本期 sequence 型也写入，统一结构，便于后期扩展）
CREATE TABLE IF NOT EXISTS entry_ref_links (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id   INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    field_key  TEXT NOT NULL,
    ref_type   TEXT NOT NULL,            -- static/category/entry/project/domain
    ref_id     TEXT DEFAULT '',          -- static 型存序列项 id；关联型存对象 id
    label      TEXT DEFAULT '',          -- 展示名
    label_snapshot TEXT DEFAULT '',      -- 快照（对象被删后仍可显示）
    sort_order INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_erl_entry ON entry_ref_links(entry_id, field_key);

-- 标签（命名空间区分"全局标签"与"字段级标签"）
CREATE TABLE IF NOT EXISTS tags (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    namespace  TEXT NOT NULL DEFAULT '__global__',  -- 全局标签；字段级标签用 field_key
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
    path       TEXT DEFAULT '',                -- 本地相对路径 images/entry_{id}_{n}.{ext}
    source_url TEXT DEFAULT '',                -- 原始外链（kind=url 时必填；local 时保留以备追溯）
    is_primary INTEGER DEFAULT 0,              -- 封面（与 entries.image_path 保持一致）
    sort_order INTEGER DEFAULT 0,
    caption    TEXT DEFAULT '',
    created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_entry_images_entry ON entry_images(entry_id, sort_order);
```

### 4.3 meta 版本

- `schema_version` 由 `"3"` 升为 `"4"`；迁移函数幂等（`_migrate_v3_to_v4`），只建表/插默认 `field_defs`，不搬动任何既有数据。

---

## 五、字段类型体系（第 1 期实施范围）

原则：**类型 = 渲染控件 + 输入校验 + 导出/导入表示**，三者一次定义。

| 类型 | 渲染 | 校验 | 导出表示 |
|---|---|---|---|
| `text` 短文本 | 单行输入框 | 长度 | 纯文本 |
| `textarea` 长文本 | 多行文本框（现有⑧⑨⑩） | — | 纯文本 |
| `link` 链接 | 文本框 + "打开"按钮（现有⑩） | http(s) 前缀 | 纯文本 URL |
| `image` 图像/图集 | 图片预览 + 选择/移除（第 2 期扩多图） | 文件存在 | 路径 / URL |
| `list` 列表框 | 下拉/多选（本期仅"自定义序列型"） | 取值在候选内 | 文本（多选存 JSON） |
| `number` 数字 | 数字输入 | 数值/精度/单位 | 文本（数值串） |
| `date` 日期 | 文本 + 格式校验（后期可接日历） | `YYYY-MM-DD` | 文本 |
| `bool` 是/否 | 勾选框 | — | `"1"/"0"` |
| `tag` 标签 | 标签输入（自动补全，命名空间=该字段） | — | 名称列表 |
| `file` 附件 | 选择文件 + 打开 | 文件存在 | 路径 |
| `audio` 短音频 | 选择音频 + 试听/打开 | 文件存在 | 路径 |

**`audio` 实施说明（应"难度不大、不加依赖"而纳入第 1 期）**：
- 存储：复制到 `data/audio/entry_{id}.{ext}`（与图片同思路，属"文件类字段"）。
- 试听：WAV 用标准库 `winsound.PlaySound(..., SND_FILENAME | SND_ASYNC)` 内置播放；非 WAV 用标准库 `os.startfile(path)` 交系统默认程序打开。
- 依赖：**0 新增**（`winsound`/`os` 均为标准库，Windows 平台）。
- 文件类字段（`image`/`file`/`audio`）共用同一套"选择—复制入库—打开/预览—移除"组件，实现成本低。
- 注意：音频文件存于 `data/`，**不会打进 EXE**。

**暂不实现**：`rating`/`color`（可后续加）、`table` 子字段（远期谨慎）。

---

## 六、标签功能专章

### 6.1 设计定位

标签做成**跨分类的第一类能力**（与"收藏"同级），而不是仅仅一个字段——因为标签的价值在"跨目录聚合"。同时通过"命名空间"兼容"字段级标签"，一举两得：

- **全局标签**：`tags.namespace = '__global__'`，条目级多标签，用于全局聚合浏览。
- **字段级标签**：`tags.namespace = <field_key>`，即 `field_type='tag'` 的字段自动获得的独立标签维度（例如"适用模型标签""风格标签"），互不干扰。

### 6.2 打标签（How to tag）

1. **详情区新增固定"🏷 标签"区块**（位置建议在 ① 条目名称之后、②~⑦ 折叠组之前或之后，独立成块）：
   - 已选标签以彩色"chip"形式展示，每个带"×"可移除；
   - 输入框支持**自动补全既有标签**（下拉候选），也支持**新建标签**（回车即建）；
   - 保存跟随现有 `_save_detail` 流程（未保存修改仍会被"未保存提示"覆盖）。
2. **新建条目态**同样支持打标签（与做法 B 同思路：保存在内存，条目落库后再写 `entry_tags`）。
3. **批量打标签（可选，建议二期）**：条目列支持多选 → 批量加/减标签。
4. **标签治理**：标签管理面板支持**重命名**、**合并**（A→B）、**删除**、**清理未使用**；因存 id，重命名/合并对既有条目自动生效。
5. **导入导出**：JSON v5 在条目载荷中增加 `tags`（全局）与自定义字段值（含字段级标签）；Excel 增加可选"标签"列；T1 向导可把源数据的"标签/关键词列"直接映射为标签，实现**结构化即打标**。

### 6.3 按标签浏览、聚合与查询（How to browse/query）

采用与现"收藏"视图**同类实现**（现机制：`self._view = ("fav", None)`，见 `main_window.py` 第 1341 行、`_restore_view` 第 1400 行；数据库有 `list_favorites()` 第 1187 行）——低风险、风格统一：

1. **新增视图类型 `tag`**：`self._view = ("tag", tag_id)`；数据库新增 `list_entries_by_tag(tag_id, mode)`；`_restore_view` 增加 `tag` 分支 → 条目区显示"所有带该标签的条目（跨分类）"；点击任一名称即进入详情（复用现有详情渲染）。
2. **标签入口与标签列表**：在左侧导航或条目区上方增加"🏷 标签"入口，打开后展示**标签列表 + 每个标签的条目计数**（可用标签云或列表，支持按名称搜索、按计数排序）。
3. **多标签组合过滤**：支持"且（同时含 A 与 B）"与"或（含 A 或 B）"两种模式，界面用"已选标签 + 逻辑选择（且/或）"表达。
4. **与全局搜索联动**：搜索框支持 `#标签名` 语法（如 `#写实 电影`），即"标签过滤 + 关键词搜索"组合；`database.search()` 增加对 `tags.name` 的 EXISTS 匹配（第 1 期"搜索纳入自定义字段"同一处改造）。
5. **条目列展现**：条目卡片/列表可在名称下显示小号标签 chips（可开关，避免拥挤）。
6. **排序/导出**：标签视图下的条目同样支持现有导出（JSON/Excel/HTML）；HTML 导出可显示标签。

### 6.4 与其它模块的联动（必须一并处理，否则丢数据/不一致）

| 模块 | 需处理 |
|---|---|
| 复制条目/副本 `copy_entry_to` | 复制 `entry_tags`、自定义字段值（含字段级标签） |
| 复制分类子树 `_copy_subtree_tx` | 决定是否复制标签（建议复制标签关联，标签本体按命名空间复用） |
| 回收站 `trash_entry` / `restore_from_trash` | 快照 `payload` 必须包含标签与自定义字段值；恢复时一并还原 |
| 每日变更包 `incremental_backup` / `json_io` | 条目载荷增加标签与自定义字段值；删除同步需处理标签 |
| 数据比对 `compare_dialog` | 增加标签差异（可选） |
| 全局搜索 | 匹配标签名与自定义字段值 |
| 导入导出 Excel/HTML | 增加标签列/展示 |

### 6.5 标签功能的成本/收益/风险

- **收益（高）**：跨分类聚合与发现、按主题关联条目、为"列表框/关联"提供另一条路径；贴合现代笔记/知识库使用习惯。
- **成本（中）**：2 张新表 + 详情区标签块 + 标签浏览视图 + 标签管理面板 + 上述 7 处联动 + 导入导出扩展。
- **风险（中）**：
  - 联动遗漏导致标签在复制/还原/备份中丢失 → 用"标签读写层"收口 + 回归用例；
  - 标签泛滥、近义重复 → 提供重命名/合并/清理；
  - 标签视图与分类视图的状态切换 → 复用 `_view` 机制，保持与"收藏"视图一致。
- **建议**：作为第 1 期的**第三个独立子步骤**实施（见第七章），先做"全局标签 + 按标签浏览"，字段级标签随 `tag` 类型字段一并提供。

---

## 七、分期施工计划

> 总体顺序：**第 1 期（地基）→ 第 2 期（图片）→ 第 3 期（列表框扩展）→ 第 4 期（T1 向导）**。
> 每期内部按"独立子步骤"推进，**每步完成后单独自测/冒烟通过，再进入下一步**。

### 第 1 期：字段元数据地基 + 标签 + 详情显示模式修复

**子步骤 1-A：字段元数据与搜索**
- 新增 `field_defs` + `entry_field_values` + `entry_ref_links`；schema v3→v4 幂等迁移；内置 10 项以 `is_builtin=1` 预置（可改名、不可删）。
- 新增统一读取层 `get_entry_fields(entry_id)`（系统 10 项 + 自定义项合并）。
- 详情区渲染改为**元数据驱动**：按 `field_defs`（类型/排序/显示名）渲染；内置字段保持既有观感。
- 新增"字段管理"对话框：自定义字段的增/改/删/改名/排序/类型；内置项只允许改名与排序。
- 全局搜索纳入自定义字段取值（`entry_field_values.value_text`）与标签名；**自定义字段不纳入 `content_key`**。
- 涉及文件：`database.py`、`models.py`、`main_window.py`、`settings_dialog.py`（新增字段管理对话框）、`quick_add.py`、`compare_dialog.py`、`parser/*`、`incremental_backup.py`。
- 验收：迁移后旧库数据完整；新增/改名/删除自定义字段生效；搜索能命中自定义字段；既有 10 字段行为不变；自测全绿。

**子步骤 1-B：详情显示模式修复**
- 按"元数据驱动 + 会话覆盖"方案：`full`=②~⑦ 全含默认展开；`compact`=只留 ②；`auto`=按根目录取；头部按钮作会话内临时覆盖。
- 由 `_detail_hidden` 真正承载；校正 `DETAIL_FULL_FIELDS_DOMAINS`（移除/校正已不存在的"视觉风格分类"）；折叠组统计与"另有 N 项已隐藏"提示联动。
- 验收：切换设置后详情区字段显隐**可见**变化；三种模式与根目录策略均正确；头部按钮临时覆盖与模式回退正常。

**子步骤 1-C：标签系统**
- 新增 `tags` + `entry_tags`；标签读写层；详情区"🏷 标签"区块（自动补全/新建/移除）；新建态打标签。
- 新增 `("tag", tag_id)` 视图 + `list_entries_by_tag`；"🏷 标签"入口与标签列表（含计数）；多标签"且/或"过滤；搜索支持 `#标签`。
- 标签管理（重命名/合并/删除/清理未使用）；联动清单（6.4）全部处理。
- 验收：打标签、按标签浏览、多标签过滤、`#标签` 搜索均正确；复制/还原/导出/变更包中标签不丢。

### 第 2 期：图片（封面 + 图集）

- 新增 `entry_images`；封面与 `entries.image_path` 保持一致（主图）。
- 详情区 ⑦ 改为"封面 + 图集"：本地文件与 URL 外链双源；新增"下载到本地"（`urllib.request`，失败保持外链）。
- **新建条目态（做法 B）**：内存记录所选源文件路径，保存成功后复制为 `entry_{id}_{n}.{ext}` 并落库；放弃不产生文件。
- 浏览态：给图片按钮保存控件引用，**真正置灰**。
- 联动：复制/回收站/彻底删除/变更包/JSON·Excel·HTML 导出（多图循环、base64 内嵌）。
- 验收：单图→多图不丢数据；新建态可选图并成功落库；外链可下载转本地；浏览态按钮置灰；全链路无孤儿/无丢图。

### 第 3 期：列表框数据源扩展

- 按 `DataSource.source_type` 补 `tree_level`（项目类别/根目录/一级/二级；整棵子树或指定节点）与 `entries`（全部/某分类下）两个分支；公共能力（单选/多选、允许新建项、路径前缀、`label_snapshot`）已在前置步骤就绪。
- 失联引用显示"该项已经被删除（原：<快照名>）"，可移除或重新指定；删除目录/条目时提示被引用情况。
- 验收：三类数据源均可选择并保存；被引用对象删除后列表显示占位而非报错/丢项。

### 第 4 期：T1 离线"网上资源结构化"向导

- 新增**通用层级导入器**（四层：项目类别/根目录/一级/二级），直接调用 `add_project/ensure_project/add_domain/link_domain_category/add_category/add_entries_batch`，不受 `json_io` 现有两级限制。
- 向导流程：源（粘贴文本 / 本地 MD·HTML 表格·CSV）→ **层级映射**（分几层、各标题级别对应哪个目录层）→ **字段映射**（源字段 ↔ 内置 10 字段/自定义字段/标签）→ 树预览 + 新增/判重统计 → 出口（**保存为数据文件** / **直接导入**）。
- 复用：进度条、导入前快照、`content_key` 判重；建议同时把 `json_io` 父子解析与 `path` 深度扩到四层，保证"存文件/导入"对称。
- T2 联网抓取（`urllib` + 标准库 `html.parser`）留待下一阶段，不在本期。
- 验收：四层资源可结构化并正确入库；可保存 v5 数据文件且可再导入；判重/快照/进度正常；层级映射错配可一键回滚。

---

## 八、兼容性、迁移与格式版本

- **数据库**：新增表 + `schema_version` 3→4；迁移函数幂等（可重复执行）；不动 `entries` 既有列，旧数据零迁移。
- **JSON 格式**：v4 → v5，新增 `field_defs`、条目载荷中的 `custom_fields` 与 `tags`、`entry_images`；**必须兼容读取 v2/v3/v4 旧包**（v5 导出、老包导入）。
- **变更包**：载荷升级到 v5，删除同步需覆盖标签/自定义字段；旧变更包仍可读取。
- **Excel**：保持既有 14 列**不变**，追加可选列（自定义字段/标签）；导入时按表头名匹配，缺列按空处理。
- **HTML**：导出展示标签（可选）；仍为单向导出。
- **打包**：`build.py` 流程不变（仍复制 `data/prompts.db` → `builtin_prompts.db`）；因新增表随主库一起内嵌，无需改 spec。
- **回滚**：每期开工前做数据库快照；格式升版前保留旧版导出能力，确保可回退。

---

## 九、风险登记与缓解

| # | 风险 | 等级 | 缓解 |
|---|---|---|---|
| 1 | 复制/移动/还原/变更包**漏带**自定义字段、标签、多图 → 静默丢数据 | 高 | 统一读写层收口（`get_entry_fields`/标签层/图片仓储层）；逐模块回归用例；快照 |
| 2 | 元数据驱动渲染改动大，可能影响既有 10 字段观感/行为 | 中 | 内置字段保持既有渲染路径与配色；先做只读渲染，再开自定义字段增删 |
| 3 | 详情显示模式修复与折叠组/头部按钮交互冲突 | 中 | 统一由 `_detail_hidden` 承载 + 会话覆盖；改动内聚于详情区；单独子步骤验证 |
| 4 | 标签泛滥、近义重复 | 中 | 自动补全 + 重命名/合并/清理未使用 |
| 5 | 图片孤儿文件 / 备份体积增大 | 中 | 图片仓储层统一收口 + 孤儿清理；明确"图片不随变更包携带"策略 |
| 6 | 导入导出格式升版导致旧包/旧版不兼容 | 中 | 版本号 + 兼容读取；升版前快照与导入演练 |
| 7 | T1 层级映射配错污染分类树 | 中 | 树预览 + 新增/判重统计 + 导入前快照 + 一键回滚 |
| 8 | 搜索性能（自定义字段多） | 低 | `entry_field_values`/`entry_tags` 建索引；限定只搜启用字段 |
| 9 | 新增依赖与 EXE 体积 | 低 | 全程标准库；见第十章 |

---

## 十、依赖与 EXE 体积

- **新增第三方依赖：0**（全部标准库）：
  - 结构化解析：`json` / `csv` / `re` / `html.parser`；
  - 图片下载：`urllib.request`；
  - 短音频：`winsound`（Windows 标准库）/`os.startfile`；
  - 日期：`datetime`；数据库：`sqlite3`。
- **EXE 体积预估**（当前实测 22.88 MB，含内嵌库 7.25 MB）：
  - 改造后（零新增依赖）：预计 **≈ 23–24 MB，最多 +1 MB 左右**；
  - 若加 BeautifulSoup+requests：≈ 24–25 MB（可选，不推荐）；
  - lxml / pygame 会显著增大（+4 MB / +10 MB 以上），**不采用**。
- **图集/音频/附件不进入 EXE**：`data\`（含 `images/`、`audio/`、备份、变更包）从不被 spec 收集，仅增大用户侧数据目录。
- 最终体积以改造后实际 `python build.py` 输出为准。

---

## 十一、测试与验收

- **数据库自测**：`python -m app.self_test`（需同步更新既有断言，如 `schema_version`、`Entry` 构造）。
- **GUI 冒烟**：`python -m app.gui_self_test`（若有）/ 手工清单。
- **每期回归清单（通用）**：
  1) 迁移后计数与旧库一致；2) 新增/改名/删除字段；3) 打标签/按标签浏览/多标签过滤/`#标签`搜索；4) 多图上传与展示、新建态选图；5) 复制/移动/回收站恢复/彻底删除；6) JSON·Excel·HTML 导出与旧包导入；7) 变更包生成与导入；8) 备份与恢复；9) 设置项生效（含详情显示模式）；10) 打包 EXE 首启建库与自检。
- **发布前**：按《打包发布指南》第 4 章自检；记录 EXE 大小与 SHA256。

---

## 十二、未决事项与下一步

1. 第 3 期"列表框"是否仍按"先序列型、后补两类"推进（本报告默认是）。
2. 标签视图入口位置（左侧导航新增"🏷 标签"项 **/** 条目区上方按钮）待细化确认。
3. 条目卡片是否默认显示标签 chips（可能影响条目列宽度/观感）。
4. 复制"分类子树"时标签是否需要一并复制（本报告默认"复制关联、复用标签本体"）。
5. 第 4 期向导是否同时把 `json_io` 扩为四层（本报告建议同时做，以保持存文件/导入对称）。
6. 用户明确确认后，方可进入代码施工；届时按"一期一子步骤"逐项实施与验证。

---

> 本报告为规划性文档，不含任何代码改动。后续如需修订，请在本目录下新增 `_v2` 版本，不覆盖本文件。
