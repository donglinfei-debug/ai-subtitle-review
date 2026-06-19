#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""字幕生成 — 阿里云通义听悟 fun-asr（直出 SRT，不做 LLM 后处理）"""

import json
import os
import sys
import time
from pathlib import Path

import requests


# ── SRT 工具函数 ──


def _fmt_time(seconds: float) -> str:
    """秒 → SRT 时间戳 HH:MM:SS,mmm"""
    if seconds is None:
        return "00:00:00,000"
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def segments_to_srt(segments: list[dict]) -> str:
    """[{start, end, text}] → SRT 格式文本"""
    lines = []
    seq = 0
    for seg in segments:
        text = seg.get("text", "").strip()
        if not text:
            continue
        seq += 1
        lines.append(str(seq))
        lines.append(f"{_fmt_time(seg['start'])} --> {_fmt_time(seg['end'])}")
        lines.append(text)
        lines.append("")
    return "\n".join(lines)


def parse_srt(srt_content: str) -> list[dict]:
    """SRT 文本 → [{index, start, end, text}, ...]"""
    import re
    segments = []
    lines = srt_content.strip().splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line or not line.isdigit():
            i += 1
            continue
        idx = int(line)
        i += 1
        if i >= len(lines):
            break
        time_line = lines[i].strip()
        i += 1
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", time_line)
        if not m:
            continue
        start = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + int(m.group(4)) / 1000
        end = int(m.group(5)) * 3600 + int(m.group(6)) * 60 + int(m.group(7)) + int(m.group(8)) / 1000
        text_lines = []
        while i < len(lines) and lines[i].strip():
            text_lines.append(lines[i].strip())
            i += 1
        text = "".join(text_lines)
        segments.append({"index": idx, "start": start, "end": end, "text": text})
        i += 1
    return segments


def _to_srt_entries(entries_raw: list[dict]) -> list[dict]:
    """
    将 fun_asr 原始输出 [{s, e, t}, ...] 映射为 [{start, end, text}, ...]
    """
    return [
        {"start": e["s"], "end": e["e"], "text": e["t"]}
        for e in entries_raw
        if e.get("t", "").strip() and e.get("e", 0) > e.get("s", 0)
    ]


# ── fun-asr 引擎（内联自 09播客自动化/modules/subtitle_engine.py） ──


def _fun_asr(audio_path: str) -> list[dict]:
    """
    阿里云通义听悟 fun-asr 语音识别。
    上传音频 → 异步转写 → 轮询结果 → 返回带时间戳的句子列表。
    返回 [{s: float, e: float, t: str}, ...]
    """
    api_key = os.environ.get("ALIBABA_API_KEY") or os.environ.get("DASHSCOPE_API_KEY", "")
    if not api_key:
        raise RuntimeError("请设置 ALIBABA_API_KEY 或 DASHSCOPE_API_KEY 环境变量")

    from dashscope import Files
    from dashscope.audio.asr import Transcription
    import dashscope
    dashscope.api_key = api_key

    print("[asr] 上传音频到阿里云...")
    upload = Files.upload(audio_path, purpose="asr")
    if not upload or upload.get("status_code") != 200:
        raise RuntimeError(f"上传失败: {upload}")
    file_id = upload["output"]["uploaded_files"][0]["file_id"]
    time.sleep(2)

    # 获取文件 URL
    file_url = None
    for _retry in range(5):
        try:
            info = Files.get(file_id)
            if info and info.get("output", {}).get("url"):
                file_url = info["output"]["url"]
                break
        except Exception as e:
            print(f"[asr] Files.get 重试 {_retry + 1}/5: {e}")
        time.sleep(3)
    if not file_url:
        raise RuntimeError("获取文件 URL 失败")

    # 提交转写任务
    print("[asr] 提交 fun-asr 转写...")
    task = Transcription.async_call(model="fun-asr", file_urls=[file_url], language_hints=["zh"])
    if not task or not task.get("output", {}).get("task_id"):
        raise RuntimeError(f"转写提交失败: {task}")
    task_id = task.output["task_id"]

    # 轮询结果
    for _ in range(120):
        time.sleep(5)
        resp = requests.get(
            f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}",
            headers={"Authorization": f"Bearer {api_key}"},
        )
        data = resp.json()
        status = data["output"]["task_status"]
        print(f"  [asr] {_ * 5}s -> {status}")
        if status == "SUCCEEDED":
            results = data["output"].get("results", [])
            t_url = (
                results[0]["transcription_url"]
                if results
                else data["output"].get("result", {}).get("transcription_url", "")
            )
            raw_text = requests.get(t_url).text
            result_data = json.loads(raw_text) if raw_text.startswith("{") else {"raw": raw_text[:500]}

            entries = []
            transcripts = result_data.get("transcripts", [])
            if transcripts:
                sentences = transcripts[0].get("sentences", [])
                for seg in sentences:
                    text = seg.get("text", "").strip()
                    begin = seg.get("begin_time", 0) / 1000.0
                    end = seg.get("end_time", 0) / 1000.0
                    if text and end > begin:
                        entries.append({"s": begin, "e": end, "t": text})
            if not entries:
                # 兜底：整段文本 + 按比例分配时间
                all_text = transcripts[0].get("text", "").strip() if transcripts else ""
                if all_text:
                    props = result_data.get("properties", {})
                    dur_ms = props.get("original_duration_in_milliseconds", props.get("duration", 0))
                    dur = dur_ms / 1000.0
                    entries = _split_text_by_duration(all_text, dur)
            print(f"[asr] 完成: {len(entries)} 条字幕")
            return entries
        elif status == "FAILED":
            raise RuntimeError(f"转写失败: {data['output'].get('message', '')}")
    raise TimeoutError("fun-asr 转写超时")


