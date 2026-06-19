#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""音视频文件 → MP3 提取 / 转码"""

import os
import subprocess
import shutil
from pathlib import Path

# 视频/音频扩展名分类
VIDEO_EXTS = {".mp4", ".avi", ".mkv", ".mov", ".flv", ".wmv", ".webm", ".m4v", ".ts"}
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac", ".wma"}
# ffmpeg 可直接处理的格式（不需转码直接送 Whisper）
WHISPER_DIRECT = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac"}


def is_supported(filepath: str) -> bool:
    """检查文件扩展名是否支持"""
    suffix = Path(filepath).suffix.lower()
    return suffix in VIDEO_EXTS or suffix in AUDIO_EXTS


def extract_audio(input_path: str, output_mp3: str) -> str:
    """
    将输入文件转为 MP3。
    - 已是 MP3 → 直接复制
    - 其他音频/视频 → ffmpeg 转码
    返回输出路径，失败抛异常。
    """
    input_path = str(input_path)
    output_mp3 = str(output_mp3)
    suffix = Path(input_path).suffix.lower()

    # 已是指定输出路径的 MP3 → 直接复制
    if suffix == ".mp3" and os.path.normpath(input_path) == os.path.normpath(output_mp3):
        return output_mp3

    # 已是 MP3 但路径不同 → 复制
    if suffix == ".mp3":
        os.makedirs(os.path.dirname(output_mp3) or ".", exist_ok=True)
        shutil.copy2(input_path, output_mp3)
        return output_mp3

    # 检查 ffmpeg
    ffmpeg = _find_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("未找到 ffmpeg，请安装 ffmpeg 并加入 PATH")

    os.makedirs(os.path.dirname(output_mp3) or ".", exist_ok=True)

    cmd = [
        ffmpeg,
        "-i", input_path,
        "-vn",                          # 无视频
        "-acodec", "libmp3lame",
        "-q:a", "2",                     # 高品质 (~192kbps)
        "-y",                            # 覆盖
        output_mp3,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg 转码失败: {result.stderr.strip()}")
    return output_mp3


def _find_ffmpeg() -> str | None:
    """查找 ffmpeg 路径"""
    candidates = [
        "ffmpeg",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
    ]
    for cmd in candidates:
        try:
            r = subprocess.run([cmd, "-version"], capture_output=True, text=True, timeout=5)
            if r.returncode == 0:
                return cmd
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
    return None


def get_duration(filepath: str) -> float:
    """用 ffmpeg 获取音频时长（秒）"""
    ffmpeg = _find_ffmpeg()
    if not ffmpeg:
        return 0
    cmd = [ffmpeg, "-i", filepath]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    # ffmpeg 输出时长到 stderr
    import re
    m = re.search(r"Duration: (\d+):(\d+):(\d+)\.(\d+)", result.stderr)
    if m:
        h, mi, s, ms = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))
        return h * 3600 + mi * 60 + s + ms / 100
    return 0


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("用法: python audio_extractor.py <输入文件> [输出MP3]")
        sys.exit(1)
    inp = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else str(Path(inp).with_suffix(".mp3"))
    out = extract_audio(inp, out)
    dur = get_duration(out)
    print(f"输出: {out}")
    print(f"时长: {dur:.1f}s")
