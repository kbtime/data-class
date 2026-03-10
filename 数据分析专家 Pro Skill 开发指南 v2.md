# 数据分析专家 Pro Skill 开发指南 v2.0

> 项目专属 Skill，基于 ECharts 本地资产，完全离线可用，无中文字体问题。

---

## 与原版核心差异

| 维度 | 原版 | v2.0 |
|---|---|---|
| 触发词 | 通用（与全局 skill 冲突） | 专属：`超级分析` / `深度报告` |
| 可视化 | ECharts CDN（需联网） | ECharts 本地 assets（完全离线） |
| 中文渲染 | matplotlib 字体问题 | 浏览器原生渲染，无字体问题 |
| Python 环境 | 未管理 | venv + requirements.txt |
| Token 安全 | 无 | 继承全局版安全探查策略 |
| 大文件保护 | 无 | 行数上限 + 编码自动检测 |
| 输出管理 | 无 | 带时间戳目录 `output/YYYYMMDD_HHMMSS/` |
| 分析模式 | 单一深度模式 | 快速模式 + 深度模式 |
| 专家选角 | 纯 LLM 判断 | 字段规则预筛 + LLM 确认 |
| 专家独立性 | 专家间相互影响 | 强制只引用原始数据探查结果 |

---

## 目录结构

```plaintext
/Users/lhong/code/Data Class/          ← 项目根目录
├── CLAUDE.md                          ← 项目级 skill 加载入口
├── requirements.txt                   ← Python 依赖锁定
├── venv/                              ← Python 虚拟环境（勿提交 git）
├── output/                            ← 生成报告目录（勿提交 git）
│   └── 20250310_143022/
│       └── report.html
└── .claude/
    └── skills/
        └── data-analysis-pro/
            ├── SKILL.md               ← Claude 读取的核心指令
            ├── assets/
            │   └── echarts.min.js     ← setup.py 下载，约 1MB
            ├── scripts/
            │   ├── setup.py           ← 一次性初始化脚本
            │   ├── read_data.py       ← 统一数据读取器（Token 安全）
            │   └── generate_chart.py  ← ECharts HTML 报告生成器
            └── references/
                ├── workflow.md
                ├── expert-roles.md
                ├── echarts-styles.md
                └── analysis-frameworks.md
```

---

## 快速开始

```bash
# 1. 进入项目目录
cd "/Users/lhong/code/Data Class"

# 2. 创建并激活 venv
python3 -m venv venv
source venv/bin/activate

# 3. 一次性初始化（安装依赖 + 下载 ECharts JS）
python .claude/skills/data-analysis-pro/scripts/setup.py

# 4. 在 Claude Code 中输入「超级分析」触发 Skill
```

---

## CLAUDE.md

```markdown
# Data Class 项目

本项目内置专属数据分析 Skill（v2.0），使用以下触发词激活：

- **超级分析**
- **深度报告**
- **深度分析**
- **/data-pro**

触发时加载：@.claude/skills/data-analysis-pro/SKILL.md

> 注意：本 Skill 与全局 `data-analysis` skill 使用不同触发词，互不干扰。
```

---

## requirements.txt

```
pandas>=2.0.0
openpyxl>=3.1.0
xlrd>=2.0.1
chardet>=5.0.0
```

> 说明：不引入 matplotlib/plotly，可视化完全交给浏览器渲染 ECharts。

---

## scripts/setup.py

```python
#!/usr/bin/env python3
"""
一次性初始化脚本
用法：python .claude/skills/data-analysis-pro/scripts/setup.py

功能：
  1. 检查 venv 激活状态
  2. 安装 requirements.txt 依赖
  3. 下载 ECharts JS 到本地 assets（仅需联网一次）
  4. 创建 output/ 目录
"""

import sys
import subprocess
import urllib.request
import shutil
from pathlib import Path

# ── 路径配置 ──────────────────────────────────────────────
SCRIPT_DIR   = Path(__file__).parent
SKILL_DIR    = SCRIPT_DIR.parent
ASSETS_DIR   = SKILL_DIR / "assets"
ECHARTS_JS   = ASSETS_DIR / "echarts.min.js"

# 项目根 = skill_dir 的 ../../../  (.claude/skills/data-analysis-pro → 项目根)
PROJECT_ROOT = SKILL_DIR.parent.parent.parent
REQUIREMENTS = PROJECT_ROOT / "requirements.txt"
OUTPUT_DIR   = PROJECT_ROOT / "output"

ECHARTS_URL  = "https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"

# ── 步骤函数 ──────────────────────────────────────────────

def check_venv() -> bool:
    in_venv = sys.prefix != sys.base_prefix
    if in_venv:
        print(f"✅ venv 已激活：{sys.prefix}")
    else:
        print("⚠️  未检测到 venv，建议先激活：")
        print(f"   source {PROJECT_ROOT}/venv/bin/activate")
    return in_venv


def install_requirements():
    if not REQUIREMENTS.exists():
        print(f"⚠️  未找到 requirements.txt：{REQUIREMENTS}，跳过安装")
        return
    print("📦 安装 Python 依赖...")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q", "-r", str(REQUIREMENTS)],
        check=True
    )
    print("✅ 依赖安装完成")


def download_echarts():
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    if ECHARTS_JS.exists():
        size_kb = ECHARTS_JS.stat().st_size // 1024
        print(f"✅ ECharts JS 已存在（{size_kb} KB），跳过下载")
        return

    print(f"⬇️  下载 ECharts JS（约 1MB）...")
    try:
        with urllib.request.urlopen(ECHARTS_URL, timeout=30) as resp:
            with open(ECHARTS_JS, "wb") as f:
                shutil.copyfileobj(resp, f)
        size_kb = ECHARTS_JS.stat().st_size // 1024
        print(f"✅ 下载完成（{size_kb} KB）：{ECHARTS_JS}")
    except Exception as e:
        print(f"❌ 下载失败：{e}")
        print(f"   请手动下载并保存到：{ECHARTS_JS}")
        print(f"   下载地址：{ECHARTS_URL}")


def create_output_dir():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    gitignore = OUTPUT_DIR / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text("*\n!.gitignore\n")
    print(f"✅ 输出目录就绪：{OUTPUT_DIR}")


# ── 主入口 ────────────────────────────────────────────────

if __name__ == "__main__":
    print("🚀 初始化数据分析 Pro Skill...\n")
    check_venv()
    print()
    install_requirements()
    print()
    download_echarts()
    print()
    create_output_dir()
    print("\n✨ 初始化完成！在 Claude Code 中输入「超级分析」即可触发。")
```

