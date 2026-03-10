# 数据分析专家 Pro Skill 开发指南 v3.0

> 在 v2 基础上新增 Token 优化：SKILL.md 瘦身 + 懒加载引用 + 紧凑输出格式 + JSON 配置驱动 + 数据摘要缓存。

---

## 版本变更对比

| 维度 | v2 | v3 新增 |
|---|---|---|
| SKILL.md 大小 | ~2,000 tokens（全量） | ~700 tokens（仅核心） |
| references 加载 | 可能全量预读 | 明确懒加载，按步骤触发 |
| read_data.py 输出 | Pretty JSON（~1,000 tokens） | 紧凑文本（~200 tokens，-80%） |
| 图表生成 | Python 代码写入 context | JSON 配置文件 + run_report.py |
| 数据摘要缓存 | 无 | 自动缓存，同文件秒级复用 |
| 专家分析格式 | 散文 | **保留散文**（可读性优先）|
| **预估单次 token 消耗** | **~9,000** | **~2,600（节省 71%）** |

---

## 目录结构

```plaintext
/Users/lhong/code/Data Class/
├── CLAUDE.md
├── requirements.txt
├── venv/
├── output/
│   ├── .cache/                        ← 数据摘要缓存（自动生成）
│   │   └── sales_a3f2c1b8.txt
│   ├── .tmp/                          ← 图表配置中转（自动生成）
│   │   └── charts_config.json
│   └── 20250310_143022/
│       └── report.html
└── .claude/
    └── skills/
        └── data-analysis-pro/
            ├── SKILL.md               ← 精简核心指令（~700 tokens）
            ├── assets/
            │   └── echarts.min.js
            ├── scripts/
            │   ├── setup.py
            │   ├── read_data.py       ← 新增紧凑格式 + 缓存
            │   ├── generate_chart.py
            │   └── run_report.py      ← 新增：JSON 配置执行器
            └── references/            ← 按步骤懒加载，不预读
                ├── workflow.md
                ├── expert-roles.md
                ├── echarts-styles.md
                └── analysis-frameworks.md
```

---

## 快速开始

```bash
cd "/Users/lhong/code/Data Class"
python3 -m venv venv
source venv/bin/activate
python .claude/skills/data-analysis-pro/scripts/setup.py
```

---

## CLAUDE.md

```markdown
# Data Class 项目

本项目内置专属数据分析 Skill（v3.0），使用以下触发词激活：

- **超级分析** / **深度报告** / **深度分析** / **/data-pro**

触发时加载：@.claude/skills/data-analysis-pro/SKILL.md

> 本 Skill 与全局 `data-analysis` skill 触发词不同，互不干扰。
```

---

## requirements.txt

```
pandas>=2.0.0
openpyxl>=3.1.0
xlrd>=2.0.1
chardet>=5.0.0
```

---

## scripts/setup.py

```python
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
```

---

## scripts/read_data.py