def _split_text_by_duration(full_text: str, duration: float) -> list[dict]:
    """按字符比例分配时间戳（兜底方案）"""
    if not full_text or duration <= 0:
        return []
    sentences = [s.strip() for s in full_text.replace("。", "。\n").replace("！", "！\n").replace("？", "？\n").split("\n") if s.strip()]
    total_chars = sum(len(s) for s in sentences) if sentences else 1
    entries, start = [], 0.0
    for s in sentences:
        ratio = len(s) / total_chars
        end = start + duration * ratio
        entries.append({"s": start, "e": end, "t": s})
        start = end
    return entries


# ── 主流程 ──


def generate_subtitles(audio_path: str, progress_callback=None) -> dict:
    """
    阿里云通义听悟 fun-asr 转写，直出 SRT。
    不做任何 LLM 后处理，只做原始时间轴到 SRT 的格式转换。

    返回 {"srt": str, "segments": list, "duration": float, "count": int, "elapsed": float}
    """
    def log(msg):
        if progress_callback:
            progress_callback(msg)
        else:
            print(msg)

    t_start = time.time()

    log("[1/1] fun-asr 转写（阿里云通义听悟）...")
    raw_entries = _fun_asr(audio_path)
    log(f"  -> {len(raw_entries)} 条原始时间轴")

    # 映射字段名，补充 index
    segments = _to_srt_entries(raw_entries)
    for i, seg in enumerate(segments, 1):
        seg["index"] = i
    duration = segments[-1]["end"] if segments else 0

    # 直出 SRT
    srt_content = segments_to_srt(segments)
    elapsed = time.time() - t_start

    log(f"  -> 直出 SRT: {len(segments)} 条字幕")

    return {
        "srt": srt_content,
        "segments": segments,
        "duration": duration,
        "elapsed": elapsed,
        "count": len(segments),
    }


# ── CLI ──

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python subtitle_generator.py <音频文件>")
        sys.exit(1)
    audio = sys.argv[1]
    result = generate_subtitles(audio)
    out_path = str(Path(audio).with_suffix(".srt"))
    Path(out_path).write_text(result["srt"], encoding="utf-8")
    print(f"\n完成！输出: {out_path}")
    print(f"时长: {_fmt_time(result['duration'])}  |  字幕: {result['count']} 条  |  耗时: {result['elapsed']:.1f}s")