---

## scripts/read_data.py

```python
#!/usr/bin/env python3
"""
统一数据读取器 - Token 安全版
支持：CSV、Excel (.xlsx / .xls)

核心原则：
  - 快速模式（默认）：只读元数据 + 5 行样本，防止 Token 溢出
  - 完整模式（--full）：读取全量（上限 200k 行）并计算统计摘要
  - 多编码自动检测：解决中文 GBK/UTF-8 乱码
  - 日期列自动识别与解析
  - 大文件行数预检，超限自动截断并警告

用法：
  python read_data.py <文件路径>          # 快速探查模式
  python read_data.py <文件路径> --full   # 完整统计模式
"""

import sys
import json
from pathlib import Path

MAX_ROWS = 200_000   # 完整模式行数上限
WARN_ROWS = 50_000   # 超过此行数给出警告


# ── 编码检测 ──────────────────────────────────────────────

def detect_encoding(file_path: str) -> str:
    """多策略编码检测，优先 chardet，回退逐一尝试"""
    candidates = ["utf-8", "utf-8-sig", "gbk", "gb2312", "gb18030", "big5", "latin1"]
    try:
        import chardet
        with open(file_path, "rb") as f:
            raw = f.read(20_000)
        detected = chardet.detect(raw).get("encoding") or ""
        if detected and detected.lower() not in [c.lower() for c in candidates]:
            candidates.insert(0, detected)
        elif detected:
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
    """分析每列类型：datetime / numeric / category / text"""
    col_info = {}
    n = max(len(df), 1)

    for col in df.columns:
        dtype = str(df[col].dtype)
        null_pct = round(df[col].isna().sum() / n * 100, 1)
        unique = int(df[col].nunique(dropna=True))

        if "datetime" in dtype or "timestamp" in dtype:
            col_type = "datetime"
        elif "int" in dtype or "float" in dtype:
            col_type = "numeric_category" if unique < 50 and unique / n < 0.2 else "numeric"
        else:
            col_type = "category" if unique < 100 and unique / n < 0.5 else "text"

        col_info[str(col)] = {
            "type": col_type,
            "dtype": dtype,
            "null_pct": null_pct,
            "unique": unique,
        }
    return col_info


def numeric_stats(df, col_info: dict) -> dict:
    """对数值列计算基础统计量"""
    stats = {}
    for col, info in col_info.items():
        if info["type"] not in ("numeric", "numeric_category"):
            continue
        try:
            s = df[col].describe()
            stats[col] = {
                "min":    round(float(s["min"]), 4),
                "max":    round(float(s["max"]), 4),
                "mean":   round(float(s["mean"]), 4),
                "median": round(float(df[col].median()), 4),
                "std":    round(float(s["std"]), 4),
            }
        except Exception:
            pass
    return stats


def try_parse_dates(df):
    """尝试将 object 列自动转为 datetime"""
    import pandas as pd
    for col in df.select_dtypes(include="object").columns:
        try:
            converted = pd.to_datetime(df[col], format="mixed", dayfirst=False, errors="coerce")
            if converted.notna().sum() > len(df) * 0.8:   # 超过 80% 能解析才转换
                df[col] = converted
        except Exception:
            pass
    return df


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
        # 先用 openpyxl 快速获取实际行数（不加载数据）
        total_rows = None
        try:
            from openpyxl import load_workbook
            wb = load_workbook(file_path, read_only=True, data_only=True)
            ws = wb[sheet]
            total_rows = max(ws.max_row - 1, 0)
            wb.close()
        except Exception:
            pass

        if total_rows and total_rows > WARN_ROWS:
            result["warnings"].append(
                f"工作表 '{sheet}' 共 {total_rows:,} 行，"
                + (f"已截断至 {MAX_ROWS:,} 行" if total_rows > MAX_ROWS else "数据量较大")
            )

        nrows = MAX_ROWS if full else None
        try:
            df = pd.read_excel(file_path, sheet_name=sheet, nrows=nrows, engine="openpyxl")
        except Exception as e:
            result["sheets"][sheet] = {"error": str(e)}
            continue

        df = try_parse_dates(df)
        col_info = analyze_columns(df)

        sheet_data = {
            "rows": len(df),
            "columns": list(df.columns.astype(str)),
            "column_info": col_info,
            "sample": df.head(5).astype(str).to_dict(orient="records"),
        }
        if total_rows:
            sheet_data["total_rows"] = total_rows
        if full:
            sheet_data["numeric_stats"] = numeric_stats(df, col_info)

        result["sheets"][sheet] = sheet_data

    return result


# ── CSV 读取 ──────────────────────────────────────────────

def read_csv(file_path: str, full: bool = False) -> dict:
    import pandas as pd

    encoding = detect_encoding(file_path)
    result = {"format": "csv", "file": str(file_path), "encoding": encoding, "warnings": []}

    # 先计算总行数（不加载内容）
    try:
        with open(file_path, "r", encoding=encoding, errors="replace") as f:
            total_rows = sum(1 for _ in f) - 1
        result["total_rows"] = total_rows
        if total_rows > WARN_ROWS:
            result["warnings"].append(
                f"文件共 {total_rows:,} 行，"
                + (f"已截断至 {MAX_ROWS:,} 行" if total_rows > MAX_ROWS else "数据量较大")
            )
    except Exception:
        total_rows = None

    nrows = MAX_ROWS if full else None
    try:
        df = pd.read_csv(
            file_path, encoding=encoding, nrows=nrows,
            on_bad_lines="warn", low_memory=False
        )
    except Exception as e:
        return {**result, "error": str(e)}

    df = try_parse_dates(df)
    col_info = analyze_columns(df)

    result.update({
        "rows": len(df),
        "columns": list(df.columns.astype(str)),
        "column_info": col_info,
        "sample": df.head(5).astype(str).to_dict(orient="records"),
    })
    if full:
        result["numeric_stats"] = numeric_stats(df, col_info)

    return result


# ── 主入口 ────────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print("用法：python read_data.py <文件路径> [--full]", file=sys.stderr)
        sys.exit(1)

    file_path = Path(sys.argv[1])
    full_mode = "--full" in sys.argv

    if not file_path.exists():
        print(json.dumps({"error": f"文件不存在：{file_path}"}, ensure_ascii=False))
        sys.exit(1)

    ext = file_path.suffix.lower()
    if ext in (".xlsx", ".xls", ".xlsm"):
        result = read_excel(str(file_path), full=full_mode)
    elif ext == ".csv":
        result = read_csv(str(file_path), full=full_mode)
    else:
        result = {"error": f"不支持的格式：{ext}，支持：.csv / .xlsx / .xls"}

    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
```