```python
#!/usr/bin/env python3
"""
统一数据读取器 v3 - Token 高效版

变更：
  - 默认输出紧凑文本格式（节省 ~80% token）
  - 自动缓存摘要到 output/.cache/，同文件秒级复用
  - 保留 --json 参数用于机器处理

用法：
  python read_data.py <文件路径>              # 紧凑文本（默认，带缓存）
  python read_data.py <文件路径> --full       # 完整统计模式
  python read_data.py <文件路径> --json       # JSON 输出（机器处理用）
  python read_data.py <文件路径> --no-cache   # 强制刷新缓存
"""

import sys
import json
import hashlib
from pathlib import Path

MAX_ROWS  = 200_000
WARN_ROWS = 50_000


# ── 缓存 ──────────────────────────────────────────────────

def _cache_path(file_path: str) -> Path:
    stem  = Path(file_path).stem
    h8    = hashlib.md5(str(Path(file_path).resolve()).encode()).hexdigest()[:8]
    cache = Path.cwd() / "output" / ".cache"
    cache.mkdir(parents=True, exist_ok=True)
    return cache / f"{stem}_{h8}.txt"


# ── 编码检测 ──────────────────────────────────────────────

def detect_encoding(file_path: str) -> str:
    candidates = ["utf-8", "utf-8-sig", "gbk", "gb2312", "gb18030", "big5", "latin1"]
    try:
        import chardet
        with open(file_path, "rb") as f:
            raw = f.read(20_000)
        detected = chardet.detect(raw).get("encoding") or ""
        if detected:
            candidates.insert(0, detected)
    except ImportError:
        pass
    for enc in candidates:
        try:
            with open(file_path, "r", encoding=enc, errors="strict") as f:
                f.read(2000)
            return enc
        except (UnicodeDecodeError, LookupError):
            continue
    return "utf-8"


# ── 列类型分析 ────────────────────────────────────────────

def analyze_columns(df) -> dict:
    col_info = {}
    n = max(len(df), 1)
    for col in df.columns:
        dtype    = str(df[col].dtype)
        null_pct = round(df[col].isna().sum() / n * 100, 1)
        unique   = int(df[col].nunique(dropna=True))
        if "datetime" in dtype or "timestamp" in dtype:
            col_type = "datetime"
        elif "int" in dtype or "float" in dtype:
            col_type = "numeric_category" if unique < 50 and unique / n < 0.2 else "numeric"
        else:
            col_type = "category" if unique < 100 and unique / n < 0.5 else "text"
        col_info[str(col)] = {"type": col_type, "dtype": dtype,
                               "null_pct": null_pct, "unique": unique}
    return col_info


def numeric_stats(df, col_info: dict) -> dict:
    stats = {}
    for col, info in col_info.items():
        if info["type"] not in ("numeric", "numeric_category"):
            continue
        try:
            s = df[col].describe()
            stats[col] = {
                "min":    round(float(s["min"]), 2),
                "max":    round(float(s["max"]), 2),
                "mean":   round(float(s["mean"]), 2),
                "median": round(float(df[col].median()), 2),
            }
        except Exception:
            pass
    return stats


def try_parse_dates(df):
    import pandas as pd
    for col in df.select_dtypes(include="object").columns:
        try:
            converted = pd.to_datetime(df[col], format="mixed", dayfirst=False, errors="coerce")
            if converted.notna().sum() > len(df) * 0.8:
                df[col] = converted
        except Exception:
            pass
    return df


# ── 紧凑文本格式化 ────────────────────────────────────────

def format_compact(result: dict) -> str:
    """
    将读取结果格式化为紧凑文本，大幅节省 token。

    示例输出：
      [销售数据] 12,480行×18列
        时间: 日期 → 2023-01-01~2024-06-30
        维度: 渠道[6值], 城市[48值], 品类[12值]
        指标: 销售额(0~89万,均9342), 订单量(1~342,均23)
        缺失: 退货率 8.2% ⚠️
        样本(3行):
          2023-01-01 | 线上 | 北京 | 电子 | 12480.0 | 32
    """
    lines = []

    def _sheet_block(name: str, data: dict):
        rows     = data.get("total_rows", data.get("rows", "?"))
        col_cnt  = len(data.get("columns", []))
        col_info = data.get("column_info", {})
        n_stats  = data.get("numeric_stats", {})

        label = f"{rows:,}" if isinstance(rows, int) else str(rows)
        lines.append(f"[{name}] {label}行×{col_cnt}列")

        # 时间列
        dt = [c for c, i in col_info.items() if i["type"] == "datetime"]
        if dt:
            samp = data.get("sample", [{}])
            vals = [str(row.get(dt[0], "")) for row in samp[:2] if row.get(dt[0])]
            rng  = f" → {min(vals)}~{max(vals)}" if len(vals) == 2 else ""
            lines.append(f"  时间: {', '.join(dt)}{rng}")

        # 维度列
        cat = [(c, i["unique"]) for c, i in col_info.items()
               if i["type"] in ("category", "numeric_category")]
        if cat:
            lines.append("  维度: " + ", ".join(f"{c}[{u}值]" for c, u in cat))

        # 指标列
        num = [c for c, i in col_info.items() if i["type"] == "numeric"]
        if num:
            parts = []
            for c in num:
                s = n_stats.get(c, {})
                parts.append(f"{c}({s['min']}~{s['max']},均{s['mean']})" if s else c)
            lines.append("  指标: " + ", ".join(parts))

        # 文本列
        txt = [c for c, i in col_info.items() if i["type"] == "text"]
        if txt:
            lines.append("  文本: " + ", ".join(txt))

        # 缺失值（>1% 才显示）
        missing = [(c, i["null_pct"]) for c, i in col_info.items() if i["null_pct"] > 1.0]
        if missing:
            lines.append("  缺失: " + ", ".join(f"{c} {p}%" for c, p in missing) + " ⚠️")

        # 3 行样本（每列值截断到 12 字符，最多显示 8 列）
        sample = data.get("sample", [])[:3]
        if sample:
            lines.append("  样本(3行):")
            for row in sample:
                vals = list(row.values())[:8]
                lines.append("    " + " | ".join(str(v)[:12] for v in vals))

    fmt = result.get("format", "unknown")

    if fmt == "excel":
        for sheet_name, sheet in result.get("sheets", {}).items():
            _sheet_block(sheet_name, sheet)
    elif fmt == "csv":
        _sheet_block("CSV", result)
    else:
        lines.append(f"格式：{fmt}")

    for w in result.get("warnings", []):
        lines.append(f"  ⚠️ {w}")
    if "error" in result:
        lines.append(f"  ❌ {result['error']}")

    return "\n".join(lines)


# ── Excel 读取 ────────────────────────────────────────────

def read_excel(file_path: str, full: bool = False) -> dict:
    import pandas as pd

    result = {"format": "excel", "file": str(file_path), "sheets": {}, "warnings": []}
    try:
        xl = pd.ExcelFile(file_path, engine="openpyxl")
    except Exception as e:
        return {**result, "error": str(e)}

    result["sheet_count"] = len(xl.sheet_names)

    for sheet in xl.sheet_names:
        total_rows = None
        try:
            from openpyxl import load_workbook
            wb = load_workbook(file_path, read_only=True, data_only=True)
            total_rows = max(wb[sheet].max_row - 1, 0)
            wb.close()
        except Exception:
            pass

        if total_rows and total_rows > WARN_ROWS:
            result["warnings"].append(
                f"工作表 '{sheet}' 共 {total_rows:,} 行"
                + (f"，已截断至 {MAX_ROWS:,}" if total_rows > MAX_ROWS else "，数据量较大")
            )

        try:
            df = pd.read_excel(file_path, sheet_name=sheet,
                               nrows=MAX_ROWS if full else None, engine="openpyxl")
        except Exception as e:
            result["sheets"][sheet] = {"error": str(e)}
            continue

        df = try_parse_dates(df)
        col_info = analyze_columns(df)

        entry = {
            "rows":        len(df),
            "columns":     list(df.columns.astype(str)),
            "column_info": col_info,
            "sample":      df.head(5).astype(str).to_dict(orient="records"),
        }
        if total_rows:
            entry["total_rows"] = total_rows
        if full:
            entry["numeric_stats"] = numeric_stats(df, col_info)

        result["sheets"][sheet] = entry

    return result


# ── CSV 读取 ──────────────────────────────────────────────

def read_csv(file_path: str, full: bool = False) -> dict:
    import pandas as pd

    encoding = detect_encoding(file_path)
    result   = {"format": "csv", "file": str(file_path),
                "encoding": encoding, "warnings": []}

    try:
        with open(file_path, "r", encoding=encoding, errors="replace") as f:
            total_rows = sum(1 for _ in f) - 1
        result["total_rows"] = total_rows
        if total_rows > WARN_ROWS:
            result["warnings"].append(
                f"文件共 {total_rows:,} 行"
                + (f"，已截断至 {MAX_ROWS:,}" if total_rows > MAX_ROWS else "，数据量较大")
            )
    except Exception:
        total_rows = None

    try:
        df = pd.read_csv(file_path, encoding=encoding,
                         nrows=MAX_ROWS if full else None,
                         on_bad_lines="warn", low_memory=False)
    except Exception as e:
        return {**result, "error": str(e)}

    df = try_parse_dates(df)
    col_info = analyze_columns(df)

    result.update({
        "rows":        len(df),
        "columns":     list(df.columns.astype(str)),
        "column_info": col_info,
        "sample":      df.head(5).astype(str).to_dict(orient="records"),
    })
    if full:
        result["numeric_stats"] = numeric_stats(df, col_info)

    return result


# ── 主入口 ────────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print("用法：python read_data.py <文件路径> [--full] [--json] [--no-cache]")
        sys.exit(1)

    file_path = Path(sys.argv[1])
    full_mode  = "--full"     in sys.argv
    json_mode  = "--json"     in sys.argv
    no_cache   = "--no-cache" in sys.argv

    if not file_path.exists():
        msg = {"error": f"文件不存在：{file_path}"}
        print(json.dumps(msg, ensure_ascii=False) if json_mode else f"❌ 文件不存在：{file_path}")
        sys.exit(1)

    # 缓存读取（仅紧凑模式 + 快速模式）
    cp = _cache_path(str(file_path))
    if not json_mode and not full_mode and not no_cache and cp.exists():
        print(f"[缓存] {cp.name}\n" + cp.read_text(encoding="utf-8"))
        return

    # 读取数据
    ext = file_path.suffix.lower()
    if ext in (".xlsx", ".xls", ".xlsm"):
        result = read_excel(str(file_path), full=full_mode)
    elif ext == ".csv":
        result = read_csv(str(file_path), full=full_mode)
    else:
        result = {"error": f"不支持的格式：{ext}，支持：.csv / .xlsx / .xls"}

    # 输出
    if json_mode:
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    else:
        compact = format_compact(result)
        print(compact)
        # 写缓存（快速模式且无错误）
        if not full_mode and not no_cache and "error" not in result:
            try:
                cp.write_text(compact, encoding="utf-8")
            except Exception:
                pass  # 缓存写入失败不影响主流程


if __name__ == "__main__":
    main()
```

