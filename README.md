# AI-Translation

> 面向控制理论、机器人学与自动化领域的 Windows AI 翻译桌面工具。

[![Version](https://img.shields.io/badge/version-v1.1.4-426f68)](https://github.com/zzy00719/AI-Translation/releases/tag/v1.1.4)
[![Platform](https://img.shields.io/badge/platform-Windows-4d7972)](https://github.com/zzy00719/AI-Translation/releases/latest)
[![Python](https://img.shields.io/badge/python-3.11%2B-6b7f79)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-CC--BY--NC%204.0-796f62)](https://creativecommons.org/licenses/by-nc/4.0/)

AI-Translation 基于 PySide6 与 DeepSeek API，支持中英双向翻译、专业术语库、选中查词，以及在浏览器、Word、PDF 阅读器等软件中直接拖选文字进行实时翻译。

## 下载桌面版

### Windows v1.1.4

[**下载 AI-Translation-v1.1.4.exe**](https://github.com/zzy00719/AI-Translation/releases/download/v1.1.4/AI-Translation-v1.1.4.exe)

- 单文件桌面程序，无需安装 Python
- 文件大小约 66.3 MB
- SHA256：`E6AFE5D70057BE49B30E9A790AF4BECD3463F9189B8E8A102D14043E8B7A1DB9`
- 首次运行时可能出现 Windows SmartScreen 提示，这是未购买代码签名证书导致的

历史版本和发布说明请查看 [Releases](https://github.com/zzy00719/AI-Translation/releases)。

## v1.1.4 亮点

- **屏幕实时翻译**：打开开关后，可在其他软件中直接拖选可复制文字并自动翻译。
- **贴近且不遮挡原文**：译文弹窗优先显示在选区下方，空间不足时自动切换到上方。
- **紧凑半透明弹窗**：仅保留译文与“复制译文”按钮，减少对屏幕内容的遮挡。
- **选区生命周期同步**：文字保持选中时弹窗持续显示；单击外部取消选区后自动关闭。
- **自动识别翻译方向**：根据中英文字符自动选择中译英或英译中。
- **温和高对比度主题**：主窗口、设置和术语库统一为暖色、清晰的浅色界面。
- **输入自动翻译**：在主窗口停止输入约 600 ms 后自动发起翻译，也可使用按钮或快捷键。

## 功能

| 功能 | 说明 |
|---|---|
| 中英双向翻译 | 支持中文 ↔ 英文，针对控制算法、机器人学和自动化语境优化 |
| 屏幕实时翻译 | 在其他应用中拖选可复制文字，自动显示悬浮译文 |
| 智能弹窗避让 | 根据选区边界在原文上方或下方定位，不覆盖选中文字 |
| 自动语言检测 | 屏幕翻译时自动判断中英文方向 |
| 自定义术语库 | 翻译前匹配术语并注入 Prompt，保持专业表达一致 |
| 选中查词 | 在主窗口选中原文词语，异步显示多个义项 |
| CSV 导入导出 | 支持批量维护术语库 |
| API Key 安全存储 | 使用 Windows Credential Manager 保存，不写入项目文件 |

## 快速开始

1. 从 [Releases](https://github.com/zzy00719/AI-Translation/releases/tag/v1.1.4) 下载 `AI-Translation-v1.1.4.exe`。
2. 运行程序，首次启动时进入“设置”。
3. 填写 DeepSeek API Key，并点击“测试连接”。
4. 在主窗口输入或粘贴文本，程序会自动翻译。

### 使用屏幕实时翻译

1. 在主窗口顶部打开“屏幕实时翻译”开关。
2. 切换到浏览器、Word、记事本或 PDF 阅读器等软件。
3. 用鼠标拖选一段可复制文字。
4. 软件自动读取选区、识别语言方向并请求翻译。
5. 译文显示在选区下方；下方空间不足时显示在上方。
6. 点击“复制译文”可复制结果；在弹窗外单击取消选区后弹窗关闭。

屏幕实时翻译默认关闭。开启后，选中的文字会发送到当前配置的 DeepSeek API。

### 已知限制

- 屏幕实时翻译目前仅支持 Windows。
- 密码框、禁止复制的文档和权限高于本程序的管理员窗口可能无法捕获文字。
- 纯图片或扫描版 PDF 不包含可复制文字，需要先使用 OCR。
- 某些应用会自定义选区或剪贴板行为，可能导致捕获失败。

## 隐私与数据

- API Key 通过 Windows Credential Manager 保存，不写入仓库、配置文件或日志。
- 屏幕翻译仅在开关开启且用户完成拖选时读取选区。
- 为获取文字，程序会短暂触发复制操作，并在读取后恢复原剪贴板的全部 MIME 数据。
- 待翻译文本会发送给 DeepSeek API；请勿翻译不应发送到第三方服务的敏感内容。

## 快捷键

| 快捷键 | 功能 |
|---|---|
| `Ctrl + Enter` | 在主窗口手动触发翻译 |
| `Ctrl + Shift + C` | 复制主窗口译文 |
| `Ctrl + Q` | 退出应用 |

## 术语库

- **添加**：打开“术语库”并点击“添加”，或在翻译结果中通过右键菜单保存术语。
- **导入/导出**：CSV 使用 UTF-8 BOM，字段为 `source_term`、`target_term`、`domain`、`notes`。
- **自动去重**：来源术语与目标术语相同时跳过或更新已有记录。
- **打包版数据**：首次运行时，默认术语库会自动复制到 EXE 同目录的 `data/` 文件夹；已有用户数据不会被覆盖。

## 工作原理

### 主窗口翻译

```text
输入或粘贴文本
  → 600 ms 防抖 / 手动触发
  → 匹配自定义术语
  → 构建领域 Prompt
  → 调用 DeepSeek API
  → 显示译文与 Token 状态
```

### 屏幕实时翻译

```text
Windows 全局鼠标拖选
  → 记录完整选区边界
  → 备份剪贴板并发送 Ctrl+C
  → 读取选中文字并恢复剪贴板
  → 自动识别中英文方向
  → 后台线程调用 DeepSeek API
  → 在选区上方或下方显示悬浮译文
  → 取消选区后关闭弹窗
```

屏幕翻译使用请求编号确保只展示最新结果，并对最近的相同文本进行内存缓存。

## 技术栈

| 组件 | 技术 |
|---|---|
| 桌面界面 | PySide6 / Qt |
| 大模型接口 | DeepSeek API（OpenAI 兼容接口） |
| 全局选区监听 | Windows `WH_MOUSE_LL` 低级鼠标钩子 |
| 文本捕获 | Windows `SendInput` + Qt Clipboard |
| 凭据存储 | keyring / Windows Credential Manager |
| 配置管理 | QSettings |
| 打包 | PyInstaller 单文件模式 |
| 测试 | Python `unittest` + Qt offscreen |

## 项目结构

```text
AI-Translation/
├── main.py
├── build.py
├── requirements.txt
├── data/
│   └── glossary.json
├── src/
│   ├── version.py
│   ├── core/
│   │   ├── deepseek_client.py
│   │   ├── global_selection.py
│   │   ├── prompt_builder.py
│   │   └── translator.py
│   ├── models/
│   │   ├── config_manager.py
│   │   └── glossary_manager.py
│   ├── ui/
│   │   ├── glossary_dialog.py
│   │   ├── main_window.py
│   │   ├── settings_dialog.py
│   │   ├── styles.py
│   │   ├── translate_widget.py
│   │   └── translation_popup.py
│   └── utils/
│       └── credential_store.py
└── tests/
    └── test_screen_translation.py
```

## 开发运行

### 环境要求

- Windows 10 或 Windows 11
- Python 3.11+
- DeepSeek API Key

```powershell
git clone https://github.com/zzy00719/AI-Translation.git
Set-Location AI-Translation
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

### 运行测试

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m unittest discover -s tests -v
```

### 打包 Windows EXE

```powershell
python build.py
```

版本化程序输出到 `dist/AI-Translation-v1.1.4.exe`，同时生成便于本地使用的 `dist/AI-Translation.exe`。构建目录、`.spec` 和 `.exe` 文件不会提交到 Code 仓库；正式桌面程序通过 GitHub Releases 分发。

## 版本历史

### v1.1.4

- 新增屏幕实时翻译、选区生命周期与剪贴板恢复。
- 新增紧凑半透明译文弹窗和选区防遮挡定位。
- 新增自动方向判断、请求防串台和翻译缓存。
- 更新为温和、高对比度的暖色主题。
- 增加 7 项离线自动化测试并修复单文件打包数据初始化。

### v1.0.0

- 初始版本：中英翻译、自定义术语库和选中查词。

## License

[CC-BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)

## Author

Cheng-I Wu