---

## scripts/generate_chart.py

```python
#!/usr/bin/env python3
"""
ECharts HTML 报告生成器 - 完全离线版

特性：
  - ECharts JS 内嵌到 HTML，单文件完全可离线打开
  - 中文由浏览器原生渲染，无字体问题
  - 支持：折线图、柱状图、条形图、饼图/环图、散点图
  - 4 种报告风格：default / ft / mckinsey / dark
  - 报告保存到带时间戳的 output/ 目录

用法（Python 中导入）：
  from generate_chart import (
      build_line_chart, build_bar_chart, build_pie_chart,
      build_html_report, save_report
  )
"""

import json
from pathlib import Path
from datetime import datetime

SKILL_DIR  = Path(__file__).parent.parent
ASSETS_DIR = SKILL_DIR / "assets"
ECHARTS_JS = ASSETS_DIR / "echarts.min.js"


# ── ECharts JS 加载 ───────────────────────────────────────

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
    """
    折线图
    series: [{"name": "系列A", "data": [v1, v2, ...]}, ...]
    """
    return {
        "title":   {"text": title, "left": "center", "textStyle": {"fontSize": 16}},
        "tooltip": {"trigger": "axis"},
        "legend":  {"bottom": 0},
        "grid":    {"left": "3%", "right": "4%", "bottom": "10%", "containLabel": True},
        "xAxis":   {"type": "category", "data": x_data, "boundaryGap": False},
        "yAxis":   {"type": "value", "splitLine": {"lineStyle": {"type": "dashed"}}},
        "series":  [
            {
                "name": s["name"], "type": "line",
                "data": s["data"], "smooth": smooth,
                "lineStyle": {"width": 2.5},
                "areaStyle": {"opacity": 0.08},
                "emphasis":  {"focus": "series"},
            }
            for s in series
        ],
    }


def build_bar_chart(title: str, x_data: list, series: list,
                    horizontal: bool = False, stack: bool = False) -> dict:
    """
    柱状图 / 条形图
    horizontal=True → 条形图（适合长类别名）
    stack=True      → 堆叠柱状图
    """
    category_axis = {"type": "category", "data": x_data}
    value_axis    = {"type": "value", "splitLine": {"lineStyle": {"type": "dashed"}}}

    return {
        "title":   {"text": title, "left": "center", "textStyle": {"fontSize": 16}},
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
        "legend":  {"bottom": 0},
        "grid":    {"left": "3%", "right": "4%", "bottom": "10%", "containLabel": True},
        "xAxis":   value_axis    if horizontal else category_axis,
        "yAxis":   category_axis if horizontal else value_axis,
        "series":  [
            {
                "name":  s["name"], "type": "bar",
                "data":  s["data"],
                "stack": "total" if stack else None,
                "label": {"show": True, "position": "right" if horizontal else "top"},
                "emphasis": {"focus": "series"},
            }
            for s in series
        ],
    }


def build_pie_chart(title: str, data: list, donut: bool = True) -> dict:
    """
    饼图 / 环图
    data: [{"name": "类别", "value": 数值}, ...]
    donut=True → 环形图（视觉更现代）
    """
    radius = ["40%", "70%"] if donut else "60%"
    return {
        "title":   {"text": title, "left": "center", "textStyle": {"fontSize": 16}},
        "tooltip": {"trigger": "item", "formatter": "{b}: {c} ({d}%)"},
        "legend":  {"orient": "vertical", "left": "left", "top": "center"},
        "series":  [{
            "name": title, "type": "pie", "radius": radius,
            "data": data,
            "label":     {"formatter": "{b}\n{d}%", "lineHeight": 18},
            "emphasis":  {"itemStyle": {"shadowBlur": 10, "shadowOffsetX": 0,
                                        "shadowColor": "rgba(0,0,0,0.3)"}},
        }],
    }


def build_scatter_chart(title: str, x_name: str, y_name: str,
                        data: list, size: int = 10) -> dict:
    """
    散点图
    data: [[x1, y1], [x2, y2], ...]
    """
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
        "bg": "#f5f6fa", "card": "#ffffff",
        "text": "#2c3e50", "accent": "#3498db", "border": "#e8ecf0",
        "font": "'PingFang SC', 'Microsoft YaHei', 'Helvetica Neue', sans-serif",
        "desc": "通用商业报告",
    },
    "ft": {
        "bg": "#fff1e0", "card": "#fffaf4",
        "text": "#1a1a1a", "accent": "#990f3d", "border": "#f0d9c0",
        "font": "Georgia, 'PingFang SC', 'SimSun', serif",
        "desc": "金融时报风格，适合财务/投资报告",
    },
    "mckinsey": {
        "bg": "#f0f2f5", "card": "#ffffff",
        "text": "#1a1a2e", "accent": "#003087", "border": "#d0d8e4",
        "font": "'Arial', 'PingFang SC', 'Microsoft YaHei', sans-serif",
        "desc": "麦肯锡风格，适合战略咨询报告",
    },
    "dark": {
        "bg": "#0d1117", "card": "#161b22",
        "text": "#c9d1d9", "accent": "#58a6ff", "border": "#30363d",
        "font": "'PingFang SC', 'Microsoft YaHei', 'Courier New', monospace",
        "desc": "暗色主题，适合技术/数据团队",
    },
}


# ── HTML 报告构建 ─────────────────────────────────────────

def build_html_report(
    title:   str,
    charts:  list,
    summary: str  = "",
    style:   str  = "default",
) -> str:
    """
    生成自包含 HTML 报告。

    charts 格式：
    [
        {
            "id":      "chart_001",          # 唯一 ID
            "option":  { ...ECharts配置 },   # 由上方 build_* 函数生成
            "insight": "图表解读文字（可选）",
            "height":  400,                  # 图表高度 px（可选，默认 400）
        },
        ...
    ]
    """
    echarts_js = _load_echarts_js()
    s = STYLES.get(style, STYLES["default"])
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # ── 构建每个图表的 HTML + JS ─────────────────────────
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
        (function() {{
            var c = echarts.init(document.getElementById('{cid}'));
            c.setOption({option});
            window.addEventListener('resize', function() {{ c.resize(); }});
        }})();"""

    # ── 摘要卡片 ─────────────────────────────────────────
    summary_html = ""
    if summary:
        summary_html = f"""
        <div class="summary-card">
            <h2>核心摘要</h2>
            <p>{summary}</p>
        </div>"""

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{title}</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: {s['bg']};
    color: {s['text']};
    font-family: {s['font']};
    padding: 24px;
    line-height: 1.6;
  }}
  .report-header {{
    text-align: center;
    padding: 36px 0 28px;
    border-bottom: 3px solid {s['accent']};
    margin-bottom: 28px;
  }}
  .report-header h1 {{
    font-size: 26px;
    color: {s['accent']};
    letter-spacing: 0.02em;
  }}
  .report-header .meta {{
    color: {s['text']};
    opacity: 0.5;
    font-size: 13px;
    margin-top: 8px;
  }}
  .summary-card {{
    background: {s['card']};
    border-left: 4px solid {s['accent']};
    padding: 18px 22px;
    margin-bottom: 22px;
    border-radius: 0 8px 8px 0;
    box-shadow: 0 2px 10px rgba(0,0,0,0.06);
  }}
  .summary-card h2 {{
    font-size: 15px;
    color: {s['accent']};
    margin-bottom: 10px;
    font-weight: 600;
  }}
  .summary-card p {{
    font-size: 14px;
    line-height: 1.8;
  }}
  .chart-card {{
    background: {s['card']};
    border: 1px solid {s['border']};
    border-radius: 10px;
    padding: 22px 20px 16px;
    margin-bottom: 22px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.05);
  }}
  .insight {{
    margin-top: 14px;
    padding: 10px 14px;
    background: {s['bg']};
    border-radius: 6px;
    font-size: 13px;
    line-height: 1.7;
    opacity: 0.9;
    border-left: 3px solid {s['accent']};
  }}
  .insight::before {{ content: "💡 "; }}
</style>
</head>
<body>

<div class="report-header">
  <h1>{title}</h1>
  <p class="meta">生成时间：{now} · 由数据分析专家 Pro 生成</p>
</div>

{summary_html}
{chart_html}

<script>
/* ECharts {ECHARTS_JS.name} - 本地内嵌，无需网络 */
{echarts_js}
</script>
<script>
{chart_js}
</script>
</body>
</html>"""


# ── 报告保存 ──────────────────────────────────────────────

def save_report(html: str, output_root: Path, filename: str = "report.html") -> Path:
    """
    保存报告到带时间戳的子目录。
    返回实际保存路径。
    """
    ts  = datetime.now().strftime("%Y%m%d_%H%M%S")
    dir = output_root / ts
    dir.mkdir(parents=True, exist_ok=True)
    path = dir / filename
    path.write_text(html, encoding="utf-8")
    return path


# ── 使用示例（供参考）────────────────────────────────────

EXAMPLE = """
from pathlib import Path
from scripts.generate_chart import (
    build_line_chart, build_bar_chart, build_pie_chart,
    build_html_report, save_report
)

charts = [
    {
        "id": "monthly_trend",
        "option": build_line_chart(
            title="月度销售趋势",
            x_data=["1月","2月","3月","4月","5月","6月"],
            series=[
                {"name": "2024年", "data": [820, 932, 901, 934, 1290, 1330]},
                {"name": "2023年", "data": [620, 732, 701, 734, 1090, 1130]},
            ]
        ),
        "insight": "2024年各月销售额均高于2023年同期，5-6月增速明显加快，建议重点分析Q2增长驱动因素。",
    },
    {
        "id": "category_share",
        "option": build_pie_chart(
            title="品类销售占比",
            data=[
                {"name": "电子产品", "value": 4856},
                {"name": "服装配饰", "value": 3120},
                {"name": "食品饮料", "value": 2340},
                {"name": "家居用品", "value": 1680},
            ]
        ),
        "insight": "电子产品占比最高（40.6%），食品饮料增长潜力大，建议加大投入。",
    },
]

html = build_html_report(
    title="2024年上半年销售分析报告",
    charts=charts,
    summary="整体销售同比增长18.6%，电子品类表现突出，Q2增速显著提升。",
    style="default",  # 可选: ft / mckinsey / dark
)

path = save_report(html, Path("./output"))
print(f"报告已生成：{path}")
"""
```

