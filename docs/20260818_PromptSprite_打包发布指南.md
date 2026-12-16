# PromptSprite（提示精灵）打包发布指南

> 版本：V2.0（2026-08-18）
> 适用对象：开发者 / 维护者（对命令行有一定了解）
> 目标：从源码一键生成 `dist\PromptSprite.exe` 单文件，并完成 GitHub Releases 发布。

---

## 一、打包前置准备

### 1.1 环境要求

| 项目 | 要求 |
| ---- | ---- |
| 操作系统 | Windows 10 / 11（**必须用 Windows 打包 Windows EXE**） |
| Python | 3.10+（项目在 3.12 下开发验证） |
| 工具链 | 项目已提供 `build.py`，无需手工配置 PyInstaller |

### 1.2 依赖清单（requirements.txt）

```
customtkinter>=5.2.0
Pillow>=10.0.0
pyperclip>=1.8.0
openpyxl>=3.1.0
keyboard>=0.13.5
pystray>=0.19.0
python-dateutil>=2.8.0
```

---

## 二、一键打包（推荐）

在项目根目录执行：

```powershell
python build.py
```

`build.py` 会自动完成 5 步：

```
[1/5] 校验/安装 pyinstaller（缺失自动安装）
[2/5] 安装/校验 requirements.txt 运行依赖
[3/5] 由 Icons/PSicon.png 生成 build/app.ico
[4/5] 执行 PyInstaller（onefile + windowed，--noconfirm --clean）
[5/5] 校验产物 dist\PromptSprite.exe 并显示大小
```

成功输出示例：

```
=== 打包完成：...\dist\PromptSprite.exe（45.2 MB）===
```

### 2.1 打包器选择逻辑

- 项目存在 `.venv`（虚拟环境）时，**优先用 `.venv\Scripts\python.exe` 打包**（依赖已齐）；
- 无 `.venv` 时使用当前解释器。

### 2.2 备用批处理

`build\build.bat` 为纯 ASCII 备用入口（避免中文编码问题），双击或执行即可，等效于 `python build.py`。

---

## 三、PyInstaller 配置详解

配置文件：`build\PromptSprite.spec`

| 配置项 | 值 | 说明 |
| ---- | ---- | ---- |
| `EXE` 模式 | `onefile` | 单文件 EXE |
| `console` | `False`（windowed） | 不弹黑色控制台窗口 |
| 图标 | `build/app.ico` | 从 `Icons/PSicon.png` 生成 |
| 数据资源 | `app/resources/builtin_manual.md`、`Icons/PSicon.png` | 通过 `datas` 内嵌（打包态经 `sys._MEIPASS` 读取） |
| 隐藏导入 | customtkinter、PIL、pystray 等 | 按需 `hiddenimports` 规避动态导入漏打包 |

> 关键路径说明（`app/config.py`）：
> - 打包态：资源读取 `sys._MEIPASS`（PyInstaller 解压目录），数据写入 **exe 同目录** `data\`；
> - 开发态：资源读取项目根 `app\resources\`，数据写入项目根 `data\`。

### 3.1 手动打包（不推荐，仅排查用）

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean build\PromptSprite.spec
```

---

## 四、打包产物验证清单（必测）

打包完成后，**必须**在干净目录实测 EXE：

