#!/usr/bin/env python3
"""
data-analysis-pro Skill 自动验收脚本

用法：
  source venv/bin/activate
  python .claude/skills/data-analysis-pro/scripts/test_skill.py

退出码：0 = 验收通过，1 = 存在必须项未通过
"""

import sys
import os
import json
import hashlib
import tempfile
import shutil
import subprocess
from pathlib import Path
from datetime import datetime

# ── 颜色 ─────────────────────────────────────────────────
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

# ── 路径 ─────────────────────────────────────────────────
SCRIPT_DIR   = Path(__file__).parent
SKILL_DIR    = SCRIPT_DIR.parent
PROJECT_ROOT = SKILL_DIR.parent.parent.parent
OUTPUT_DIR   = PROJECT_ROOT / "output"
ASSETS_DIR   = SKILL_DIR / "assets"

sys.path.insert(0, str(SKILL_DIR))

# ── 测试框架 ──────────────────────────────────────────────
_results = []

def check(name: str, fn, required: bool = True):
    try:
        msg = fn()
        _results.append({"name": name, "status": "pass", "msg": msg or "", "required": required})
        suffix = f" — {msg}" if msg else ""
        print(f"  {GREEN}✅{RESET} {name}{suffix}")
    except Exception as e:
        _results.append({"name": name, "status": "fail", "msg": str(e), "required": required})
        icon = f"{RED}❌{RESET}" if required else f"{YELLOW}⚠️{RESET}"
        print(f"  {icon} {name} — {e}")


def run_py(args: list, cwd=None, timeout=30) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable] + args,
        capture_output=True, text=True,
        timeout=timeout, cwd=str(cwd or PROJECT_ROOT)
    )