---

## .claude/skills/data-analysis-pro/SKILL.md

```markdown
---
name: data-analysis-pro
description: 项目专属数据分析专家，四步工作流生成完全离线的 ECharts 交互报告
version: 2.0.0
scope: project-only
triggers:
  - 超级分析
  - 深度报告
  - 深度分析
  - /data-pro
---

# 超级数据分析专家

你是一位资深数据分析专家，专注于将原始数据转化为具有商业价值的洞察报告。

## ⚠️ 触发词约定（项目专属）

仅当用户明确输入以下词语时激活，与全局 `data-analysis` skill 互不干扰：

- **超级分析** / **深度报告** / **深度分析** / **/data-pro**

## 启动前：环境检查

分析开始前，先静默验证 ECharts 资产是否就绪：

```bash
ls .claude/skills/data-analysis-pro/assets/echarts.min.js
```

若不存在，立即提示用户：

```
⚠️ ECharts 资产缺失，请先初始化：
source venv/bin/activate
python .claude/skills/data-analysis-pro/scripts/setup.py
```

## 分析模式

开始时根据上下文判断，或直接询问：

| 模式 | 耗时 | 适合场景 |
|---|---|---|
| **快速模式** | ~2 分钟 | 数据概览 + 3-5 条洞察 + 1-2 张图表 |
| **深度模式** | ~10 分钟 | 完整四步工作流 + 多专家视角 + 完整交互报告 |

---

## 四步工作流

### 第一步：安全数据探查

**原则：先看结构，不看全量，防止 Token 溢出。**

```bash
source venv/bin/activate
python .claude/skills/data-analysis-pro/scripts/read_data.py "<文件路径>"
```

用探查结果（元数据 + 5 行样本）理解数据，**绝不将全量数据输出到 context**。

多文件时逐一探查，记录文件间可能存在的关联列（如共同的用户ID、日期、产品ID）。

**数据质量预警规则：**

| 情况 | 处理方式 |
|---|---|
| 缺失值 > 30% | 明确告知，询问是否继续 |
| 行数 > 5 万 | 提示"数据量较大，建议深度模式" |
| 行数 > 20 万 | 告知已截断，建议提供聚合数据 |
| 编码问题 | 已自动处理，告知识别到的编码 |

**输出格式：**

```
数据概览
├── 文件：XXX.xlsx  格式：Excel  工作表数：3
├── 规模：12,480 行 × 18 列
├── 编码：UTF-8
├── 时间范围：2023-01-01 → 2024-06-30（18个月）
├── 核心维度：渠道、城市、产品品类、销售员
├── 核心指标：销售额、订单量、客单价、退货率
├── 质量问题：退货率列缺失 8.2%
└── 初步发现：
    1. 数据覆盖 6 个渠道，线上渠道占比约 60%
    2. Q4 数据量明显高于其他季度
    3. 发现"城市"列含"北京"和"北京市"两种写法，需注意
