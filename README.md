# AI-Translation

面向**控制理论与机器人学**领域的专业 AI 翻译工具。基于 DeepSeek 大模型 API，支持中英双向翻译、自定义术语库、选中查词（多义项）等功能。

## 功能

| 功能 | 说明 |
|---|---|
| **中英双向翻译** | 支持中文 ↔ 英文双向，针对控制算法、机器人学、自动化领域优化 |
| **术语一致性** | 自定义术语库，翻译时自动匹配并注入 Prompt，确保专业术语翻译一致 |
| **选中查词** | 选中原文任意词语，自动显示该词的多个义项（含领域语境标注） |
| **屏幕实时翻译** | 开启开关后，在其他软件中拖选文字，译文自动显示在选区末端旁边 |
| **术语库管理** | 应用内 CRUD，支持 CSV 导入/导出 |
| **API Key 安全存储** | 使用 Windows Credential Manager 加密存储，非明文 |

## 技术栈

| 组件 | 技术 |
|---|---|
| GUI 框架 | PySide6（Qt 官方 Python 绑定） |
| LLM API | DeepSeek API（OpenAI 兼容接口） |
| 加密存储 | Windows Credential Manager（keyring） |
| 配置管理 | QSettings |
| 术语库 | JSON 文件 + CSV 导入导出 |
| 打包 | PyInstaller（单文件 .exe） |

## 项目结构

```
AI-Translation/
├── main.py                     # 入口
├── build.py                    # PyInstaller 打包脚本
├── requirements.txt            # Python 依赖
├── src/
│   ├── ui/
│   │   ├── main_window.py      # QMainWindow 主窗口 + TranslateWorker/WordMeaningWorker 线程
│   │   ├── translate_widget.py # 翻译面板（双栏布局、选中查词防抖）
│   │   ├── glossary_dialog.py  # 术语库管理对话框
│   │   ├── settings_dialog.py  # API 设置对话框
│   │   └── styles.py           # 全局 QSS 深色主题
│   ├── core/
│   │   ├── translator.py       # 翻译编排器（术语匹配 → Prompt 构建 → API 调用）
│   │   ├── deepseek_client.py  # DeepSeek API 封装
│   │   └── prompt_builder.py   # System Prompt 构建 + 术语注入 + 多义项/单词模式检测
│   ├── models/
│   │   ├── glossary_manager.py # 术语库 CRUD + CSV 导入导出 + 文本匹配
│   │   └── config_manager.py   # QSettings 配置管理
│   └── utils/
│       └── credential_store.py # Windows Credential Manager 封装
├── data/
│   └── glossary.json           # 默认术语库（7 条控制/机器人术语）
└── resources/                  # 图标等资源（可选）
```

## 架构

### 数据流

```
用户输入文本
    → 选择语言方向（中→英 / 英→中）
    → 点击翻译 (Ctrl+Enter)
    → glossary_manager 扫描输入，匹配术语
    → prompt_builder 构建 System Prompt（领域背景 + 匹配术语 + 多义项策略）
    → deepseek_client 调用 DeepSeek API
    → 译文显示在右侧输出区
    → 选中译文词汇 → 右键 → 存入术语库
```

### 翻译策略

- **长文本**：直译模式，保留公式/代码/格式
- **单词/短词**（中文 ≤6 字，英文 ≤3 词）：自动切换多义项模式，列出所有常见译法
- **术语注入**：扫描输入文本，将匹配的 glossary 术语注入 System Prompt 作为首选翻译

### 选中查词

```
选中原文词语（≥2 字符）
    → 400ms 防抖
    → WordMeaningWorker 异步查询 API
    → Tooltip 显示多义项（含语境标注）
    → 取消选中 → Tooltip 立即消失
```

## 安装与运行

### 环境要求

- Windows 11
- Python 3.11+
- DeepSeek API Key（[获取](https://platform.deepseek.com/)）

### 开发运行

```bash
git clone <repo-url>
cd AI-Translation

# 创建虚拟环境（推荐）
python -m venv venv
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 启动
python main.py
```

### 打包为 .exe

```bash
python build.py
# 产物: dist/AI-Translation.exe  (~66 MB)
```

将 `dist/AI-Translation.exe` 复制到任意目录，确保同目录下有 `data/` 文件夹即可运行。

## 依赖

```
PySide6 >= 6.6.0          # GUI 框架
openai >= 1.30.0          # DeepSeek API（OpenAI 兼容）客户端
keyring >= 24.0.0         # Windows Credential Manager 封装
pyinstaller >= 6.0.0      # .exe 打包
```

## 使用说明

1. 首次启动会弹出 API Key 设置对话框，填入 DeepSeek API Key（`sk-...`），点击"测试连接"
2. 输入待翻译文本，选择语言方向（中→英 / 英→中）
3. 按 `Ctrl+Enter` 或点击"翻译"按钮
4. 译文显示在右侧；选中左侧原文中任意词语可自动查看多义项
5. 右键可将选中文本存入术语库

### 屏幕实时翻译

1. 先在“设置”中配置可用的 DeepSeek API Key
2. 打开主界面顶部的“屏幕实时翻译”开关
3. 在浏览器、Word、记事本或 PDF 阅读器等软件中用鼠标拖选文字
4. 软件会自动识别中英文方向，并在鼠标松开位置旁显示译文
5. 只要文字保持选中，悬浮译文就会一直显示；在弹窗外单击取消选区后自动关闭
6. 悬浮窗只显示译文与复制按钮，尽量减少对原屏幕内容的遮挡

屏幕实时翻译默认关闭。开启后，选中文字会发送到当前配置的 DeepSeek API。
密码框、禁止复制的文档、纯图片文字，以及权限高于本软件的管理员窗口可能无法捕获。

### 快捷键

| 快捷键 | 功能 |
|---|---|
| `Ctrl + Enter` | 触发翻译 |
| `Ctrl + Shift + C` | 复制译文 |
| `Ctrl + Q` | 退出 |

### 术语库

- **添加**：术语库对话框 → "添加"按钮；或在翻译后选中词语 → 右键 → "存入术语库"
- **导入/导出**：支持 CSV（UTF-8 BOM，列: source_term, target_term, domain, notes）
- **自动去重**：source_term + target_term 相同时跳过或更新

## Token 消耗

使用 DeepSeek deepseek-chat（$0.14/1M input，$0.28/1M output）：

| 操作 | Token/次 | 成本/次 |
|---|---|---|
| 翻译段落（~200 字） | ~1,000 | ~$0.00017（≈ 0.001 元） |
| 选中查词 | ~330 | ~$0.00006（≈ 0.0004 元） |
| **月估算**（50 翻译 + 100 查词/天） | — | **~$0.44（≈ 3.2 元）** |

## License

CC-BY-NC 4.0

## Author

Cheng-I Wu
