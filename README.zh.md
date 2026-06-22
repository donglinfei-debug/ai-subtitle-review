<div align="center">

# 🎬 AI 字幕校对工具

**音视频 → ASR → AI 语义审校 → 人工校对 → SRT 导出**

[![GitHub Stars](https://img.shields.io/github/stars/donglinfei-debug/ai-subtitle-review?style=flat-square&logo=github)](https://github.com/donglinfei-debug/ai-subtitle-review/stargazers)
[![GitHub Issues](https://img.shields.io/github/issues/donglinfei-debug/ai-subtitle-review?style=flat-square&logo=github)](https://github.com/donglinfei-debug/ai-subtitle-review/issues)
[![GitHub Forks](https://img.shields.io/github/forks/donglinfei-debug/ai-subtitle-review?style=flat-square&logo=github)](https://github.com/donglinfei-debug/ai-subtitle-review/forks)
[![License](https://img.shields.io/github/license/donglinfei-debug/ai-subtitle-review?style=flat-square)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg?style=flat-square&logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688.svg?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com/)

🌏 **语言 / Language**：[🇨🇳 中文](README.zh.md) | [🇬🇧 English](README.md)

</div>

---

一站式字幕工作台：上传音视频 → 阿里云通义听悟 fun-asr 自动识别 → DeepSeek AI 语义审校 → 三列对比界面人工校对 → 导出标准 SRT。**ASR + AI 审校 + 人工精修**全流程闭环。


## 📌 为什么要做这个工具？

**你需要给视频加字幕，但现有工具总差那么一点。**

- **语音识别工具**（剪映等）只出原文——同音字错误（"账户"写成"帐护"）需要逐行手工修正
- **纯手动校对**在文本编辑器里做，没有音频联动——你只能反复猜测原文到底说了什么
- **AI 审校工具**都是独立的 App——无法嵌入 ASR 流程，文件在不同工具间导来导去

**AI 字幕校对工具**把 ASR + AI 审校 + 人工校对整合到一个闭环工作台。一次上传，音视频联动校对，直出 SRT。

## 🏗️ 架构总览

```mermaid
flowchart TB
    subgraph Client["🖥️ 前端 (原生 JS)"]
        UI[index.html / style.css]
        APP[app.js · editor.js · player.js]
    end

    subgraph Server["⚙️ 后端 (FastAPI)"]
        SRV[server.py<br/>文件上传 · 任务管理 · 静态服务]
        GEN[subtitle_generator.py<br/>ASR 引擎 · fun-asr API · SRT 构建]
        REV[subtitle_reviewer.py<br/>DeepSeek 集成 · 问题标记]
        EXT[audio_extractor.py<br/>ffmpeg 封装 · 格式检测]
        UT[utils.py<br/>任务 ID · 临时目录 · 清理]
    end

    subgraph External["🌐 外部 API"]
        FUN[阿里云 fun-asr<br/>语音识别]
        DEEP[DeepSeek API<br/>语义审校]
        FF[ffmpeg<br/>音频提取]
    end

    UI <--> SRV
    APP <--> SRV
    SRV --> EXT --> FF
    SRV --> GEN --> FUN
    SRV --> REV --> DEEP
    SRV --> UT

    style UI fill:#6366f1,color:#fff,stroke:none
    style APP fill:#6366f1,color:#fff,stroke:none
    style SRV fill:#0ea5e9,color:#fff,stroke:none
    style GEN fill:#0ea5e9,color:#fff,stroke:none
    style REV fill:#0ea5e9,color:#fff,stroke:none
    style EXT fill:#0ea5e9,color:#fff,stroke:none
    style UT fill:#0ea5e9,color:#fff,stroke:none
    style FUN fill:#f59e0b,color:#fff,stroke:none
    style DEEP fill:#f59e0b,color:#fff,stroke:none
    style FF fill:#10b981,color:#fff,stroke:none
```

## ✨ 核心亮点

| # | 亮点 | 说明 |
|:--|:-----|:------|
| 1 | **全流程闭环** | 上传 → ASR → AI 审校 → 人工校对 → 导出，一个页面完成 |
| 2 | **AI 语义审校** | DeepSeek 自动检测同音字错误、STT 误识、语义不通 |
| 3 | **音视频联动** | 播放器 + 字幕高亮，点击字幕跳转对应音频位置 |
| 4 | **三列对比界面** | 原始字幕 / 导航 / AI 优化结果同屏对比 |
| 5 | **直出 SRT** | 校对完成一键导出标准 SRT 格式 |

## 📦 系统要求

| 要求 | 最低 | 推荐 |
|:-----|:-----|:------|
| **Python** | 3.10 | 3.11+ |
| **内存** | 1 GB | 4 GB+ |
| **ffmpeg** | 已安装 | 最新版 |
| **API Key** | fun-asr + DeepSeek | — |
| **操作系统** | Windows / macOS / Linux | — |

## 🚀 快速开始

```bash
# 1. 克隆
git clone https://github.com/donglinfei-debug/ai-subtitle-review.git
cd ai-subtitle-review

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置 API Key
cp .env.example .env
# 编辑 .env，填入 ALIBABA_API_KEY 和 DEEPSEEK_API_KEY

# 4. 启动
python backend/server.py
# 打开 http://localhost:8015
```

## 📁 项目结构

```
ai-subtitle-review/
├── backend/
│   ├── server.py              # FastAPI 入口
│   ├── subtitle_generator.py  # fun-asr 引擎
│   ├── subtitle_reviewer.py   # DeepSeek 审校
│   ├── audio_extractor.py     # ffmpeg 提取
│   └── utils.py
├── frontend/
│   ├── index.html
│   └── css/js/                # 主逻辑、编辑器、播放器
├── .env.example
├── requirements.txt
└── README.md / README.zh.md
```

## 💻 技术栈

| 层级 | 技术 |
|:-----|:-----|
| **后端框架** | Python FastAPI |
| **语音识别** | 阿里云通义听悟 fun-asr |
| **AI 审校** | DeepSeek API |
| **音频处理** | ffmpeg |
| **前端** | 原生 JavaScript（零依赖） |

## ⚙️ 配置说明

| 变量 | 说明 |
|:-----|:-----|
| `ALIBABA_API_KEY` | 阿里云 DashScope Key（fun-asr） |
| `DEEPSEEK_API_KEY` | DeepSeek API Key（语义审校） |

## ❓ 常见问题

**支持哪些音视频格式？**
MP4、AVI、MKV、MOV、FLV、MP3、WAV、M4A 等常见格式。底层使用 ffmpeg，ffmpeg 能读的都能处理。

**需要同时配置 fun-asr 和 DeepSeek 两个 API Key 吗？**
是的。fun-asr（阿里云通义听悟）负责语音识别，DeepSeek 负责语义审校，两者都需要。

**支持离线使用吗？**
目前不支持。fun-asr 和 DeepSeek 均为云端 API。离线 Whisper 引擎已在路线图中。

**AI 审校准确率如何？**
DeepSeek 能识别大多数同音字错误和断句问题，以红色标记待修项，最终由人工确认。

## 📄 许可证

MIT License © 2026 Ryan Dong

## 🌟 Star 历史

[![Star History Chart](https://api.star-history.com/svg?repos=donglinfei-debug/ai-subtitle-review&type=Date)](https://star-history.com/#donglinfei-debug/ai-subtitle-review&Date)



## 👤 关于作者

**Ryan Dong** — AI 产品经理 & 全栈开发者

我在 AI 能力与生产级软件之间架桥。工作覆盖全栈：从 AI 驱动的产品功能设计、LLM API 集成，到模块化的后端服务和干净、文档完整的代码交付。

| 角色 | 专注领域 |
|:-----|:---------|
| 🧠 **AI 产品经理** | 产品策略、AI 功能设计、Prompt 工程、模型选型 |
| 💻 **全栈开发者** | Python、FastAPI、Google Apps Script、自动化管线、API 集成 |

本仓库是我个人工具箱的一部分——一个不断增长的、解决实际自动化问题的模块集合。每个项目设计为独立可用、易于集成到更大的系统中。

📬 **donglinfei@gmail.com** — 欢迎商务合作、技术交流和招聘联系。

## 📬 联系方式

Ryan Dong — donglinfei@gmail.com