---

## scripts/generate_chart.py

```python
#!/usr/bin/env python3
"""
ECharts HTML 报告生成器 - 完全离线版
（本文件由 run_report.py 调用，通常不直接运行）
"""

import json
from pathlib import Path
from datetime import datetime

SKILL_DIR  = Path(__file__).parent.parent
ECHARTS_JS = SKILL_DIR / "assets" / "echarts.min.js"


def _load_echarts_js() -> str:
    if not ECHARTS_JS.exists():
        raise FileNotFoundError(
            f"ECharts JS 未找到：{ECHARTS_JS}\n"
            "请先运行：python .claude/skills/data-analysis-pro/scripts/setup.py"
        )
    return ECHARTS_JS.read_text(encoding="utf-8")


# ── 图表配置构建器 ────────────────────────────────────────

def build_line_chart(title: str, x_data: list, series: list,
                     smooth: bool = True) -> dict:
    return {
        "title":   {"text": title, "left": "center", "textStyle": {"fontSize": 16}},
        "tooltip": {"trigger": "axis"},
        "legend":  {"bottom": 0},
        "grid":    {"left": "3%", "right": "4%", "bottom": "10%", "containLabel": True},
        "xAxis":   {"type": "category", "data": x_data, "boundaryGap": False},
        "yAxis":   {"type": "value", "splitLine": {"lineStyle": {"type": "dashed"}}},
        "series":  [
            {"name": s["name"], "type": "line", "data": s["data"],
             "smooth": smooth, "lineStyle": {"width": 2.5},
             "areaStyle": {"opacity": 0.08}, "emphasis": {"focus": "series"}}
            for s in series
        ],
    }


def build_bar_chart(title: str, x_data: list, series: list,
                    horizontal: bool = False, stack: bool = False) -> dict:
    cat_axis = {"type": "category", "data": x_data}
    val_axis = {"type": "value", "splitLine": {"lineStyle": {"type": "dashed"}}}
    return {
        "title":   {"text": title, "left": "center", "textStyle": {"fontSize": 16}},
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
        "legend":  {"bottom": 0},
        "grid":    {"left": "3%", "right": "4%", "bottom": "10%", "containLabel": True},
        "xAxis":   val_axis if horizontal else cat_axis,
        "yAxis":   cat_axis if horizontal else val_axis,
        "series":  [
            {"name": s["name"], "type": "bar", "data": s["data"],
             "stack": "total" if stack else None,
             "label": {"show": True, "position": "right" if horizontal else "top"},
             "emphasis": {"focus": "series"}}
            for s in series
        ],
    }


def build_pie_chart(title: str, data: list, donut: bool = True) -> dict:
    return {
        "title":   {"text": title, "left": "center", "textStyle": {"fontSize": 16}},
        "tooltip": {"trigger": "item", "formatter": "{b}: {c} ({d}%)"},
        "legend":  {"orient": "vertical", "left": "left", "top": "center"},
        "series":  [{
            "name": title, "type": "pie",
            "radius": ["40%", "70%"] if donut else "60%",
            "data": data,
            "label": {"formatter": "{b}\n{d}%", "lineHeight": 18},
            "emphasis": {"itemStyle": {"shadowBlur": 10, "shadowColor": "rgba(0,0,0,0.3)"}},
        }],
    }


def build_scatter_chart(title: str, x_name: str, y_name: str,
                        data: list, size: int = 10) -> dict:
    return {
        "title":   {"text": title, "left": "center", "textStyle": {"fontSize": 16}},
        "tooltip": {"trigger": "item",
                    "formatter": f"{x_name}: {{c[0]}}<br/>{y_name}: {{c[1]}}"},
        "xAxis":   {"name": x_name, "type": "value",
                    "splitLine": {"lineStyle": {"type": "dashed"}}},
        "yAxis":   {"name": y_name, "type": "value",
                    "splitLine": {"lineStyle": {"type": "dashed"}}},
        "series":  [{"type": "scatter", "data": data, "symbolSize": size}],
    }


# ── 风格主题 ──────────────────────────────────────────────

STYLES = {
    "default": {
        "bg": "#f5f6fa", "card": "#ffffff", "text": "#2c3e50",
        "accent": "#3498db", "border": "#e8ecf0",
        "font": "'PingFang SC','Microsoft YaHei','Helvetica Neue',sans-serif",
    },
    "ft": {
        "bg": "#fff1e0", "card": "#fffaf4", "text": "#1a1a1a",
        "accent": "#990f3d", "border": "#f0d9c0",
        "font": "Georgia,'PingFang SC','SimSun',serif",
    },
    "mckinsey": {
        "bg": "#f0f2f5", "card": "#ffffff", "text": "#1a1a2e",
        "accent": "#003087", "border": "#d0d8e4",
        "font": "'Arial','PingFang SC','Microsoft YaHei',sans-serif",
    },
    "dark": {
        "bg": "#0d1117", "card": "#161b22", "text": "#c9d1d9",
        "accent": "#58a6ff", "border": "#30363d",
        "font": "'PingFang SC','Microsoft YaHei',monospace",
    },
}


# ── HTML 报告构建 ─────────────────────────────────────────

def build_html_report(title: str, charts: list,
                      summary: str = "", style: str = "default") -> str:
    echarts_js = _load_echarts_js()
    s   = STYLES.get(style, STYLES["default"])
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    chart_html = ""
    chart_js   = ""

    for i, chart in enumerate(charts):
        cid     = chart.get("id", f"chart_{i:03d}")
        height  = chart.get("height", 400)
        insight = chart.get("insight", "")
        option  = json.dumps(chart["option"], ensure_ascii=False, default=str)

        chart_html += f"""
        <div class="chart-card">
            <div id="{cid}" style="width:100%;height:{height}px;"></div>
            {f'<p class="insight">{insight}</p>' if insight else ""}
        </div>"""

        chart_js += f"""
        (function(){{
            var c=echarts.init(document.getElementById('{cid}'));
            c.setOption({option});
            window.addEventListener('resize',function(){{c.resize();}});
        }})();"""

    summary_html = (f'<div class="summary-card"><h2>核心摘要</h2><p>{summary}</p></div>'
                    if summary else "")

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{title}</title>
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{background:{s['bg']};color:{s['text']};font-family:{s['font']};padding:24px;line-height:1.6}}
.report-header{{text-align:center;padding:36px 0 28px;border-bottom:3px solid {s['accent']};margin-bottom:28px}}
.report-header h1{{font-size:26px;color:{s['accent']};letter-spacing:.02em}}
.report-header .meta{{opacity:.5;font-size:13px;margin-top:8px}}
.summary-card{{background:{s['card']};border-left:4px solid {s['accent']};padding:18px 22px;
  margin-bottom:22px;border-radius:0 8px 8px 0;box-shadow:0 2px 10px rgba(0,0,0,.06)}}
.summary-card h2{{font-size:15px;color:{s['accent']};margin-bottom:10px;font-weight:600}}
.summary-card p{{font-size:14px;line-height:1.8}}
.chart-card{{background:{s['card']};border:1px solid {s['border']};border-radius:10px;
  padding:22px 20px 16px;margin-bottom:22px;box-shadow:0 2px 10px rgba(0,0,0,.05)}}
.insight{{margin-top:14px;padding:10px 14px;background:{s['bg']};border-radius:6px;
  font-size:13px;line-height:1.7;opacity:.9;border-left:3px solid {s['accent']}}}
.insight::before{{content:"💡 "}}
</style>
</head>
<body>
<div class="report-header">
  <h1>{title}</h1>
  <p class="meta">生成时间：{now} · 数据分析专家 Pro v3</p>
</div>
{summary_html}
{chart_html}
<script>{echarts_js}</script>
<script>{chart_js}</script>
</body>
</html>"""


def save_report(html: str, output_root: Path, filename: str = "report.html") -> Path:
    ts  = datetime.now().strftime("%Y%m%d_%H%M%S")
    dir = output_root / ts
    dir.mkdir(parents=True, exist_ok=True)
    path = dir / filename
    path.write_text(html, encoding="utf-8")
    return path
```

