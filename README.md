# 📋 Todo Extractor — 待办提取器

从钉钉聊天记录、浙大学术数据中，用 AI 自动提取待办事项的 Windows 桌面工具。

> ⚠️ **仅支持 Windows** — 钉钉数据源依赖 Windows 本地路径，暂不支持 macOS / Linux。

## 功能

| 数据源 | 方式 | 说明 |
|--------|------|------|
| 📱 钉钉 | 自动读取 | 从本地数据读取聊天内容 |
| 🎓 浙大学术 | 自动拉取 | 考试安排、作业 DDL、课程活动 |

## 支持的模型

| 提供商 | 模型示例 |
|--------|----------|
| [Anthropic Claude](https://console.anthropic.com) | claude-sonnet-4-6, claude-opus-4-8, claude-haiku-4-5 |
| [OpenAI](https://platform.openai.com) | gpt-4o, gpt-4o-mini, gpt-4.1 |
| [DeepSeek](https://platform.deepseek.com) | deepseek-chat, deepseek-reasoner |
| [Google Gemini](https://aistudio.google.com) | gemini-2.5-flash, gemini-2.5-pro |
| 通义千问 (Qwen) | qwen-turbo, qwen-plus, qwen-max |
| 智谱 (GLM) | glm-4-plus, glm-4-flash |
| Moonshot / 零一 | moonshot-v1, yi-lightning |
| 任意 OpenAI 兼容服务 | 自定义 Base URL + 模型名 |

## 快速开始

### 安装

```bash
pip install -r requirements.txt
python main.py
```

### 首次使用

1. **设置 API Key** — 在设置页选择提供商并填入 API Key
2. **检查数据源** — 在数据源页确认钉钉 / 浙大可用
3. **开始分析** — 选择时间范围，点击开始

> 💡 **浙大学术用户须知**：zju-scholar 需单独安装（`pip install zju-scholar`），安装后需在设置页登录浙大统一认证。

### 打包为 .exe

```bash
python build_exe.py
```

生成 `dist/TodoExtractor.exe`，无需 Python 环境即可运行。

## 项目结构

```
todo-extractor/
├── main.py                  # 入口
├── config.py                # 配置管理
├── engine/
│   ├── analyzer.py          # LLM 分析引擎
│   └── models.py            # 数据模型
├── adapters/
│   ├── dingtalk.py          # 钉钉适配器
│   └── zju_scholar.py       # 浙大学术适配器
├── gui/
│   ├── main_window.py       # 主窗口
│   ├── styles.py            # QSS 样式
│   └── pages/               # 各页面
├── build_exe.py             # 打包脚本
└── requirements.txt
```

## 技术栈

- **GUI**: PySide6 (Qt for Python)
- **AI 分析**: Anthropic / OpenAI / DeepSeek / Gemini / OpenAI 兼容 API
- **浙大学术**: zju-scholar
