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
            col_type = "category" if unique < 100 and unique / n <= 0.5 else "text"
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
    # 兼容 pandas 2.x (object) 和 3.x+ (str)，避免 DeprecationWarning
    try:
        str_cols = df.select_dtypes(include="str").columns
    except Exception:
        str_cols = df.select_dtypes(include="object").columns
    for col in str_cols:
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
            "numeric_stats": numeric_stats(df, col_info),   # 始终计算，紧凑格式需要
            "sample":      df.head(5).astype(str).to_dict(orient="records"),
        }
        if total_rows:
            entry["total_rows"] = total_rows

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
        "numeric_stats": numeric_stats(df, col_info),   # 始终计算，紧凑格式需要
        "sample":      df.head(5).astype(str).to_dict(orient="records"),
    })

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