---

## scripts/run_report.py  ← 新增

```python
#!/usr/bin/env python3
"""
图表配置执行器
读取 JSON 配置文件，调用 generate_chart.py 生成 HTML 报告。

Claude 只需生成轻量 JSON 配置，本脚本负责所有构建细节。

用法：
  python .claude/skills/data-analysis-pro/scripts/run_report.py output/.tmp/charts_config.json

配置格式：
{
  "title":   "报告标题",
  "style":   "default",           // default / ft / mckinsey / dark
  "summary": "核心摘要（可选）",
  "charts": [
    {
      "type":    "line",           // line / bar / pie / scatter
      "title":   "图表标题",
      "x":       ["1月","2月"],    // line / bar 必填
      "series":  [{"name":"A","data":[...]}],  // line / bar 必填
      "insight": "解读文字（可选）",
      "height":  400,              // 图表高度 px（可选）
      // bar 额外参数：
      "horizontal": false,         // true → 条形图
      "stack":      false,         // true → 堆叠图
      // pie 必填：
      "data": [{"name":"类别","value":数值}],
      // scatter 必填：
      "x_name": "X轴名", "y_name": "Y轴名",
      "data":   [[x1,y1],[x2,y2]]
    }
  ]
}
"""

import json
import sys
from pathlib import Path

SKILL_DIR    = Path(__file__).parent.parent
PROJECT_ROOT = SKILL_DIR.parent.parent.parent
OUTPUT_DIR   = PROJECT_ROOT / "output"

sys.path.insert(0, str(SKILL_DIR))
from scripts.generate_chart import (
    build_line_chart, build_bar_chart, build_pie_chart,
    build_scatter_chart, build_html_report, save_report,
)

BUILDERS = {
    "line":    lambda c: build_line_chart(
                   c["title"], c["x"], c["series"], c.get("smooth", True)),
    "bar":     lambda c: build_bar_chart(
                   c["title"], c["x"], c["series"],
                   c.get("horizontal", False), c.get("stack", False)),
    "pie":     lambda c: build_pie_chart(
                   c["title"], c["data"], c.get("donut", True)),
    "scatter": lambda c: build_scatter_chart(
                   c["title"], c["x_name"], c["y_name"], c["data"]),
}


def main():
    if len(sys.argv) < 2:
        print("用法：python scripts/run_report.py <配置文件.json>")
        sys.exit(1)

    config_path = Path(sys.argv[1])
    if not config_path.exists():
        print(f"❌ 配置文件不存在：{config_path}")
        sys.exit(1)

    config = json.loads(config_path.read_text(encoding="utf-8"))

    charts = []
    for i, c in enumerate(config.get("charts", [])):
        builder = BUILDERS.get(c.get("type", "bar"))
        if not builder:
            print(f"⚠️ 未知图表类型：{c.get('type')}，已跳过")
            continue
        charts.append({
            "id":      c.get("id", f"chart_{i:03d}"),
            "option":  builder(c),
            "insight": c.get("insight", ""),
            "height":  c.get("height", 400),
        })

    html = build_html_report(
        title   = config.get("title", "数据分析报告"),
        charts  = charts,
        summary = config.get("summary", ""),
        style   = config.get("style", "default"),
    )

    output_path = save_report(html, OUTPUT_DIR)
    print(f"✅ 报告已生成：{output_path}")
    print(f"   双击在浏览器中打开，完全离线可用。")


if __name__ == "__main__":
    main()
```

