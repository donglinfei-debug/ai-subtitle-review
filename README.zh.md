# 🎬 AI 字幕校对工具

> 音视频 → 自动语音识别 → AI 语义审校 → 人工校对 → 导出 SRT

---

## 📖 项目简介

### 痛点

制作双语字幕或处理音视频转写时，现有方案的流程通常是割裂的：

- **语音识别（ASR）工具**只出原始文本，同音字错误、断句混乱需要逐行手动修正
- **纯手动校对**效率极低，缺少音视频联动定位
- **AI 审校工具**多为独立应用，无法嵌入现有工作流

### 解决方案

一站式字幕工作台：上传音视频 → 阿里云通义听悟 fun-asr 自动识别 → DeepSeek 语义审校标记问题 → 三列对比界面人工校对 → 导出 SRT。**ASR + AI 审校 + 人工精修**全流程闭环。

### 目标用户

- 视频创作者 / 自媒体人 — 需要快速生成带时间轴的字幕
- 翻译/本地化从业者 — 处理音视频转写 + AI 预审，降低人工成本
- 播客制作者 — 将音频转为文字稿 + 字幕

---

## ✨ 核心亮点

| # | 亮点 | 说明 |
|:--|:-----|:------|
| 1 | **全流程闭环** | 上传 → ASR → AI 审校 → 人工校对 → 导出，一个页面完成 |
| 2 | **AI 语义审校** | DeepSeek 自动检测同音字错误、STT 误识、语义不通等问题 |
| 3 | **音视频联动** | 播放器 + 字幕高亮联动，点击字幕跳转到对应音频位置 |
| 4 | **三列对比界面** | 原始字幕 / 导航 / AI 优化结果同屏对比，高效修订 |
| 5 | **直出 SRT** | 校对完成一键导出标准 SRT 格式，可直接导入剪辑软件 |

---

## 🏗️ 系统架构

```
┌──────────┐   ┌────────────┐   ┌───────────┐   ┌──────────┐
│ 音视频文件 │→│ 音频提取    │→│ fun-asr   │→│ SRT 字幕  │
│ (MP4/MP3) │   │ (ffmpeg)   │   │ 语音识别   │   │ 原始结果  │
└──────────┘   └────────────┘   └───────────┘   └──────────┘
                                                      │
                                                      ▼
┌──────────┐   ┌────────────┐   ┌───────────┐
│ SRT 导出  │←│ 人工校对    │←│ DeepSeek  │
│ (标准格式) │   │ (三列界面)  │   │ 语义审校   │
└──────────┘   └────────────┘   └───────────┘
```

### 技术栈

| 层级 | 技术 | 选型理由 |
|:-----|:-----|:---------|
| **后端框架** | Python FastAPI | 轻量、高性能、异步支持好 |
| **语音识别** | 阿里云通义听悟 fun-asr | 中文识别准确率高，支持长音频 |
| **AI 审校** | DeepSeek API | 性价比高，中文语义理解出色 |
| **音频处理** | ffmpeg | 行业标准，支持几乎所有音视频格式 |
| **前端** | 原生 JavaScript | 零依赖，即开即用，无需构建 |

---

## 🚀 快速开始

### 环境要求

- Python 3.10+
- ffmpeg（加入系统 PATH）
- 阿里云 DashScope API Key（[免费开通](https://dashscope.aliyun.com/)）
- DeepSeek API Key（[注册获取](https://platform.deepseek.com/)）

### 安装

```bash
# 1. 克隆仓库
git clone https://github.com/donglinfei-debug/ai-subtitle-review.git
cd ai-subtitle-review

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env，填入你的 API Key
```

### 运行

```bash
# 方式一：一键启动（Windows）
start.bat

# 方式二：手动启动
python backend/server.py
```

打开浏览器访问 **http://localhost:8015**

---

## 📸 使用演示

| 步骤 | 截图 |
|:-----|:-----|
| 主界面概览 | ![主界面](docs/screenshots/2026-06-19_201623.jpg) |
| 选择文件并处理 | ![处理界面](docs/screenshots/screenshot_preview.png) |
| AI 审校结果 | ![审校界面](docs/screenshots/screenshot_final.png) |
| 人工校对导出 | ![校对界面](docs/screenshots/screenshot_final2.png) |

### 使用流程

1. **选择文件** — 支持 MP4/AVI/MKV/MOV/FLV/MP3/WAV/M4A 等常见格式
2. **开始处理** — 自动提取音频 → 阿里云 fun-asr 语音识别 → 生成 SRT
3. **LLM 审校** — 点击「LLM 审校」按钮，DeepSeek 自动检测问题，红色标记待修项
4. **逐条修订** — 导航按钮跳转问题位置，音频回放辅助判断，提交修订
5. **导出 SRT** — 一键导出标准 SRT 格式，可直接用于剪辑软件

---

## ⚙️ 配置说明

| 环境变量 | 说明 | 默认值 |
|:---------|:-----|:-------|
| `ALIBABA_API_KEY` | 阿里云 DashScope API Key（fun-asr 语音识别） | — |
| `DASHSCOPE_API_KEY` | 同上（兼容别名） | — |
| `DEEPSEEK_API_KEY` | DeepSeek API Key（语义审校） | — |

> 至少设置 `ALIBABA_API_KEY` 和 `DEEPSEEK_API_KEY` 两项。

---

## 📁 项目结构

```
ai-subtitle-review/
├── backend/
│   ├── server.py              # FastAPI 后端服务
│   ├── subtitle_generator.py  # 字幕生成（fun-asr 引擎）
│   ├── subtitle_reviewer.py   # DeepSeek 语义审校
│   ├── audio_extractor.py     # 音视频 → MP3 提取
│   └── utils.py               # 工具函数
├── frontend/
│   ├── index.html             # 主页面
│   ├── css/style.css          # 布局样式（自包含）
│   └── js/
│       ├── app.js             # 主逻辑
│       ├── editor.js          # 字幕编辑器
│       └── player.js          # 音频播放器
├── docs/screenshots/          # 使用截图
├── temp/                      # 临时文件（已 gitignore）
├── .env.example               # 配置模板
├── .gitignore
├── LICENSE                    # MIT
├── requirements.txt
├── start.bat                  # Windows 一键启动
└── README.md                  # 本文档（英文）
```

---

## 🧪 测试

```bash
# 后端 CLI 测试：直接对音频文件生成字幕
python backend/subtitle_generator.py 你的音频文件.mp3

# 后端 CLI 测试：对 SRT 文件执行 AI 审校
python backend/subtitle_reviewer.py 你的字幕.srt
```

---

## 🛣️ Roadmap

- [x] 音视频上传 + fun-asr 语音识别
- [x] DeepSeek AI 语义审校
- [x] 三列对比人工校对界面
- [x] SRT 导出
- [ ] 批量处理多个文件
- [ ] Whisper 本地识别引擎（离线模式）
- [ ] 字幕翻译功能
- [ ] 多语言字幕支持

---

## 📄 许可证

MIT License © 2026 Ryan Dong

---

## 📬 联系方式

Ryan Dong — donglinfei@gmail.com

> LinkedIn | Website — Coming Soon