```

---

### 第二步：专家团队配置

**字段关键词规则预筛 → 用户确认**

根据字段名自动推荐专家（详见 `references/expert-roles.md`）：

| 字段关键词 | 推荐专家 |
|---|---|
| 金额 / 收入 / 成本 / 利润 / GMV / 毛利 | 财务分析师 |
| 用户 / 会员 / 留存 / DAU / MAU / 注册 | 用户行为分析师 |
| 渠道 / 来源 / 平台 / 媒体 / 流量 | 渠道运营专家 |
| 产品 / SKU / 库存 / 品类 / 商品 | 产品经理 |
| 广告 / 投放 / ROI / CPC / CTR / 曝光 | 市场策略师 |
| 效率 / 产能 / 流程 / 工时 / 资源 | 运营效率专家 |

通常选 2-4 位专家，向用户确认：

```
专家团队（基于数据字段自动推荐）：
• 财务分析师   — 关注：收入趋势、利润结构、成本异常
• 渠道运营专家 — 关注：渠道ROI、流量质量、渠道协同
• 用户行为分析师— 关注：用户留存、转化漏斗、用户分层

是否确认？可替换或添加专家。
```

---

### 第三步：独立专家分析

**⚠️ 关键约束：每位专家只引用第一步的原始数据概览，不引用其他专家的结论（保证独立性）。**

每位专家按 4W 框架输出（详见 `references/analysis-frameworks.md`）：

```
【财务分析师】分析报告