| # | 验证项 | 预期结果 |
| - | ---- | ---- |
| 1 | 首次运行 | 自动生成 `data\`（prompts.db / backup / images） |
| 2 | 内置手册 | 自动导入 90 条，归入"视觉风格分类"根目录 |
| 3 | 主界面 | 三列导航可悬停选中，详情正常显示 |
| 4 | 复制 | 复制全部/中文/英文 均可粘贴 |
| 5 | 快速新建 | 悬停锁定 + 保存成功 |
| 6 | 导入导出 | JSON/Excel/HTML 各导出一份并重新导入 |
| 7 | 热键 | Ctrl+Shift+P 有效（或以管理员身份运行） |
| 8 | 托盘 | ESC 隐藏，托盘显示/退出正常 |
| 9 | 备份 | 重启后 `data\backup\` 出现带时间戳备份 |
| 10 | 重启 | 数据完整保留，不重复导入内置手册 |

> 历史教训（务必回归）：此前 EXE 曾出现"分类全空 + 悬停闪烁"（资源路径误拼）、"value None 颜色崩溃"等问题，均已修复；每次改代码后重新打包必须回归以上 10 项。

---

## 五、发布到 GitHub Releases

### 5.1 发布前检查

1. **版本号**：确认 `app/config.py` 的 `APP_VERSION`、`BUILTIN_MANUAL_VERSION` 符合本次发布；
2. **文档**：README、说明书、打包指南、需求规格 v2 已同步更新；
3. **自测**：`python -m app.database`、`python -m app.parser.md_parser`、`python -m app.backup`、`python app/main.py --smoke` 全部通过；
4. **数据**：确保 `data\`、`_selftest_out.txt`、`*.code-workspace` 等本地文件被 `.gitignore` 排除。

### 5.2 提交与打 Tag

```powershell
git add -A
git commit -m "feat: V0.1.0 正式发布（视觉风格分类 + 90条内置数据）"
git tag v0.1.0
git push origin main --tags
```

### 5.3 创建 Release（网页操作）

1. 打开 GitHub 仓库 → Releases → **Draft a new release**；
2. 选择标签 `v0.1.0`；
3. 标题：`PromptSprite v0.1.0`；
4. 说明：贴更新要点（新功能 / 修复 / 已知问题），参考《开发工作记录》；
5. 上传附件：`dist\PromptSprite.exe`（如需，附 `data\` 示例备份或示例 Excel 模板）；
6. 发布。

### 5.4 Release 说明模板

```markdown
## PromptSprite v0.1.0（2026-08-18）

### 新增
- "视觉风格分类"根目录，内置第007期手册 90 条风格提示词
- 领域↔一级分类多对一共享（视频/图像可共用分类）

### 修复
- 悬停切换分类时二级分类按钮残留
- 字段编号统一：⑧中文 / ⑨英文 / ⑩图像方案

### 使用
- 下载 PromptSprite.exe → 双击运行（首次自动建库并导入内置数据）
- 数据保存在 EXE 同目录 data\ 下
```

---

## 六、常见打包问题排查

| 现象 | 原因 | 解决 |
| ---- | ---- | ---- |
| EXE 启动后分类全空 | 内置手册未打进包 / 路径错误 | 检查 spec 的 `datas` 是否含 `app/resources/builtin_manual.md`；开发态核对 `config.builtin_manual_path()` |
| 提示缺少模块 | PyInstaller 漏打包动态导入 | 在 spec `hiddenimports` 补充（如 pystray、keyboard） |
| 热键无效 | 权限/杀软 | 管理员运行或加白名单（发布说明中注明） |
| 杀毒误报 | onefile 自解压特性 | 建议加白名单；可改用 `onedir` 模式规避误报（`build.py` 留扩展） |
| 打包体积过大 | onefile 打包全部依赖 | 正常 40-60MB；可用 UPX 压缩（可选，非必需） |

---

## 七、发布目录建议

```
PromptSprite/
├── app/                  # 源码
├── build/                # PyInstaller 配置（spec / bat / 图标生成）
├── Icons/                # 应用图标
├── docs/                 # 需求规格 / 施工方案 / 审核报告 / 说明书 / 打包指南
├── build.py              # 一键打包脚本
├── run.py                # 开发态启动器
├── requirements.txt
├── README.md
├── LICENSE（建议补充，如 MIT）
└── .gitignore
```

> 提示：`dist\`（EXE 产物）、`data\`（运行时数据）**不提交**到 git；通过 GitHub Releases 发布 EXE。
