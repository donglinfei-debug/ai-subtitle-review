#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""字幕校对工具 — FastAPI 后端服务"""

import json
import os
import sys
import threading
from pathlib import Path

import shutil

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# 确保能找到同目录模块
sys.path.insert(0, str(Path(__file__).resolve().parent))

from audio_extractor import extract_audio, is_supported
from subtitle_generator import generate_subtitles
from subtitle_reviewer import review_subtitles, ReviewError
from utils import gen_task_id, task_dir, cleanup_task

app = FastAPI(title="字幕校对工具")

# 挂载前端静态文件
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="frontend")

# ── 任务状态存储（内存） ──
tasks: dict[str, dict] = {}


class ProcessRequest(BaseModel):
    filepath: str


class SaveRequest(BaseModel):
    task_id: str
    srt_content: str


# ── API ──


@app.get("/")
def index():
    """首页 → 重定向到前端"""
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "字幕校对工具后端运行中"}


@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """Step 1 (新): 上传文件 → 保存到临时目录 → 后台开始处理"""
    if not file.filename:
        raise HTTPException(400, "未选择文件")

    suffix = Path(file.filename).suffix.lower()
    supported = {".mp4", ".avi", ".mkv", ".mov", ".flv", ".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac"}
    if suffix not in supported:
        raise HTTPException(400, f"不支持的文件格式: {suffix}")

    task_id = gen_task_id()
    tdir = task_dir(task_id)

    # 保存上传文件
    upload_path = tdir / f"原始文件{suffix}"
    content = await file.read()
    upload_path.write_bytes(content)

    filepath = str(upload_path)

    # 初始化任务
    tasks[task_id] = {
        "status": "processing",
        "progress": "初始化...",
        "filepath": filepath,
        "audio_path": None,
        "srt": None,
        "segments": None,
        "reviews": None,
        "duration": 0,
        "count": 0,
        "error": None,
    }

    # 后台异步处理
    def _process():
        try:
            _do_process(task_id, filepath, tdir)
        except Exception as e:
            import traceback
            tasks[task_id]["status"] = "error"
            tasks[task_id]["error"] = f"{type(e).__name__}: {e}\n{traceback.format_exc()}"

    thread = threading.Thread(target=_process, daemon=True)
    thread.start()

    return {"task_id": task_id, "status": "processing"}


@app.post("/api/process")
def process_file(req: ProcessRequest):
    """Step 1 (旧): 提交文件路径 → 后台开始处理"""
    filepath = os.path.abspath(req.filepath)

    if not os.path.exists(filepath):
        raise HTTPException(400, f"文件不存在: {filepath}")
    if not is_supported(filepath):
        raise HTTPException(400, f"不支持的文件格式: {Path(filepath).suffix}")

    task_id = gen_task_id()
    tdir = task_dir(task_id)

    tasks[task_id] = {
        "status": "processing",
        "progress": "初始化...",
        "filepath": filepath,
        "audio_path": None,
        "srt": None,
        "segments": None,
        "reviews": None,
        "duration": 0,
        "count": 0,
        "error": None,
    }

    def _process():
        try:
            _do_process(task_id, filepath, tdir)
        except Exception as e:
            import traceback
            tasks[task_id]["status"] = "error"
            tasks[task_id]["error"] = f"{type(e).__name__}: {e}\n{traceback.format_exc()}"

    thread = threading.Thread(target=_process, daemon=True)
    thread.start()

    return {"task_id": task_id, "status": "processing"}


def _do_process(task_id: str, filepath: str, tdir: Path):
    """后台执行音视频 → MP3 → SRT（不做 LLM 审校）"""
    t = tasks[task_id]

    # 1. 提取 / 转码为 MP3
    t["progress"] = "正在提取音频..."
    audio_path = str(tdir / "audio.mp3")
    extract_audio(filepath, audio_path)
    t["audio_path"] = audio_path

    # 2. 生成字幕
    t["progress"] = "正在生成字幕（阿里云通义听悟 fun-asr）..."
    result = generate_subtitles(audio_path)
    t["srt"] = result["srt"]
    t["segments"] = result["segments"]
    t["duration"] = result["duration"]
    t["count"] = result["count"]
    t["reviews"] = None  # 审校尚未执行

    # 3. 字幕完成，等待用户触发审校
    t["status"] = "subtitle_done"
    t["progress"] = "字幕生成完成，等待审校"

    # 清理临时上传文件
    try:
        if str(filepath) != audio_path:
            os.remove(filepath)
    except Exception:
        pass