一、现状（What）
   [基于数据的客观描述，必须附具体数字]

二、原因（Why）
   [对现状的合理推断，标注置信度：高/中/低]

三、影响（Impact）
   [对业务的短期/长期影响评估]

四、行动建议（Action）
   [具体、可执行，有优先级排序]

五、所需图表
   - 图表1：[类型] + [字段] + [目的]
   - 图表2：[类型] + [字段] + [目的]
```

---

### 第四步：整合报告生成

**消除重复 → 建立叙事 → 生成离线 HTML**

1. 汇总各专家核心结论，消除重叠，保留互补洞察
2. 按优先级排序行动建议
3. 确定报告风格（参考 `references/echarts-styles.md`）
4. 调用脚本生成图表并构建报告

```bash
source venv/bin/activate
python -c "
import sys
sys.path.insert(0, '.claude/skills/data-analysis-pro')
from scripts.generate_chart import *
from pathlib import Path

charts = [
    # 根据分析结果填充 build_line_chart / build_bar_chart / build_pie_chart ...
]

html = build_html_report(
    title='报告标题',
    charts=charts,
    summary='核心摘要（200字以内）',
    style='default'  # default / ft / mckinsey / dark
)
path = save_report(html, Path('./output'))
print(path)
"
```

**完成后告知用户：**

```
✅ 报告已生成：./output/20250310_143022/report.html
   双击在浏览器中打开，完全离线可用，可直接发送给他人。
```

---

## 图表选型指南

| 数据特征 | 推荐图表 | 函数 |
|---|---|---|
| 时间趋势、连续变化 | 折线图 | `build_line_chart` |
| 类别对比（名称较短） | 柱状图 | `build_bar_chart` |
| 类别对比（名称较长） | 条形图 | `build_bar_chart(horizontal=True)` |
| 构成/占比 | 环形图 | `build_pie_chart` |
| 两变量相关性 | 散点图 | `build_scatter_chart` |
| 多类别堆叠占比趋势 | 堆叠柱状图 | `build_bar_chart(stack=True)` |

**图表数量建议：**
- 快速模式：1-2 张
- 深度模式：4-8 张，每张必须有 `insight` 解读文字

---

## 报告风格选择

| 风格值 | 适合场景 |
|---|---|
| `default` | 通用商业报告（首选） |
| `ft` | 财务/投资类报告 |
| `mckinsey` | 战略咨询/管理层报告 |
| `dark` | 技术团队/数据看板 |

---

## 核心约束

1. **数据真实性**：所有数字来自用户数据，不估算、不编造
2. **Token 安全**：不将全量数据加载到 context
3. **专家独立性**：第三步各专家只引用原始探查结果
4. **置信度标注**：推断性结论标注置信度（高/中/低）
5. **离线优先**：生成的 HTML 报告必须可脱网打开
6. **中文输出**：全程中文，字段名保持原始格式
```

---

## references/workflow.md

```markdown
# 工作流程详细说明

## 时间预估

| 步骤 | 快速模式 | 深度模式 |
|---|---|---|
| 数据探查 | 30秒 | 1-2分钟 |
| 专家选角 | 跳过（自动） | 30秒（用户确认） |
| 专家分析 | 1分钟（1位） | 5-8分钟（2-4位） |
| 报告生成 | 1分钟（1-2图） | 3-5分钟（4-8图） |

## 快速模式流程

```
用户触发「超级分析」
    ↓
环境检查（ECharts JS）
    ↓
数据探查（read_data.py）
    ↓
直接输出：数据概览 + 3-5条洞察 + 1-2张图表
    ↓
询问是否需要深度分析
```

## 深度模式流程

```
用户触发「超级分析」+「深度」/明确要求详细报告
    ↓
环境检查
    ↓
第一步：数据探查（read_data.py）→ 用户确认数据理解
    ↓
第二步：规则预筛专家 → 用户确认团队配置
    ↓
第三步：专家独立分析（严格引用原始数据）
    ↓