---

## .claude/skills/data-analysis-pro/SKILL.md

```markdown
---
name: data-analysis-pro
version: 3.0.0
scope: project-only
triggers: [超级分析, 深度报告, 深度分析, /data-pro]
---

# 超级数据分析专家

## 触发词（项目专属）

`超级分析` / `深度报告` / `深度分析` / `/data-pro`

不响应其他词，避免与全局 data-analysis skill 冲突。

## 启动检查

```bash
ls .claude/skills/data-analysis-pro/assets/echarts.min.js 2>/dev/null || echo "MISSING"
```

输出 MISSING 则提示用户运行 setup.py，停止分析。

## 模式选择

根据上下文判断，或询问用户：

- **快速模式**：探查 → 洞察 → 1-2 张图（~2 分钟）
- **深度模式**：完整四步工作流（~10 分钟）

---

## 第一步：数据探查

```bash
source venv/bin/activate
python .claude/skills/data-analysis-pro/scripts/read_data.py "<文件路径>"
```

输出为紧凑文本（示例）：

```
[销售数据] 12,480行×18列
  时间: 日期 → 2023-01-01~2024-06-30
  维度: 渠道[6值], 城市[48值], 品类[12值]
  指标: 销售额(0~89万,均9342), 订单量(1~342,均23)
  缺失: 退货率 8.2% ⚠️
  样本(3行):
    2023-01-01 | 线上 | 北京 | 电子 | 12480.0 | 32
    2023-01-02 | 线下 | 上海 | 服装 | 8920.0  | 18
