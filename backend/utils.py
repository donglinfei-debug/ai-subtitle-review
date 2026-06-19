#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""工具函数"""

import uuid
import shutil
from pathlib import Path


TEMP_DIR = Path(__file__).resolve().parent.parent / "temp"


def gen_task_id() -> str:
    return uuid.uuid4().hex[:12]


def task_dir(task_id: str) -> Path:
    d = TEMP_DIR / task_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def cleanup_task(task_id: str):
    """清理任务临时文件"""
    d = TEMP_DIR / task_id
    if d.exists():
        shutil.rmtree(d, ignore_errors=True)
