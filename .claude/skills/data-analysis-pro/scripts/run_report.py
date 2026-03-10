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
        try:
            charts.append({
                "id":      c.get("id", f"chart_{i:03d}"),
                "option":  builder(c),
                "insight": c.get("insight", ""),
                "height":  c.get("height", 400),
            })
        except Exception as e:
            print(f"⚠️ 图表 '{c.get('title', i)}' 构建失败：{e}，已跳过")

    html = build_html_report(
        title   = config.get("title", "数据分析报告"),
        charts  = charts,
        summary = config.get("summary", ""),
        style   = config.get("style", "default"),
        experts = config.get("experts", []),
    )

    output_path = save_report(html, OUTPUT_DIR)
    print(f"✅ 报告已生成：{output_path}")
    print(f"   双击在浏览器中打开，完全离线可用。")


if __name__ == "__main__":
    main()
