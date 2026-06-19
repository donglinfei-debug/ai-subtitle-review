#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DeepSeek 字幕预审 — 标记语义不通/疑似错误的位置"""

import json
import os
import sys
import time

import requests

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_MODEL = "deepseek-v4-flash"

REVIEW_BATCH_SIZE = 20  # 每批审校条数


REVIEW_PROMPT = """你是一位专业的中文字幕审校专家。检查以下字幕文本，标记出所有存在问题的地方。

问题类型定义：
- homophone_error: 同音字错误，读音相同但字写错（如"把象的分解它"→"靶向地分解它"、"由忠"→"由衷"）
- stt_error: 语音识别错误，文字与语音明显不符（如"枯槽两纤维"→"枯草纤溶酶"）
- unclear: 语义不通顺，句子不完整或难以理解
- audio_quality: 音频质量问题导致文字明显异常（如大量空白、重复片段）
- speaker_mistake: 说话人口误（如明显说错的词、重复、自纠正）

判断原则：
- 严格检查每条字幕，中文字幕的语音识别经常出现同音字错误
- "把象的"→"靶向地"、"由忠"→"由衷"、"义域"→"抑郁" 都是典型同音字错误
- 不要漏掉任何听起来不对的地方
- 如果不确定，宁可标记为 medium 也不要放过

对每条字幕输出判断结果，格式如下：
{{
  "index": 序号,
  "is_ok": true/false,
  "issue_type": "homophone_error" | "stt_error" | "unclear" | "audio_quality" | "speaker_mistake" | null,
  "severity": "high" | "medium" | "low" | null,
  "description": "问题描述（中文，简洁），指出错在哪里",
  "suggestion": "建议修改后的文本（如果不知道正确文本则填null）"
}}

判断标准：
- is_ok=true 且 issue_type/severity 为 null → 无需修改
- severity=high → 严重影响理解，必须修改
- severity=medium → 语义有瑕疵，建议修改
- severity=low → 轻微问题，可改可不改

只返回 JSON 数组，不要多余文字。

字幕列表：
{subtitles}"""


class ReviewError(Exception):
    """审校 API 调用失败时抛出"""
    pass


def review_subtitles(segments: list[dict]) -> list[dict]:
    """
    审校字幕列表。
    输入：[{index, start, end, text}, ...]
    输出：[{index, is_ok, issue_type, severity, description, suggestion}, ...]
    失败抛出 ReviewError。
    """
    chunks = [segments[i:i + REVIEW_BATCH_SIZE] for i in range(0, len(segments), REVIEW_BATCH_SIZE)]
    all_reviews = []

    for idx, chunk in enumerate(chunks):
        subtitles_text = json.dumps(
            [{"index": s["index"], "text": s.get("text", "")} for s in chunk],
            ensure_ascii=False,
            indent=2,
        )
        prompt = REVIEW_PROMPT.format(subtitles=subtitles_text)

        review = _call_deepseek(prompt)
        if review is None:
            raise ReviewError(f"第 {idx + 1}/{len(chunks)} 批审校失败（DeepSeek API 无返回）")
        all_reviews.extend(review)

    return all_reviews


def _call_deepseek(prompt: str) -> list[dict] | None:
    """调用 DeepSeek API，返回解析后的 JSON"""
    for attempt in range(3):
        try:
            resp = requests.post(
                f"{DEEPSEEK_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": DEEPSEEK_MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.3,
                    "max_tokens": 4096,
                },
                timeout=60,
            )
            if resp.status_code != 200:
                print(f"[review] API error {resp.status_code}: {resp.text[:200]}", file=sys.stderr)
                time.sleep(1)
                continue

            data = resp.json()
            content = data["choices"][0]["message"]["content"].strip()
            if content.startswith("```"):
                content = content.split("\n", 1)[1]
                content = content.rsplit("```", 1)[0].strip()

            result = json.loads(content)
            if isinstance(result, list):
                return result
            print(f"[review] response not list: {content[:200]}", file=sys.stderr)
        except Exception as e:
            print(f"[review] exception: {type(e).__name__}: {e}", file=sys.stderr)
            time.sleep(1)
            continue
    print(f"[review] all 3 retries exhausted", file=sys.stderr)
    return None


# ── CLI 测试 ──

if __name__ == "__main__":
    import sys
    from pathlib import Path
    if len(sys.argv) < 2:
        print("用法: python subtitle_reviewer.py <SRT文件>")
        sys.exit(1)

    srt_path = sys.argv[1]
    # 使用 subtitle_generator 的 parse_srt
    from subtitle_generator import parse_srt
    content = Path(srt_path).read_text(encoding="utf-8")
    segments = parse_srt(content)

    print(f"审校 {len(segments)} 条字幕...")
    reviews = review_subtitles(segments)

    issues = [r for r in reviews if not r["is_ok"]]
    print(f"\n发现 {len(issues)} 个问题：")
    for r in issues:
        seg = next((s for s in segments if s["index"] == r["index"]), None)
        text = seg["text"] if seg else ""
        sev = r.get("severity", "")
        print(f"  [{sev}] #{r['index']}: \"{text}\"")
        print(f"        → {r.get('description', '')}")
        if r.get("suggestion"):
            print(f"        建议: {r['suggestion']}")
        print()