```

**相同文件自动读缓存，跳过重复探查。** 刷新缓存加 `--no-cache`。

数据质量处理：
- 缺失值 >30%：告知用户，询问是否继续
- 行数 >5万：建议深度模式
- 行数 >20万：告知已截断

---

## 第二步：专家选角（深度模式）

> 此步骤开始时读取：`references/expert-roles.md`

按字段关键词自动预筛，展示推荐团队，用户确认后继续。

---

## 第三步：独立专家分析（深度模式）

> 此步骤开始时读取：`references/analysis-frameworks.md`

**关键约束：每位专家只引用第一步探查结果，不引用其他专家结论。**

每位专家以散文形式输出，结构：

1. **现状描述** — 基于数据的客观叙述，必须包含具体数字
2. **原因分析** — 对现象的推断解释，标注置信度（高/中/低）
3. **影响评估** — 对业务的短期和长期影响
4. **行动建议** — 具体可执行，按优先级排序
5. **所需图表** — 列出类型和对应字段

---

## 第四步：整合报告生成

> 此步骤开始时读取：`references/echarts-styles.md`

### 4a. 生成图表配置文件

将所有图表整合，写入 `output/.tmp/charts_config.json`：

```json
{
  "title": "报告标题",
  "style": "default",
  "summary": "核心摘要（200字以内）",
  "charts": [
    {
      "type": "line",
      "title": "月度销售趋势",
      "x": ["1月","2月","3月","4月","5月","6月"],
      "series": [{"name":"2024年","data":[820,932,901,934,1290,1330]}],
      "insight": "5-6月增速明显提速，Q2动能强劲，建议重点分析驱动因素"
    },
    {
      "type": "pie",
      "title": "品类销售占比",
      "data": [
        {"name":"电子产品","value":4856},
        {"name":"服装配饰","value":3120},
        {"name":"食品饮料","value":2340}
      ],
      "insight": "电子产品占比最高，食品饮料仍有提升空间"
    }
  ]
}
```

图表类型速查：

| 数据特征 | type | 额外参数 |
|---|---|---|
| 时间趋势 | `line` | — |
| 类别对比（短名） | `bar` | — |
| 类别对比（长名） | `bar` | `"horizontal":true` |
| 构成占比 | `pie` | — |
| 两变量相关性 | `scatter` | `x_name` / `y_name` |
| 堆叠占比趋势 | `bar` | `"stack":true` |

风格：`default`（通用）/ `ft`（金融）/ `mckinsey`（咨询）/ `dark`（技术）

### 4b. 执行报告生成

```bash
python .claude/skills/data-analysis-pro/scripts/run_report.py output/.tmp/charts_config.json
```

完成后告知用户报告路径。

---

## 核心约束

1. 数据真实性：所有数字来自用户数据，不编造
2. Token 安全：不将全量数据加载到 context
3. 专家独立性：第三步各专家只引用第一步探查结果
4. 置信度标注：推断性结论必须标注置信度（高/中/低）
5. 离线优先：生成的 HTML 报告必须可脱网打开
6. 中文输出：全程中文，字段名保持原始格式
```

