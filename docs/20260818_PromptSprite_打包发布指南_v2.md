# PromptSprite（提示精灵）打包发布指南（V2.0 修订版）

> 版本：V2.0（2026-08-18）
> 前版：V1.0（2026-08-18《20260818_PromptSprite_打包发布指南.md》）
> 修订：补充 EXE 数据目录隔离说明（第 010 条实测教训）、打包态 `--smoke` 说明、README/License 同步要求、产物验证清单更新。

---

## 一、前置要求

| 项目 | 要求 |
| ---- | ---- |
| 操作系统 | Windows 10/11（必须用 Windows 打包 Windows EXE） |
| Python | 3.10+（项目在 3.12 验证） |
| 依赖 | `requirements.txt`（customtkinter/Pillow/pyperclip/openpyxl/keyboard/pystray/python-dateutil） |

---

## 二、一键打包（推荐）

在项目根目录执行：

```powershell
python build.py
```

自动 5 步：安装/校验 pyinstaller → 安装依赖 → 由 `Icons/PSicon.png` 生成 `build/app.ico` → PyInstaller（onefile + windowed）→ 校验 `dist\PromptSprite.exe` 并显示大小。

- 优先使用 `.venv` 的 Python 打包；无 `.venv` 用当前解释器；
- 备用入口：`build\build.bat`（纯 ASCII，双击或执行）。

---

## 三、PyInstaller 配置要点（build/PromptSprite.spec）

| 配置 | 值 | 说明 |
| ---- | ---- | ---- |
| 模式 | onefile | 单文件 EXE |
| console | False（windowed） | 无控制台窗口 |
| 图标 | build/app.ico | 由 Icons/PSicon.png 生成 |
| datas | `app/resources/builtin_manual.md`、`Icons/PSicon.png` | 内嵌资源（打包态经 `sys._MEIPASS` 读取） |

**路径规则（app/config.py）**：
- 打包态：资源读 `sys._MEIPASS`；**数据写入 EXE 同目录 `data\`**；
- 开发态：资源读 `app/resources\`；数据写入项目根 `data\`。

> ⚠️ **V2 新增重点（第 010 条实测教训）**：开发态与 EXE 态的 `data\` 目录**相互独立**。EXE 不携带任何数据，首次运行自动建库并导入内置手册（90 条，归入"视觉风格分类"）。若需把开发态数据带入 EXE，请用 **JSON 导出/导入**，或退出 EXE 后手动复制 `prompts.db`（复制前先备份目标库）。

---

## 四、打包后验证清单（10 项，必测）

| # | 验证项 | 预期 |
| - | ---- | ---- |
| 1 | 首次运行 | 自动生成 EXE 旁 `data\`（prompts.db/backup/images） |
| 2 | 内置数据 | 自动导入 90 条，归入"视觉风格分类" |
| 3 | 导航 | 三列悬停选中正常、高亮正常 |
| 4 | 详情显隐 | 视觉风格分类/视频/图像 9 字段全显示；计算机编程等隐藏 ③-⑦ |
| 5 | 提示词高度 | 有内容默认 6 行可见；"展开"自适应高度；无内容 1 行 |
| 6 | 复制 | 复制全部/中文/英文 可粘贴 |
| 7 | 快速新建 | 悬停锁定 + 保存成功，不打断主窗口 |
| 8 | 导入导出 | JSON/Excel/HTML 各导出并重新导入（计数一致） |
| 9 | 热键/托盘 | Ctrl+Shift+P 有效（或管理员）；ESC 隐藏、托盘恢复 |
| 10 | 备份/重启 | 重启后 `data\backup\` 有新备份，数据完整不重复导入 |

> 说明：打包态 `--smoke` 自动退出参数在 windowed 单文件 EXE 下不生效（第 010 条实测），自动化冒烟请使用开发态 `python app/main.py --smoke`；EXE 正常使用不受影响。

---

## 五、发布到 GitHub Releases

### 5.1 发布前检查
1. 版本号：`config.py` 的 `APP_VERSION` / `BUILTIN_MANUAL_VERSION` 确认；
2. 文档同步：README、说明书 V2、需求规格 V3、打包指南 V2 已更新；**README 文档索引指向最新版**；
3. 自测：`python -m app.self_test` 全过；
4. 清理：`data\`、`*.code-workspace`、`_selftest_out.txt` 等已被 `.gitignore` 排除；
5. LICENSE：建议补充（MIT，README 已标注占位）。

### 5.2 提交与 Tag

```powershell
git add -A
git commit -m "feat: V1.1 发布（P0/P1/P2 修复 + 详情字段显隐 + 提示词自适应高度）"
git tag v1.1.0
git push origin main --tags
```

### 5.3 创建 Release
1. 仓库 → Releases → Draft a new release；
2. 选标签、写版本说明（新功能/修复/已知问题，参考开发工作记录）；
3. 上传附件：`dist\PromptSprite.exe`；
4. 发布。

### 5.4 Release 说明模板（V1.1）

```markdown
## PromptSprite v1.1.0（2026-08-18）

### 新增
- 详情字段按根目录动态显隐（计算机编程等根目录隐藏 ③-⑦，突出提示词）
- 提示词文本框默认 6 行可见，"展开"后按内容自适应高度、无空白行
- 统一自测入口 python -m app.self_test

### 修复
- 内置手册升级不再清空用户数据（非破坏性合并）
- 悬停切换残留、JSON 重复导入分类重复、图片越界读写、批量导入性能等
- 数据库自测断言过期

### 使用
- 下载 PromptSprite.exe → 双击运行（首次自动建库导入内置数据）
- 数据保存在 EXE 同目录 data\ 下；迁移请用 JSON 导出/导入
```

---

## 六、常见问题排查

| 现象 | 原因/解决 |
| ---- | ---- |
| EXE 启动后分类全空 | 内置手册未打进包（检查 spec datas）或首次未导入（看是否被旧 data 干扰） |
| EXE 与源码数据不一致 | 两者 `data\` 目录独立；用 JSON 导出/导入迁移（§三） |
| 缺少模块 | spec `hiddenimports` 补充（pystray/keyboard 等） |
| 热键无效 | 管理员/白名单 |
| 杀毒误报 | onefile 自解压特性；加白名单或改用 onedir |
| 打包体积 | 正常 20~25MB（当前 21.7MB）；UPX 可选 |

---

## 七、发布目录建议

```
PromptSprite/
├── app/                  # 源码
├── build/                # PyInstaller 配置
├── Icons/                # 应用图标
├── docs/                 # 需求规格V3/审核报告V2/说明书V2/打包指南V2/施工方案
├── build.py / run.py / requirements.txt / README.md / LICENSE(建议)
└── .gitignore
```

> `dist\`（EXE 产物）、`data\`（运行时数据）不提交 git；EXE 通过 GitHub Releases 发布。