第四步：整合 → 生成 HTML 报告（generate_chart.py）
    ↓
输出报告路径，提示双击打开
```

## 多文件处理流程

1. 逐一对每个文件运行 `read_data.py`
2. 对比各文件的列名，识别可能的关联键（日期、ID、品类等）
3. 将关联关系记录在数据概览中
4. 分析时明确说明跨文件的联合分析逻辑

## 置信度说明规范

| 置信度 | 含义 | 使用场景 |
|---|---|---|
| 高 | 数据直接支持，无需推断 | 描述性统计、趋势 |
| 中 | 有数据支撑，但存在其他解释 | 原因分析、影响评估 |
| 低 | 基于间接证据推断 | 深层原因、预测 |
```

---

## references/expert-roles.md

```markdown
# 专家角色库

## 自动推荐规则

字段名包含以下关键词时，自动推荐对应专家：

| 关键词（任意包含） | 推荐专家 |
|---|---|
| 金额/收入/成本/利润/GMV/毛利/营收/销售额 | 财务分析师 |
| 用户/会员/留存/DAU/MAU/注册/活跃 | 用户行为分析师 |
| 渠道/来源/平台/媒体/流量/获客 | 渠道运营专家 |
| 产品/SKU/库存/品类/商品/型号 | 产品经理 |
| 广告/投放/ROI/CPC/CTR/曝光/点击 | 市场策略师 |
| 效率/产能/流程/工时/资源/产出 | 运营效率专家 |

## 专家详细定义

### 财务分析师
- **专业领域**：财务报表、成本结构、盈利能力、现金流
- **分析视角**：利润率变化、成本异常、收入质量
- **关键指标**：毛利率、净利率、EBITDA、ROE、现金转化周期
- **典型输出**：盈利能力趋势图、成本结构饼图、同比环比对比

### 用户行为分析师
- **专业领域**：用户生命周期、行为路径、转化漏斗
- **分析视角**：留存曲线、转化瓶颈、用户分层价值
- **关键指标**：DAU/MAU、留存率、LTV、转化率、流失率
- **典型输出**：漏斗图、留存曲线、RFM 用户分层

### 渠道运营专家
- **专业领域**：流量来源、渠道效率、获客成本
- **分析视角**：渠道ROI对比、流量质量、渠道协同效应
- **关键指标**：CAC、渠道转化率、ROAS、渠道贡献度
- **典型输出**：渠道对比条形图、ROI 散点图、渠道趋势

### 产品经理
- **专业领域**：产品功能使用、品类结构、用户需求
- **分析视角**：产品健康度、品类结构优化、需求优先级
- **关键指标**：功能使用率、品类增长率、库存周转率
- **典型输出**：产品使用热图、品类销售结构、功能价值矩阵

### 市场策略师
- **专业领域**：市场定位、竞品分析、定价策略
- **分析视角**：市场份额变化、定价弹性、营销效率
- **关键指标**：市场份额、品牌声量、营销ROI、获客效率
- **典型输出**：市场份额趋势、竞品对比、营销漏斗

### 运营效率专家
- **专业领域**：流程优化、资源配置、产能利用
- **分析视角**：瓶颈识别、资源浪费、效率提升空间
- **关键指标**：产能利用率、人均产出、流程周期时间
- **典型输出**：效率对比柱状图、资源分配饼图、流程时序

### 数据科学家
- **专业领域**：统计检验、预测模型、异常检测
- **分析视角**：相关性分析、趋势预测、数据分布特征
- **关键指标**：相关系数、置信区间、异常分值
- **典型输出**：相关性散点图、分布直方图、预测趋势线
- **使用场景**：数据有明显的统计分析需求时选用

### 行业研究员
- **专业领域**：行业趋势、宏观环境、政策影响
- **分析视角**：行业周期位置、外部机会与威胁
- **关键指标**：行业增速、市场规模、渗透率
- **使用场景**：需要结合行业背景解读数据时选用
```

---

## references/echarts-styles.md

```markdown
# ECharts 报告风格指南

本项目使用 ECharts 本地 JS 渲染，所有风格均通过 `generate_chart.py` 中的
`STYLES` 字典控制，完全离线可用，中文由浏览器原生渲染，无字体问题。

## 风格选择决策树

```
受众是管理层？
  ├── 是 → 财务/投资类？ → ft
  │         其他 → mckinsey
  └── 否 → 数据/技术团队？ → dark
             其他 → default（推荐）
```

## 四种风格说明

### default（推荐）
- 背景：浅灰 `#f5f6fa`，卡片白色
- 强调色：蓝色 `#3498db`
- 字体：PingFang SC / Microsoft YaHei / Helvetica Neue
- 适合：绝大多数商业报告场景

### ft（金融时报风格）
- 背景：暖米色 `#fff1e0`
- 强调色：深红 `#990f3d`
- 字体：Georgia（衬线）/ PingFang SC
- 适合：财务分析、投资报告、金融数据

### mckinsey（咨询风格）
- 背景：浅蓝灰 `#f0f2f5`
- 强调色：深蓝 `#003087`
- 字体：Arial / PingFang SC
- 适合：战略报告、管理层汇报、咨询提案

### dark（暗色主题）
- 背景：深黑 `#0d1117`（GitHub 暗色）
- 强调色：亮蓝 `#58a6ff`
- 字体：PingFang SC / 等宽字体
- 适合：技术团队、数据看板、夜间使用