---

## references/workflow.md

```markdown
# 工作流详细说明（懒加载：仅用户询问流程细节时读取）

## 时间预估

| 步骤 | 快速模式 | 深度模式 |
|---|---|---|
| 数据探查 | 30秒（有缓存则秒级）| 1-2分钟 |
| 专家选角 | 跳过 | 30秒（用户确认）|
| 专家分析 | 跳过 | 5-8分钟（2-4位）|
| 报告生成 | 1分钟（1-2图）| 3-5分钟（4-8图）|

## 快速模式流程图

```
触发词 → 环境检查 → 数据探查 → 输出洞察 + 生成1-2图 → 询问是否需要深度分析
```

## 深度模式流程图

```
触发词 → 环境检查
  → 第一步：数据探查（read_data.py，有缓存则跳过运行）→ 用户确认
  → 第二步：读 expert-roles.md → 专家选角 → 用户确认
  → 第三步：读 analysis-frameworks.md → 独立专家分析
  → 第四步：读 echarts-styles.md → 写 charts_config.json → run_report.py
  → 输出报告路径
```

## 缓存机制说明

缓存文件：`output/.cache/<文件名>_<MD5前8位>.txt`

| 操作 | 命令 |
|---|---|
| 正常探查（自动使用缓存）| `python read_data.py <文件>` |
| 强制刷新缓存 | `python read_data.py <文件> --no-cache` |
| 完整统计模式（不缓存）| `python read_data.py <文件> --full` |
| JSON 格式输出（机器用）| `python read_data.py <文件> --json` |

## 多文件处理

1. 对每个文件逐一运行 `read_data.py`（利用缓存）
2. 对比各文件列名，识别关联键（用户ID、日期、产品ID等）
3. 在探查摘要中记录关联关系
4. 分析时明确跨文件联合分析的 JOIN 逻辑
```

---

## references/expert-roles.md

```markdown
# 专家角色库（懒加载：第二步开始时读取）

## 字段关键词自动推荐规则

| 字段包含关键词 | 推荐专家 |
|---|---|
| 金额/收入/成本/利润/GMV/毛利/营收/销售额 | 财务分析师 |
| 用户/会员/留存/DAU/MAU/注册/活跃/流失 | 用户行为分析师 |
| 渠道/来源/平台/媒体/流量/获客/推广 | 渠道运营专家 |
| 产品/SKU/库存/品类/商品/型号/规格 | 产品经理 |
| 广告/投放/ROI/CPC/CTR/曝光/点击/转化 | 市场策略师 |
| 效率/产能/流程/工时/资源/排班/产出 | 运营效率专家 |

## 专家详细定义

### 财务分析师
- **专业领域**：财务报表、成本结构、盈利能力、现金流
- **分析视角**：利润率变化、成本异常、收入质量、财务健康度
- **关键指标**：毛利率、净利率、EBITDA、ROE、现金转化周期
- **典型图表**：盈利趋势折线、成本结构饼图、同比环比柱状图

### 用户行为分析师
- **专业领域**：用户生命周期、行为路径、转化漏斗、留存
- **分析视角**：留存曲线形态、转化瓶颈定位、用户价值分层
- **关键指标**：DAU/MAU、次日/7日/30日留存、LTV、转化率
- **典型图表**：漏斗图、留存曲线、RFM 用户分层散点

### 渠道运营专家
- **专业领域**：流量来源、渠道效率、获客成本、渠道组合
- **分析视角**：渠道ROI对比、流量质量差异、渠道协同效应
- **关键指标**：CAC、渠道转化率、ROAS、渠道贡献占比
- **典型图表**：渠道ROI对比条形图、渠道趋势折线、来源饼图

### 产品经理
- **专业领域**：产品功能使用、品类结构、用户需求满足度
- **分析视角**：产品健康度、品类结构优化机会、需求优先级
- **关键指标**：功能使用率、品类增长率、库存周转、NPS
- **典型图表**：品类销售结构、功能使用频次、产品生命周期

### 市场策略师
- **专业领域**：市场定位、竞品分析、定价策略、品牌声量
- **分析视角**：市场份额变化趋势、定价弹性、营销效率
- **关键指标**：市场份额、品牌声量、营销ROI、获客效率
- **典型图表**：市场份额趋势、竞品对比雷达、营销漏斗

### 运营效率专家
- **专业领域**：流程优化、资源配置、产能利用、人效
- **分析视角**：瓶颈环节识别、资源浪费定位、效率提升空间
- **关键指标**：产能利用率、人均产出、流程周期时间、良品率
- **典型图表**：效率对比柱状图、资源分配饼图、时序趋势

### 数据科学家（按需选用）
- **适用场景**：数据有明显统计分析需求，如相关性、预测、聚类
- **关键指标**：相关系数、置信区间、异常分值、预测准确率
- **典型图表**：相关性散点图、分布直方图、预测区间折线
```

