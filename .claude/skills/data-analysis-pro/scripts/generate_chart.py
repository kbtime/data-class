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
                      summary: str = "", style: str = "default",
                      experts: list = None) -> str:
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

    # ── 专家分析区块 ──────────────────────────────────────
    experts_html = ""
    if experts:
        section_labels = {"现状描述": "📊", "原因分析": "🔍", "影响评估": "⚡", "行动建议": "✅"}
        cards = ""
        for expert in experts:
            role     = expert.get("role", "专家")
            sections = expert.get("sections", [])
            sec_html = ""
            for sec in sections:
                t     = sec.get("title", "")
                icon  = section_labels.get(t, "•")
                lines = sec.get("content", "").replace("\n", "<br>")
                sec_html += f"""
                <div class="expert-section">
                  <div class="expert-section-title">{icon} {t}</div>
                  <p>{lines}</p>
                </div>"""
            cards += f"""
            <div class="expert-card">
              <div class="expert-role-badge">{role}</div>
              {sec_html}
            </div>"""
        experts_html = f"""
        <div class="experts-wrapper">
          <h2 class="section-heading">专家独立分析</h2>
          <div class="experts-grid">{cards}</div>
        </div>"""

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
.section-heading{{font-size:18px;font-weight:700;color:{s['accent']};margin:32px 0 16px;
  padding-bottom:8px;border-bottom:2px solid {s['border']}}}
.experts-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:20px;margin-bottom:28px}}
.expert-card{{background:{s['card']};border:1px solid {s['border']};border-radius:10px;
  padding:20px;box-shadow:0 2px 10px rgba(0,0,0,.05)}}
.expert-role-badge{{display:inline-block;background:{s['accent']};color:#fff;font-size:13px;
  font-weight:600;padding:4px 14px;border-radius:20px;margin-bottom:16px}}
.expert-section{{margin-bottom:14px}}
.expert-section-title{{font-size:13px;font-weight:600;color:{s['accent']};margin-bottom:6px}}
.expert-section p{{font-size:13px;line-height:1.8;color:{s['text']};opacity:.9}}
</style>
</head>
<body>
<div class="report-header">
  <h1>{title}</h1>
  <p class="meta">生成时间：{now} · 数据分析专家 Pro v3</p>
</div>
{summary_html}
{experts_html}
<h2 class="section-heading" style="margin-top:8px">数据图表</h2>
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