@app.get("/api/status/{task_id}")
def get_status(task_id: str):
    """Step 2: 轮询处理进度"""
    t = tasks.get(task_id)
    if not t:
        raise HTTPException(404, "任务不存在")
    return {
        "status": t["status"],
        "progress": t.get("progress", ""),
        "error": t.get("error"),
    }


@app.get("/api/result/{task_id}")
def get_result(task_id: str):
    """Step 3: 获取处理结果（SRT + 审校标记 + 音频路径）"""
    t = tasks.get(task_id)
    if not t:
        raise HTTPException(404, "任务不存在")
    if t["status"] == "error":
        raise HTTPException(500, t.get("error", "处理失败"))
    if t["status"] not in ("completed", "subtitle_done"):
        raise HTTPException(400, "处理尚未完成")

    return {
        "task_id": task_id,
        "audio_path": t["audio_path"],
        "srt": t["srt"],
        "segments": t["segments"],
        "reviews": t["reviews"],
        "duration": t["duration"],
        "count": t["count"],
        "filepath": t["filepath"],
    }


@app.post("/api/review/{task_id}")
def trigger_review(task_id: str):
    """Step 3: 触发 DeepSeek 语义审校（用户点击后执行）"""
    t = tasks.get(task_id)
    if not t:
        raise HTTPException(404, "任务不存在")
    if t["status"] not in ("subtitle_done", "completed", "review_failed"):
        raise HTTPException(400, f"当前状态无法审校: {t['status']}")
    if t.get("reviews") is not None and t["status"] != "review_failed":
        return {"status": "already_done", "count": len([r for r in t["reviews"] if not r["is_ok"]])}

    # 清除上次失败的错误标记
    t["review_error"] = None

    # 从 SRT 解析 segments，执行审校
    from subtitle_generator import parse_srt
    segments = parse_srt(t["srt"])

    try:
        t["progress"] = "正在 DeepSeek 语义审校..."
        t["status"] = "reviewing"
        reviews = review_subtitles(segments)
        t["reviews"] = reviews
        t["status"] = "completed"
        t["progress"] = "审校完成"
        issue_count = len([r for r in reviews if not r["is_ok"]])
        return {"status": "completed", "issue_count": issue_count}
    except Exception as e:
        t["status"] = "review_failed"
        t["progress"] = f"审校失败: {e}"
        t["review_error"] = str(e)
        return {"status": "failed", "error": str(e)}


@app.get("/api/audio/{task_id}")
def get_audio(task_id: str):
    """Step 4: 获取音频文件流（用于播放）"""
    t = tasks.get(task_id)
    if not t:
        raise HTTPException(404, "任务不存在")
    audio_path = t.get("audio_path")
    if not audio_path or not os.path.exists(audio_path):
        raise HTTPException(404, "音频文件不存在")
    return FileResponse(audio_path, media_type="audio/mpeg")


@app.post("/api/save")
def save_srt(req: SaveRequest):
    """Step 5: 保存修订后的 SRT"""
    t = tasks.get(req.task_id)
    if not t:
        raise HTTPException(404, "任务不存在")

    # 保存到临时目录
    tdir = task_dir(req.task_id)
    output_path = tdir / "校对后.srt"
    output_path.write_text(req.srt_content, encoding="utf-8")

    # 同时也写一份到下载目录方便找
    download_path = Path.home() / "Downloads" / f"校对字幕_{req.task_id}.srt"
    download_path.write_text(req.srt_content, encoding="utf-8")

    return {
        "success": True,
        "path": str(output_path),
        "download": str(download_path),
    }


# ── 启动 ──

if __name__ == "__main__":
    import uvicorn
    print("=" * 50)
    print("  字幕校对工具")
    print("=" * 50)
    print(f"  打开浏览器: http://localhost:8015")
    print(f"  静态文件: {FRONTEND_DIR}")
    print("=" * 50)
    uvicorn.run(app, host="127.0.0.1", port=8015, log_level="info")