---

## references/echarts-styles.md

```markdown
# ECharts 报告风格（懒加载：第四步开始时读取）

## 风格选择决策

```
受众是管理层？
  ├─ 是 → 财务/投资场景 → ft
  │         其他管理场景 → mckinsey
  └─ 否 → 技术/数据团队 → dark
             通用场景    → default（推荐）
```

## 四种风格说明

| 风格 | 关键词 | 色调 | 字体 |
|---|---|---|---|
| `default` | 通用商业 | 蓝色系 | 无衬线 |
| `ft` | 金融时报 | 暖红/米色 | 衬线 |
| `mckinsey` | 战略咨询 | 深蓝/灰白 | 无衬线 |
| `dark` | 技术团队 | 亮蓝/暗底 | 等宽 |

## ECharts 配色参考

在 charts_config.json 的图表 option 中可添加 `"color"` 数组自定义系列颜色：

```json
"color": ["#3498db","#2ecc71","#e74c3c","#f39c12","#9b59b6"]  // default
"color": ["#990f3d","#d04a02","#0d7680","#006097","#593380"]  // ft
"color": ["#003087","#0077c8","#00a3e0","#84bd00","#ffcd00"]  // mckinsey
"color": ["#58a6ff","#56d364","#f85149","#e3b341","#bc8cff"]  // dark
```

## 图表数量建议

- 快速模式：1-2 张，每张必须有 `insight` 解读
- 深度模式：4-8 张，每位专家至少贡献 1-2 张
```

---

## references/analysis-frameworks.md

```markdown
# 分析框架方法论（懒加载：第三步开始时读取）

## 框架速查表

| 场景 | 推荐框架 |
|---|---|
| 通用分析起点 | 4W 框架 |
| 确保不遗漏维度 | MECE 原则 |
| 找差距/找原因 | 对比分析法 |
| 流失/转化问题 | 漏斗分析 |
| 用户价值分层 | RFM 分析 |
| 追踪长期趋势 | 同期群分析 |
| 量化各因素贡献 | 归因分析 |

---

## 核心框架详解

### 4W 框架（每位专家必用）

| 维度 | 问题 | 要求 |
|---|---|---|
| What（现状）| 数据呈现了什么？ | 必须有具体数字 |
| Why（原因）| 为什么会这样？ | 标注置信度 |
| Impact（影响）| 对业务有何影响？ | 短期/长期分别说明 |
| Action（行动）| 可以做什么？ | 按优先级排序 |

### MECE 原则

相互独立、完全穷尽——拆分维度示例：
- 时间：日 / 周 / 月 / 季
- 地域：国 / 省 / 市
- 渠道：线上 / 线下 / 自有 / 第三方
- 用户：新 / 活跃老 / 沉默 / 流失

### 对比分析法

| 对比类型 | 公式 | 适用 |
|---|---|---|
| 同比（YoY）| (本期 - 去年同期) / 去年同期 | 季节性判断 |
| 环比（MoM）| (本期 - 上期) / 上期 | 趋势判断 |
| 目标达成率 | 实际 / 目标 | KPI 分析 |

### 漏斗分析

识别转化链路中流失最大的环节：
```
曝光 → 点击 → 注册 → 购买 → 复购
100%   40%    15%    8%     3%
          ↑ 最大流失（25pct），重点优化
```

### RFM 用户价值分层

| 维度 | 含义 | 高价值 |
|---|---|---|
| R（Recency）| 最近购买距今天数 | 越小越好 |
| F（Frequency）| 购买频次 | 越高越好 |
| M（Monetary）| 消费金额 | 越大越好 |

### 同期群分析（Cohort）

按获取时间分组，追踪各批次用户的长期行为：
```
获取月   M1    M2    M3    趋势判断
Jan      100%  45%  32%   →
Feb      100%  48%  35%   产品迭代是否提升留存？
Mar      100%  51%  —
```

### 置信度标注规范

| 级别 | 含义 | 使用场景 |
|---|---|---|
| 置信度：高 | 数据直接支持，无需推断 | "销售额下降了15%" |
| 置信度：中 | 有支撑但存在其他解释 | "可能与促销节奏有关" |
| 置信度：低 | 基于间接证据推断 | "预计受行业整体下行影响" |
```

---

## 注意事项

### 环境验证

```bash
source venv/bin/activate
python -c "import pandas, openpyxl, chardet; print('依赖就绪')"
ls .claude/skills/data-analysis-pro/assets/echarts.min.js
```

### 文件大小参考

| 内容 | 大小 |
|---|---|
| ECharts JS（内嵌一次）| ~1 MB |
| 每张图表数据 | 5-50 KB |
| 典型完整报告（4-8图）| ~1.1-1.5 MB |

### 两个 Skill 的分工

| 场景 | 使用哪个 |
|---|---|
| 快速看数据、简单问答 | 全局 `data-analysis`（无需触发词）|
| 生成正式报告、深度洞察 | 本项目 `data-analysis-pro`（触发词：超级分析）|
