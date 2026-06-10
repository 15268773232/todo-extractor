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

## 环境要求

- **操作系统**: Windows 10 / 11
- **Python**: 3.9+
- **钉钉**（可选）: 需安装并登录钉钉 PC 版，自动读取本地聊天记录
- **浙大学术**（可选）: 需安装 `zju-scholar`（`pip install zju-scholar`）

## 快速开始

```bash
# 1. 下载项目
git clone https://github.com/你的用户名/todo-extractor.git
cd todo-extractor

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行
python main.py
```

### 首次使用

1. **设置 API Key** — 打开软件 → 左侧「设置」→ 选择提供商（如 DeepSeek）→ 填入 API Key → 保存
2. **检查数据源** — 左侧「数据源」确认钉钉/浙大显示"就绪"（钉钉需要已登录 PC 版）
3. **开始分析** — 回到首页或「分析」页，选时间范围，点开始

### 打包为 .exe（可选）

```bash
pip install pyinstaller
python build_exe.py
```

生成 `dist/TodoExtractor.exe`，无需 Python 环境即可双击运行。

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

## 致谢

本项目的部分功能参考了以下开源项目：

- **[zju-scholar](https://github.com/)** — 浙大学术数据提取工具，本项目中的浙大学术适配器基于此实现
- **钉钉本地数据库解密** — 参考了社区中关于钉钉 V3 版本 AES-ECB 解密的分析成果
- 感谢所有开源社区的贡献者和知识分享者