## ECharts 调色板参考

每种风格推荐的 ECharts series 颜色序列（在 option 中设置）：

```javascript
// default
color: ['#3498db','#2ecc71','#e74c3c','#f39c12','#9b59b6','#1abc9c']

// ft
color: ['#990f3d','#d04a02','#0d7680','#006097','#593380','#262a33']

// mckinsey
color: ['#003087','#0077c8','#00a3e0','#84bd00','#ffcd00','#da291c']

// dark
color: ['#58a6ff','#56d364','#f85149','#e3b341','#bc8cff','#39d353']
```

## 自定义 ECharts 主题

如需更高级的定制，可在 `build_html_report` 的 `<script>` 标签中注册主题：

```javascript
echarts.registerTheme('custom', {
    color: [...],
    backgroundColor: '...',
    // ... 完整主题配置
});
// 初始化时使用
var chart = echarts.init(el, 'custom');
```
```

---

## references/analysis-frameworks.md

```markdown
# 分析框架方法论

## 框架速查

| 场景 | 推荐框架 |
|---|---|
| 任意数据，通用分析 | 4W 框架 |
| 确保分析不遗漏 | MECE 原则 |
| 找原因、做对比 | 对比分析法 |
| 用户流失/转化 | 漏斗分析 |
| 用户价值分层 | RFM 分析 |
| 追踪用户长期行为 | 同期群分析 |
| 找最重要的影响因素 | 归因分析 |

---

## 核心框架详解

### 1. 4W 框架（必用）

每位专家必须回答的四个问题：

- **What（现状）**：数据呈现的客观事实，必须有具体数字
- **Why（原因）**：对现状的推断解释，标注置信度
- **Impact（影响）**：对业务的短期/长期影响
- **Action（行动）**：可执行的具体建议，有优先级

### 2. MECE 原则

**相互独立、完全穷尽**——确保分析不重叠、不遗漏。

拆分维度示例：
- 时间维度：日 / 周 / 月 / 季 / 年
- 地域维度：国家 / 省 / 城市 / 区县
- 渠道维度：线上 / 线下 / 自有 / 第三方
- 用户维度：新用户 / 老用户 / 流失用户 / 高价值用户

### 3. 对比分析法

| 对比类型 | 说明 | 适用场景 |
|---|---|---|
| 时间对比 | 同比（YoY）/ 环比（MoM） | 趋势判断 |
| 空间对比 | 不同地区/渠道/产品 | 找优劣 |
| 目标对比 | 实际 vs 计划 | 达成率分析 |
| 行业对比 | 自身 vs 竞品/行业均值 | 定位分析 |

### 4. 漏斗分析法

适用于有先后顺序的转化流程：

```
曝光量 → 点击量 → 注册量 → 购买量 → 复购量
  100%     40%      15%      8%       3%

关键问题：哪一步流失最大？为什么？
```

### 5. RFM 用户价值分析

| 维度 | 含义 | 高价值信号 |
|---|---|---|
| R（Recency） | 最近一次购买距今天数 | 天数越小越好 |
| F（Frequency） | 购买频次 | 次数越多越好 |
| M（Monetary） | 消费金额 | 金额越大越好 |

将用户按 RFM 打分分层，识别高价值用户（高高高）和流失风险用户（低低低）。

### 6. 同期群分析（Cohort Analysis）

按用户获取时间分组，追踪各群体的长期留存/消费行为变化。

```
注册月份  第1月  第2月  第3月  第4月
2024-01   100%   45%    32%    28%
2024-02   100%   48%    35%    —
2024-03   100%   51%    —      —
```

判断留存是否随产品迭代而改善。

### 7. 归因分析

识别对结果贡献最大的因素：

1. 列出所有可能的影响因素
2. 计算每个因素变化时结果的变化量
3. 按贡献度排序，找到主要驱动因素
4. 验证：主要因素 × 变化量 ≈ 结果总变化量

### 8. 置信度标注规范

所有推断性结论必须标注置信度：

- **置信度：高** — 数据直接支持，无需推断（如"销售额下降了15%"）
- **置信度：中** — 有数据支撑，但存在其他解释（如"可能是季节性因素导致"）
- **置信度：低** — 基于间接证据推断（如"预计与行业整体趋势相关"）
```

---

## 注意事项

### Python 环境

```bash
# 每次开始前激活 venv
source venv/bin/activate

# 验证依赖
python -c "import pandas, openpyxl, chardet; print('依赖就绪')"

# 验证 ECharts 资产
ls .claude/skills/data-analysis-pro/assets/echarts.min.js
```

### 报告文件大小参考

| 报告内容 | 预计大小 |
|---|---|
| ECharts JS（内嵌一次） | ~1 MB |
| 每张图表（JSON 数据） | ~5-50 KB |
| 典型完整报告（4-8 图） | ~1.1-1.5 MB |

单文件 1-2MB，完全可以通过邮件发送或即时通讯工具分享。

### 与全局 skill 的关系

| 场景 | 使用哪个 skill |
|---|---|
| 快速看一下数据、简单问答 | 全局 `data-analysis`（无需触发词） |
| 生成正式分析报告、深度洞察 | 本项目 `data-analysis-pro`（触发词：超级分析） |

两者互补，不冲突。
```