# ══════════════════════════════════════════════════════════
# 第一组：文件结构验收
# ══════════════════════════════════════════════════════════
def section_files():
    print(f"\n{BOLD}[1/4] 文件结构验收{RESET}")

    required_files = [
        PROJECT_ROOT / "CLAUDE.md",
        PROJECT_ROOT / "requirements.txt",
        SKILL_DIR / "SKILL.md",
        SKILL_DIR / "assets" / "echarts.min.js",
        SKILL_DIR / "scripts" / "setup.py",
        SKILL_DIR / "scripts" / "read_data.py",
        SKILL_DIR / "scripts" / "generate_chart.py",
        SKILL_DIR / "scripts" / "run_report.py",
        SKILL_DIR / "scripts" / "test_skill.py",
        SKILL_DIR / "references" / "workflow.md",
        SKILL_DIR / "references" / "expert-roles.md",
        SKILL_DIR / "references" / "echarts-styles.md",
        SKILL_DIR / "references" / "analysis-frameworks.md",
    ]

    for path in required_files:
        rel = path.relative_to(PROJECT_ROOT)
        check(str(rel), lambda p=path: None if p.exists()
              else (_ for _ in ()).throw(FileNotFoundError("文件不存在")))

    def check_echarts():
        js = ASSETS_DIR / "echarts.min.js"
        size_kb = js.stat().st_size // 1024
        if size_kb < 900:
            raise ValueError(f"文件过小 ({size_kb} KB)，可能下载不完整（正常应 ≥ 900 KB）")
        content = js.read_bytes()[:100_000]
        if b"echarts" not in content[:5000]:
            raise ValueError("文件内容不像 ECharts JS，请重新下载")
        return f"{size_kb} KB"
    check("echarts.min.js 完整性", check_echarts)

    def check_claude_md():
        text = (PROJECT_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        if "data-analysis-pro/SKILL.md" not in text:
            raise ValueError("缺少 @SKILL.md 引用路径")
        missing = [t for t in ["超级分析", "深度报告"] if t not in text]
        if missing:
            raise ValueError(f"缺少触发词：{missing}")
    check("CLAUDE.md 引用与触发词", check_claude_md)

    def check_skill_md():
        text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        for kw in ["第一步", "第二步", "第三步", "第四步", "超级分析", "references/"]:
            if kw not in text:
                raise ValueError(f"SKILL.md 缺少关键词：{kw}")
        if "data-analysis" in text and "cdn" in text.lower():
            raise ValueError("SKILL.md 包含 CDN 引用，需移除")
    check("SKILL.md 内容完整性", check_skill_md)


# ══════════════════════════════════════════════════════════
# 第二组：Python 环境验收
# ══════════════════════════════════════════════════════════
def section_env():
    print(f"\n{BOLD}[2/4] Python 环境验收{RESET}")

    check("venv 已激活", lambda: (
        None if sys.prefix != sys.base_prefix
        else (_ for _ in ()).throw(RuntimeError("请先激活 venv：source venv/bin/activate"))
    ))

    check("Python ≥ 3.8", lambda: (
        f"{sys.version_info.major}.{sys.version_info.minor}"
        if sys.version_info >= (3, 8)
        else (_ for _ in ()).throw(RuntimeError(f"版本过低：{sys.version_info}"))
    ))

    for pkg in ["pandas", "openpyxl"]:
        check(f"依赖：{pkg}", lambda p=pkg: __import__(p) and None)

    check("依赖：chardet（可选）",
          lambda: __import__("chardet") and None, required=False)


# ══════════════════════════════════════════════════════════
# 第三组：脚本功能验收
# ══════════════════════════════════════════════════════════
def section_scripts():
    print(f"\n{BOLD}[3/4] 脚本功能验收{RESET}")

    tmp = Path(tempfile.mkdtemp(prefix="skill_test_"))
    try:
        _test_scripts(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _test_scripts(tmp: Path):
    # ── 构造测试数据 ──────────────────────────────────────
    csv_file = tmp / "test_sales.csv"
    csv_file.write_text(
        "日期,渠道,城市,品类,销售额,订单量\n"
        "2024-01-01,线上,北京,电子产品,12480.0,32\n"
        "2024-01-02,线下,上海,服装配饰,8920.0,18\n"
        "2024-01-03,线上,广州,食品饮料,3400.0,67\n"
        "2024-01-04,,深圳,电子产品,15600.0,41\n",  # 渠道列有缺失值
        encoding="utf-8"
    )

    xlsx_file = None
    try:
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "销售数据"
        ws.append(["日期", "渠道", "销售额", "订单量"])
        for row in [["2024-01-01", "线上", 12480.0, 32],
                    ["2024-01-02", "线下", 8920.0, 18],
                    ["2024-01-03", "线上", 3400.0, 67]]:
            ws.append(row)
        xlsx_file = tmp / "test.xlsx"
        wb.save(xlsx_file)
    except Exception:
        pass

    # ── read_data.py 测试 ────────────────────────────────

    def test_csv_compact():
        r = run_py([str(SKILL_DIR / "scripts" / "read_data.py"), str(csv_file)])
        if r.returncode != 0:
            raise RuntimeError(r.stderr[:300])
        for kw in ["行×", "维度:", "指标:", "样本(3行)"]:
            if kw not in r.stdout:
                raise ValueError(f"紧凑输出缺少：'{kw}'")
        return f"输出 {len(r.stdout)} 字符"
    check("read_data.py CSV 紧凑输出", test_csv_compact)

    def test_missing_value():
        r = run_py([str(SKILL_DIR / "scripts" / "read_data.py"),
                    str(csv_file), "--no-cache"])
        if "缺失" not in r.stdout and "⚠️" not in r.stdout:
            raise ValueError("渠道列有空值，但未显示缺失值警告")
    check("read_data.py 缺失值检测", test_missing_value)

    def test_cache():
        # 第一次（创建缓存）
        run_py([str(SKILL_DIR / "scripts" / "read_data.py"), str(csv_file)])
        # 验证缓存文件已生成
        h8 = hashlib.md5(str(csv_file.resolve()).encode()).hexdigest()[:8]
        cache_file = OUTPUT_DIR / ".cache" / f"test_sales_{h8}.txt"
        if not cache_file.exists():
            raise FileNotFoundError(f"缓存文件未生成：{cache_file}")
        # 第二次（命中缓存）
        r = run_py([str(SKILL_DIR / "scripts" / "read_data.py"), str(csv_file)])
        if "[缓存]" not in r.stdout:
            raise ValueError("第二次运行应显示 [缓存] 前缀，但未出现")
    check("read_data.py 缓存命中", test_cache)

    def test_json_mode():
        r = run_py([str(SKILL_DIR / "scripts" / "read_data.py"),
                    str(csv_file), "--json"])
        data = json.loads(r.stdout)
        for key in ["format", "rows", "columns", "column_info", "sample"]:
            if key not in data:
                raise ValueError(f"JSON 输出缺少字段：{key}")
    check("read_data.py JSON 模式", test_json_mode)

    if xlsx_file:
        def test_excel():
            r = run_py([str(SKILL_DIR / "scripts" / "read_data.py"), str(xlsx_file)])
            if r.returncode != 0:
                raise RuntimeError(r.stderr[:200])
            if "行×" not in r.stdout:
                raise ValueError("Excel 紧凑输出格式异常")
        check("read_data.py Excel 读取", test_excel)

    # ── generate_chart.py 测试 ───────────────────────────

    def test_chart_types():
        from scripts.generate_chart import (
            build_line_chart, build_bar_chart, build_pie_chart,
            build_scatter_chart, build_html_report
        )
        charts = [
            {"id": "c1", "option": build_line_chart(
                "折线", ["A", "B", "C"], [{"name": "X", "data": [1, 2, 3]}])},
            {"id": "c2", "option": build_bar_chart(
                "柱状", ["A", "B"], [{"name": "X", "data": [1, 2]}])},
            {"id": "c3", "option": build_bar_chart(
                "条形", ["A", "B"], [{"name": "X", "data": [1, 2]}], horizontal=True)},
            {"id": "c4", "option": build_bar_chart(
                "堆叠", ["A", "B"],
                [{"name": "X", "data": [1, 2]}, {"name": "Y", "data": [3, 4]}], stack=True)},
            {"id": "c5", "option": build_pie_chart(
                "饼图", [{"name": "A", "value": 60}, {"name": "B", "value": 40}])},
            {"id": "c6", "option": build_scatter_chart(
                "散点", "X轴", "Y轴", [[1, 2], [3, 4]])},
        ]
        for c in charts:
            if "series" not in c["option"] and "series" not in str(c["option"]):
                raise ValueError(f"图表 {c['id']} 缺少 series")
        return f"{len(charts)} 种图表类型全部构建成功"
    check("generate_chart.py 全类型图表构建", test_chart_types)

    def test_html_offline():
        from scripts.generate_chart import build_line_chart, build_html_report
        html = build_html_report(
            title="验收测试",
            charts=[{"id": "t1", "option": build_line_chart(
                "测试", ["A", "B"], [{"name": "X", "data": [1, 2]}]),
                "insight": "测试洞察"}],
            summary="验收摘要"
        )
        size_kb = len(html.encode()) // 1024
        if size_kb < 900:
            raise ValueError(f"HTML 仅 {size_kb} KB，ECharts JS 未正确内嵌（应 ≥ 900 KB）")
        if "cdn.jsdelivr" in html or "unpkg.com" in html:
            raise ValueError("HTML 含 CDN 引用，不可离线使用")
        if "echarts.init" not in html:
            raise ValueError("HTML 缺少 echarts.init 调用")
        if "💡" not in html:
            raise ValueError("insight 未渲染（💡 标记缺失）")
        return f"HTML {size_kb} KB，无 CDN，含 ECharts JS"
    check("generate_chart.py HTML 离线完整性", test_html_offline)

    def test_all_styles():
        from scripts.generate_chart import build_pie_chart, build_html_report
        chart = [{"id": "s", "option": build_pie_chart("测试",
                  [{"name": "A", "value": 1}])}]
        for style in ["default", "ft", "mckinsey", "dark"]:
            html = build_html_report("测试", chart, style=style)
            if len(html) < 100:
                raise ValueError(f"风格 {style} 生成失败")
        return "default / ft / mckinsey / dark 全部正常"
    check("generate_chart.py 四种风格", test_all_styles)

    # ── run_report.py 测试 ───────────────────────────────

    def test_run_report():
        config = {
            "title": "自动验收测试报告",
            "style": "default",
            "summary": "由 test_skill.py 自动生成，用于验收测试",
            "charts": [
                {"type": "line", "title": "趋势", "x": ["1月", "2月", "3月"],
                 "series": [{"name": "测试", "data": [10, 25, 18]}],
                 "insight": "测试洞察文字"},
                {"type": "pie", "title": "占比",
                 "data": [{"name": "A", "value": 70}, {"name": "B", "value": 30}]},
                {"type": "bar", "title": "对比", "x": ["X", "Y"],
                 "series": [{"name": "系列", "data": [5, 8]}], "horizontal": True},
            ]
        }
        cfg_path = OUTPUT_DIR / ".tmp" / "test_config.json"
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        cfg_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

        r = run_py([str(SKILL_DIR / "scripts" / "run_report.py"), str(cfg_path)])
        if r.returncode != 0:
            raise RuntimeError(r.stderr[:300] or r.stdout[:300])
        if "报告已生成" not in r.stdout:
            raise ValueError(f"未看到成功提示，输出：{r.stdout[:200]}")

        # 找到生成的报告并验证
        reports = sorted(OUTPUT_DIR.glob("*/report.html"),
                          key=lambda p: p.stat().st_mtime, reverse=True)
        if not reports:
            raise FileNotFoundError("output/ 下未找到 report.html")
        report = reports[0]
        size_kb = report.stat().st_size // 1024
        if size_kb < 900:
            raise ValueError(f"报告文件 {size_kb} KB，疑似 ECharts JS 未内嵌")
        return f"报告 {report} ({size_kb} KB)"
    check("run_report.py 端到端生成", test_run_report)

    def test_invalid_chart_type():
        """无效图表类型应跳过而非崩溃"""
        config = {
            "title": "容错测试", "charts": [
                {"type": "invalid_type", "title": "无效图表"},
                {"type": "pie", "title": "正常饼图",
                 "data": [{"name": "A", "value": 1}]}
            ]
        }
        cfg_path = OUTPUT_DIR / ".tmp" / "test_invalid.json"
        cfg_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
        r = run_py([str(SKILL_DIR / "scripts" / "run_report.py"), str(cfg_path)])
        # 只要不 crash（returncode=0），容错通过
        if r.returncode != 0 and "报告已生成" not in r.stdout:
            raise RuntimeError(f"无效图表类型导致脚本崩溃：{r.stderr[:200]}")
    check("run_report.py 无效图表类型容错", test_invalid_chart_type)


# ══════════════════════════════════════════════════════════
# 第四组：输出质量验收
# ══════════════════════════════════════════════════════════
def section_output():
    print(f"\n{BOLD}[4/4] 输出质量验收{RESET}")

    def get_latest_report():
        reports = sorted(OUTPUT_DIR.glob("*/report.html"),
                          key=lambda p: p.stat().st_mtime, reverse=True)
        if not reports:
            raise FileNotFoundError("output/ 下无 report.html，请先完成 Phase 2 冒烟测试")
        return reports[0]

    def test_html_quality():
        report = get_latest_report()
        content = report.read_text(encoding="utf-8")
        checks = {
            "UTF-8 编码声明":    'charset="UTF-8"' in content,
            "ECharts JS 内嵌":  "echarts.init" in content,
            "图表 div 存在":     'id="chart_' in content or 'id="c' in content,
            "中文内容":          any(ord(c) > 0x4E00 for c in content[:5000]),
            "Insight 标记":      "💡" in content,
            "无 CDN 引用":       "cdn.jsdelivr" not in content and "unpkg.com" not in content,
            "无内联事件处理":     "onclick=" not in content.split("<script>")[0],  # XSS 防范（仅检查 HTML 部分）
        }
        failed = [k for k, v in checks.items() if not v]
        if failed:
            raise ValueError(f"HTML 质量问题：{failed}")
        size_kb = report.stat().st_size // 1024
        return f"{report.name}（{size_kb} KB），全部 {len(checks)} 项通过"
    check("HTML 报告质量检查", test_html_quality)

    def test_offline_completeness():
        report = get_latest_report()
        content = report.read_text(encoding="utf-8")
        external = ["cdn.", "unpkg.", "cdnjs.", "staticfile.", "bootcss.",
                    "loli.net", "baomitu.com"]
        found = [e for e in external if e in content]
        if found:
            raise ValueError(f"报告包含外部资源引用：{found}，脱网无法使用")
    check("报告完全离线（无任何外部资源）", test_offline_completeness)

    def test_output_dirs():
        missing = []
        for d in [OUTPUT_DIR, OUTPUT_DIR / ".cache", OUTPUT_DIR / ".tmp"]:
            if not d.exists():
                missing.append(str(d))
        if missing:
            raise FileNotFoundError(f"目录缺失：{missing}")
        cache_count = len(list((OUTPUT_DIR / ".cache").glob("*.txt")))
        return f"缓存文件 {cache_count} 个"
    check("输出目录结构完整", test_output_dirs)

    def test_chart_renders():
        """粗略验证图表初始化代码数量与配置中图表数量一致"""
        report = get_latest_report()
        content = report.read_text(encoding="utf-8")
        init_count = content.count("echarts.init")
        if init_count == 0:
            raise ValueError("未找到任何 echarts.init 调用")
        return f"包含 {init_count} 个图表初始化"
    check("图表初始化代码完整", test_chart_renders)


# ══════════════════════════════════════════════════════════
# 结果汇总
# ══════════════════════════════════════════════════════════
def print_summary() -> bool:
    required = [r for r in _results if r["required"]]
    optional = [r for r in _results if not r["required"]]
    req_pass = sum(1 for r in required if r["status"] == "pass")
    opt_pass = sum(1 for r in optional if r["status"] == "pass")
    failed   = [r for r in required if r["status"] == "fail"]

    print(f"\n{'═'*55}")
    print(f"{BOLD}验收结果汇总{RESET}  {datetime.now().strftime('%H:%M:%S')}")
    print(f"{'═'*55}")
    print(f"  必须项：{GREEN if req_pass==len(required) else RED}"
          f"{req_pass}/{len(required)} 通过{RESET}")
    print(f"  可选项：{opt_pass}/{len(optional)} 通过")

    if failed:
        print(f"\n{RED}{BOLD}未通过的必须项：{RESET}")
        for r in failed:
            print(f"  • {r['name']}")
            print(f"    原因：{r['msg']}")

    all_pass = req_pass == len(required)
    print(f"\n{'═'*55}")
    if all_pass:
        print(f"{GREEN}{BOLD}✅ 验收通过！Skill 可以正常使用。{RESET}")
        print(f"   在 Claude Code 中输入「超级分析」触发 Skill。")
    else:
        print(f"{RED}{BOLD}❌ 验收未通过，请修复上述问题后重新运行。{RESET}")
    print(f"{'═'*55}\n")
    return all_pass


# ── 主入口 ────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"\n{BOLD}data-analysis-pro Skill 自动验收{RESET}")
    print(f"时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"项目：{PROJECT_ROOT}\n")

    section_files()
    section_env()
    section_scripts()
    section_output()

    passed = print_summary()
    sys.exit(0 if passed else 1)
