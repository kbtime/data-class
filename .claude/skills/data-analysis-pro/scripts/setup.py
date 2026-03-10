#!/usr/bin/env python3
"""
一次性初始化脚本
用法：python .claude/skills/data-analysis-pro/scripts/setup.py
"""

import sys
import subprocess
import urllib.request
import shutil
from pathlib import Path

SCRIPT_DIR   = Path(__file__).parent
SKILL_DIR    = SCRIPT_DIR.parent
ASSETS_DIR   = SKILL_DIR / "assets"
ECHARTS_JS   = ASSETS_DIR / "echarts.min.js"
PROJECT_ROOT = SKILL_DIR.parent.parent.parent
REQUIREMENTS = PROJECT_ROOT / "requirements.txt"
OUTPUT_DIR   = PROJECT_ROOT / "output"
ECHARTS_URL  = "https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"


def check_venv() -> bool:
    in_venv = sys.prefix != sys.base_prefix
    if in_venv:
        print(f"✅ venv 已激活：{sys.prefix}")
    else:
        print(f"⚠️  未检测到 venv，建议先激活：source {PROJECT_ROOT}/venv/bin/activate")
    return in_venv


def install_requirements():
    if not REQUIREMENTS.exists():
        print(f"⚠️  未找到 requirements.txt，跳过")
        return
    print("📦 安装依赖...")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(REQUIREMENTS)], check=True)
    print("✅ 依赖安装完成")


def download_echarts():
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    if ECHARTS_JS.exists():
        print(f"✅ ECharts JS 已存在（{ECHARTS_JS.stat().st_size // 1024} KB），跳过")
        return
    print("⬇️  下载 ECharts JS（约 1MB）...")
    try:
        with urllib.request.urlopen(ECHARTS_URL, timeout=30) as resp:
            with open(ECHARTS_JS, "wb") as f:
                shutil.copyfileobj(resp, f)
        print(f"✅ 下载完成（{ECHARTS_JS.stat().st_size // 1024} KB）")
    except Exception as e:
        print(f"❌ 下载失败：{e}\n   手动下载地址：{ECHARTS_URL}\n   保存到：{ECHARTS_JS}")


def create_dirs():
    for d in [OUTPUT_DIR, OUTPUT_DIR / ".cache", OUTPUT_DIR / ".tmp"]:
        d.mkdir(parents=True, exist_ok=True)
    gitignore = OUTPUT_DIR / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text("*\n!.gitignore\n")
    print(f"✅ 输出目录就绪：{OUTPUT_DIR}")


if __name__ == "__main__":
    print("🚀 初始化数据分析 Pro Skill v3...\n")
    check_venv()
    print()
    install_requirements()
    print()
    download_echarts()
    print()
    create_dirs()
    print("\n✨ 完成！输入「超级分析」触发 Skill。")
