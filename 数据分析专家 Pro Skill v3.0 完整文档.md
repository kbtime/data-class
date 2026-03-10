# 数据分析专家 Pro Skill v3.0 — 完整文档

> 版本：3.0.0 · 验收状态：✅ 34/34 全通过 · 最后更新：2026-03-10

---

## 目录

1. [Skill 概述](#1-skill-概述)
2. [文件结构](#2-文件结构)
3. [快速部署](#3-快速部署)
4. [使用方法](#4-使用方法)
5. [四步工作流详解](#5-四步工作流详解)
6. [专家角色库](#6-专家角色库)
7. [报告风格系统](#7-报告风格系统)
8. [分析框架方法论](#8-分析框架方法论)
9. [脚本 API 参考](#9-脚本-api-参考)
10. [图表配置规范](#10-图表配置规范)
11. [核心约束](#11-核心约束)
12. [完整代码清单](#12-完整代码清单)

---

## 1. Skill 概述

**数据分析专家 Pro** 是一个嵌入 Claude Code 项目的专属 Skill，输入触发词即可启动完整的数据分析流程，从原始 CSV/Excel 文件输出一份专业的多专家深度分析 HTML 报告。

### 核心特性

| 特性 | 说明 |
|------|------|
| Token 高效 | 紧凑文本输出，探查结果约 200 token（vs JSON 的 1000+ token）|
| 多专家视角 | 2–4 位专家独立分析，各自使用不同框架，互不引用 |
| 自动风格选择 | 根据数据场景自动选择 4 种报告风格，无需手动指定 |
| 完全离线 | ECharts 5.4.3 内嵌于 HTML（~1000 KB），脱网可打开 |
| MD5 缓存 | 相同文件秒级复用探查结果，支持 `--no-cache` 强制刷新 |
| 自动验收 | 34 项自动化验收测试，一键确认 Skill 完整性 |

### 触发词

```
超级分析 / 深度报告 / 深度分析 / /data-pro
```

---

## 2. 文件结构

```
项目根目录/
├── CLAUDE.md                                    # 触发词配置（必须）
├── requirements.txt                             # Python 依赖
├── venv/                                        # Python 虚拟环境
├── output/                                      # 报告输出目录（自动创建）
│   ├── .cache/                                  # 探查结果缓存
│   ├── .tmp/                                    # 临时文件（charts_config.json）
│   └── YYYYMMDD_HHMMSS/
│       └── report.html                          # 生成的报告
└── .claude/
    └── skills/
        └── data-analysis-pro/
            ├── SKILL.md                         # Skill 主指令（Claude 读取）
            ├── assets/
            │   └── echarts.min.js               # ECharts 5.4.3 离线包（1000 KB）
            ├── scripts/
            │   ├── setup.py                     # 一键初始化
            │   ├── read_data.py                 # 数据探查器
            │   ├── generate_chart.py            # HTML 报告构建器
            │   ├── run_report.py                # JSON 配置执行器
            │   └── test_skill.py                # 自动验收脚本
            └── references/                      # 懒加载参考文档
                ├── workflow.md                  # 工作流详情
                ├── expert-roles.md              # 专家角色定义
                ├── echarts-styles.md            # 风格决策树
                └── analysis-frameworks.md       # 分析方法论
```

---

## 3. 快速部署

### 前置要求

- Python 3.8+
- 网络连接（仅首次 setup 时需要，用于下载 ECharts JS）

### 步骤

```bash
# 1. 进入项目目录
cd "你的项目目录"

# 2. 创建虚拟环境
python3 -m venv venv
source venv/bin/activate          # macOS/Linux
# venv\Scripts\activate           # Windows

# 3. 一键初始化（安装依赖 + 下载 ECharts JS + 创建输出目录）
python .claude/skills/data-analysis-pro/scripts/setup.py

# 4. 验收测试（确认一切正常）
python .claude/skills/data-analysis-pro/scripts/test_skill.py
```

预期输出：
```
✅ 验收通过！Skill 可以正常使用。
   在 Claude Code 中输入「超级分析」触发 Skill。
```

### CLAUDE.md 配置

项目根目录的 `CLAUDE.md` 必须包含以下内容：

```markdown
# 项目名称

本项目内置专属数据分析 Skill（v3.0），使用以下触发词激活：

- **超级分析** / **深度报告** / **深度分析** / **/data-pro**

触发时加载：@.claude/skills/data-analysis-pro/SKILL.md
```

---

## 4. 使用方法

### 启动分析

在 Claude Code 对话中输入：

```
超级分析 sales_data.xlsx
```

或直接说：

```
对 data/Q1报告.csv 做深度分析
```

### 模式选择

| 模式 | 适用场景 | 时长 | 图表数 |
|------|----------|------|--------|
| **快速模式** | 快速探查，初步洞察 | ~2 分钟 | 1–2 张 |
| **深度模式** | 完整多专家报告 | ~10 分钟 | 4–8 张 |

Claude 根据上下文自动判断模式，也可在触发词后说明：

```
超级分析 sales.xlsx 快速看一下
超级分析 sales.xlsx 深度报告
```

### 缓存控制

```bash
# 正常（自动读缓存）
python read_data.py data.csv

# 强制刷新缓存
python read_data.py data.csv --no-cache

# 完整统计（不使用缓存，输出更多字段统计）
python read_data.py data.csv --full

# JSON 格式输出（机器处理）
python read_data.py data.csv --json
```

---

## 5. 四步工作流详解

### 第一步：数据探查

```bash
source venv/bin/activate
python .claude/skills/data-analysis-pro/scripts/read_data.py "<文件路径>"
```

**输出示例（紧凑文本格式）：**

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

**数据质量处理规则：**

| 情况 | 处理方式 |
|------|----------|
| 缺失值 > 30% | 告知用户，询问是否继续 |
| 行数 > 5 万 | 建议使用深度模式 |
| 行数 > 20 万 | 告知已截断至 20 万行 |
| 重复文件 | 自动读取 MD5 缓存，秒级复用 |

---

### 第二步：专家选角（深度模式）

> 此步骤开始时读取：`references/expert-roles.md`

按字段关键词自动推荐专家团队，展示给用户确认后继续：

```
推荐分析团队：
  ✅ 财务分析师（字段包含：销售额、收入）
  ✅ 产品经理（字段包含：SKU、品类、商品）
  ✅ 运营效率专家（字段包含：订单量、效率）

确认继续？
```

---

### 第三步：独立专家分析（深度模式）

> 此步骤开始时读取：`references/analysis-frameworks.md`

**关键约束：每位专家只引用第一步探查结果，不引用其他专家结论。**

每位专家以散文形式输出，结构固定为：

1. **现状描述** — 基于数据的客观叙述，必须包含具体数字
2. **原因分析** — 推断解释，标注置信度（高 / 中 / 低）
3. **影响评估** — 对业务的短期和长期影响
4. **行动建议** — 具体可执行，按优先级排序
5. **所需图表** — 列出类型和对应字段（供第四步使用）

---

### 第四步：整合报告生成

> 此步骤开始时读取：`references/echarts-styles.md`

**4a. 自动选择报告风格**

根据数据场景和受众自动判断风格（无需用户手动指定）：

```
受众是管理层？
  ├─ 是 → 财务/投资场景 → ft（金融时报暖红风格）
  │         其他管理场景 → mckinsey（战略咨询深蓝风格）
  └─ 否 → 技术/数据团队 → dark（暗底亮色风格）
             通用场景    → default（蓝色系通用风格）
```

**4b. 生成图表配置文件**

写入 `output/.tmp/charts_config.json`（见[第 10 节](#10-图表配置规范)）

**4c. 执行报告生成**

```bash
python .claude/skills/data-analysis-pro/scripts/run_report.py output/.tmp/charts_config.json
```

输出：`output/YYYYMMDD_HHMMSS/report.html`（双击即可在浏览器打开，完全离线）

---

## 6. 专家角色库

### 字段关键词 → 专家推荐规则

| 字段包含关键词 | 推荐专家 |
|---|---|
| 金额 / 收入 / 成本 / 利润 / GMV / 毛利 / 营收 / 销售额 | 财务分析师 |
| 用户 / 会员 / 留存 / DAU / MAU / 注册 / 活跃 / 流失 | 用户行为分析师 |
| 渠道 / 来源 / 平台 / 媒体 / 流量 / 获客 / 推广 | 渠道运营专家 |
| 产品 / SKU / 库存 / 品类 / 商品 / 型号 / 规格 | 产品经理 |
| 广告 / 投放 / ROI / CPC / CTR / 曝光 / 点击 / 转化 | 市场策略师 |
| 效率 / 产能 / 流程 / 工时 / 资源 / 排班 / 产出 | 运营效率专家 |

### 专家详细定义

#### 财务分析师
- **专业领域**：财务报表、成本结构、盈利能力、现金流
- **分析视角**：利润率变化、成本异常、收入质量、财务健康度
- **关键指标**：毛利率、净利率、EBITDA、ROE、现金转化周期
- **典型图表**：盈利趋势折线、成本结构饼图、同比环比柱状图

#### 用户行为分析师
- **专业领域**：用户生命周期、行为路径、转化漏斗、留存
- **分析视角**：留存曲线形态、转化瓶颈定位、用户价值分层
- **关键指标**：DAU/MAU、次日/7日/30日留存、LTV、转化率
- **典型图表**：漏斗图、留存曲线、RFM 用户分层散点

#### 渠道运营专家
- **专业领域**：流量来源、渠道效率、获客成本、渠道组合
- **分析视角**：渠道ROI对比、流量质量差异、渠道协同效应
- **关键指标**：CAC、渠道转化率、ROAS、渠道贡献占比
- **典型图表**：渠道ROI对比条形图、渠道趋势折线、来源饼图

#### 产品经理
- **专业领域**：产品功能使用、品类结构、用户需求满足度
- **分析视角**：产品健康度、品类结构优化机会、需求优先级
- **关键指标**：功能使用率、品类增长率、库存周转、NPS
- **典型图表**：品类销售结构、功能使用频次、产品生命周期

#### 市场策略师
- **专业领域**：市场定位、竞品分析、定价策略、品牌声量
- **分析视角**：市场份额变化趋势、定价弹性、营销效率
- **关键指标**：市场份额、品牌声量、营销ROI、获客效率
- **典型图表**：市场份额趋势、竞品对比雷达、营销漏斗

#### 运营效率专家
- **专业领域**：流程优化、资源配置、产能利用、人效
- **分析视角**：瓶颈环节识别、资源浪费定位、效率提升空间
- **关键指标**：产能利用率、人均产出、流程周期时间、良品率
- **典型图表**：效率对比柱状图、资源分配饼图、时序趋势

#### 数据科学家（按需选用）
- **适用场景**：数据有明显统计分析需求（相关性、预测、聚类）
- **关键指标**：相关系数、置信区间、异常分值、预测准确率
- **典型图表**：相关性散点图、分布直方图、预测区间折线

---

## 7. 报告风格系统

### 四种风格对比

| 风格 | 关键词 | 背景色 | 强调色 | 字体 | 适用场景 |
|------|--------|--------|--------|------|----------|
| `default` | 通用商业 | #f5f6fa | #3498db（蓝）| 无衬线 | 一般汇报 |
| `ft` | 金融时报 | #fff1e0（米） | #990f3d（暗红）| 衬线 | 财务/投资报告 |
| `mckinsey` | 战略咨询 | #f0f2f5 | #003087（深蓝）| 无衬线 | 管理层/战略报告 |
| `dark` | 技术团队 | #0d1117（暗）| #58a6ff（亮蓝）| 等宽 | 技术/数据团队 |

### 自动选型决策树

```
数据场景判断 → 受众是管理层？
               ├─ 是 → 含"财务/投资/股/利润"关键词 → ft
               │         其他管理/业务场景          → mckinsey
               └─ 否 → 受众是技术/数据团队          → dark
                         通用/不明确               → default
```

### 配色方案参考

```json
"color": ["#3498db","#2ecc71","#e74c3c","#f39c12","#9b59b6"]  // default
"color": ["#990f3d","#d04a02","#0d7680","#006097","#593380"]  // ft
"color": ["#003087","#0077c8","#00a3e0","#84bd00","#ffcd00"]  // mckinsey
"color": ["#58a6ff","#56d364","#f85149","#e3b341","#bc8cff"]  // dark
```

---

## 8. 分析框架方法论

### 框架速查

| 场景 | 推荐框架 |
|------|----------|
| 通用分析起点 | 4W 框架 |
| 确保不遗漏维度 | MECE 原则 |
| 找差距/找原因 | 对比分析法（同比/环比）|
| 流失/转化问题 | 漏斗分析 |
| 用户价值分层 | RFM 分析 |
| 追踪长期趋势 | 同期群分析（Cohort）|
| 量化各因素贡献 | 归因分析 |

### 4W 框架（每位专家必用）

| 维度 | 问题 | 要求 |
|------|------|------|
| What（现状）| 数据呈现了什么？ | 必须有具体数字 |
| Why（原因）| 为什么会这样？ | 标注置信度 |
| Impact（影响）| 对业务有何影响？ | 短期/长期分别说明 |
| Action（行动）| 可以做什么？ | 按优先级排序 |

### 置信度标注规范

| 级别 | 含义 | 使用场景 |
|------|------|----------|
| 置信度：高 | 数据直接支持，无需推断 | "销售额下降了15%" |
| 置信度：中 | 有支撑但存在其他解释 | "可能与促销节奏有关" |
| 置信度：低 | 基于间接证据推断 | "预计受行业整体下行影响" |

### 对比分析公式

| 类型 | 公式 | 适用 |
|------|------|------|
| 同比（YoY）| (本期 - 去年同期) / 去年同期 | 季节性判断 |
| 环比（MoM）| (本期 - 上期) / 上期 | 趋势判断 |
| 目标达成率 | 实际 / 目标 | KPI 分析 |

---

## 9. 脚本 API 参考

### setup.py — 一次性初始化

```bash
python .claude/skills/data-analysis-pro/scripts/setup.py
```

执行内容：
1. 检测并提示 venv 状态
2. 安装 `requirements.txt` 中的依赖
3. 从 jsdelivr 下载 ECharts 5.4.3（~1000 KB）
4. 创建 `output/`、`output/.cache/`、`output/.tmp/` 目录

---

### read_data.py — 数据探查器

```bash
python read_data.py <文件路径>              # 紧凑文本（默认，带缓存）
python read_data.py <文件路径> --full       # 完整统计模式
python read_data.py <文件路径> --json       # JSON 输出（机器处理用）
python read_data.py <文件路径> --no-cache   # 强制刷新缓存
```

**支持格式：** `.csv` / `.xlsx` / `.xls` / `.xlsm`

**列类型自动识别：**

| 类型标签 | 判断规则 |
|----------|----------|
| `datetime` | dtype 含 datetime / timestamp |
| `numeric` | int/float 且唯一值 ≥ 50 或占比 > 20% |
| `numeric_category` | int/float 且唯一值 < 50 且占比 ≤ 20% |
| `category` | 字符串且唯一值 < 100 且占比 ≤ 50% |
| `text` | 其余字符串列 |

**缓存机制：**
- 缓存路径：`output/.cache/<文件名>_<MD5前8位>.txt`
- 仅紧凑模式（默认）触发缓存读写
- `--full` 和 `--json` 模式不使用缓存

---

### generate_chart.py — HTML 报告构建器

通常由 `run_report.py` 调用，也可直接 import：

```python
from scripts.generate_chart import (
    build_line_chart,
    build_bar_chart,
    build_pie_chart,
    build_scatter_chart,
    build_html_report,
    save_report,
)
```

#### build_line_chart

```python
build_line_chart(
    title: str,
    x_data: list,           # X轴标签
    series: list,           # [{"name": "系列名", "data": [v1, v2, ...]}]
    smooth: bool = True,    # 是否平滑曲线
) -> dict                   # ECharts option
```

#### build_bar_chart

```python
build_bar_chart(
    title: str,
    x_data: list,
    series: list,
    horizontal: bool = False,  # True → 条形图（适合长标签）
    stack: bool = False,       # True → 堆叠图
) -> dict
```

#### build_pie_chart

```python
build_pie_chart(
    title: str,
    data: list,            # [{"name": "类别", "value": 数值}]
    donut: bool = True,    # True → 环形图，False → 饼图
) -> dict
```

#### build_scatter_chart

```python
build_scatter_chart(
    title: str,
    x_name: str,           # X轴名称
    y_name: str,           # Y轴名称
    data: list,            # [[x1,y1],[x2,y2],...]
    size: int = 10,        # 散点大小
) -> dict
```

#### build_html_report

```python
build_html_report(
    title: str,
    charts: list,          # [{"id": "c1", "option": dict, "insight": str, "height": int}]
    summary: str = "",     # 核心摘要文本
    style: str = "default",# default / ft / mckinsey / dark
    experts: list = None,  # 专家分析数据（见下方格式）
) -> str                   # 完整 HTML 字符串
```

experts 格式：
```python
[
    {
        "role": "财务分析师",
        "sections": [
            {"title": "现状描述", "content": "..."},
            {"title": "原因分析", "content": "..."},
            {"title": "影响评估", "content": "..."},
            {"title": "行动建议", "content": "..."},
        ]
    }
]
```

---

### run_report.py — JSON 配置执行器

```bash
python .claude/skills/data-analysis-pro/scripts/run_report.py output/.tmp/charts_config.json
```

读取 `charts_config.json`，调用 `generate_chart.py` 构建所有图表，输出完整 HTML 报告。

---

### test_skill.py — 自动验收脚本

```bash
source venv/bin/activate
python .claude/skills/data-analysis-pro/scripts/test_skill.py
```

**验收范围（34 项必须 + 1 项可选）：**

| 组 | 验收内容 |
|----|----------|
| [1/4] 文件结构 | 13 个必要文件存在、ECharts JS 完整性（≥900 KB）、CLAUDE.md 引用与触发词、SKILL.md 内容完整性 |
| [2/4] Python 环境 | venv 激活、Python ≥ 3.8、pandas、openpyxl、chardet（可选）|
| [3/4] 脚本功能 | CSV/Excel 读取、缺失值检测、缓存命中、JSON 模式、6 种图表类型、HTML 离线完整性、4 种风格、端到端生成、容错处理 |
| [4/4] 输出质量 | HTML 7 项质量检查、完全无外部资源、目录结构、图表初始化代码 |

退出码：`0` = 通过，`1` = 有必须项未通过

---

## 10. 图表配置规范

`charts_config.json` 完整格式：

```json
{
  "title": "报告标题",
  "style": "mckinsey",
  "summary": "核心摘要（200字以内）",
  "experts": [
    {
      "role": "财务分析师",
      "sections": [
        {"title": "现状描述", "content": "基于数据的客观叙述，必须包含具体数字"},
        {"title": "原因分析", "content": "推断解释，标注置信度（高/中/低）"},
        {"title": "影响评估", "content": "短期和长期影响"},
        {"title": "行动建议", "content": "具体可执行，按优先级排序"}
      ]
    }
  ],
  "charts": [
    {
      "type": "line",
      "title": "月度销售趋势",
      "x": ["1月", "2月", "3月"],
      "series": [{"name": "销售额", "data": [820, 932, 901]}],
      "insight": "图表解读文字，每张必填",
      "height": 360
    },
    {
      "type": "bar",
      "title": "商品销售额 TOP10",
      "x": ["商品A", "商品B", "商品C"],
      "series": [{"name": "销售额", "data": [5000, 4000, 3000]}],
      "horizontal": true,
      "insight": "解读",
      "height": 440
    },
    {
      "type": "pie",
      "title": "品类占比",
      "data": [
        {"name": "电子产品", "value": 4856},
        {"name": "服装配饰", "value": 3120}
      ],
      "insight": "解读",
      "height": 400
    },
    {
      "type": "scatter",
      "title": "客单价 vs 购买频次",
      "x_name": "客单价（元）",
      "y_name": "购买频次",
      "data": [[100, 5], [200, 3], [500, 8]],
      "insight": "解读",
      "height": 400
    }
  ]
}
```

### 图表类型速查

| 数据特征 | type | 额外参数 |
|----------|------|----------|
| 时间趋势 | `line` | `"smooth": true` |
| 类别对比（短名）| `bar` | — |
| 类别对比（长名）| `bar` | `"horizontal": true` |
| 构成占比 | `pie` | `"donut": false` 为实心饼 |
| 两变量相关性 | `scatter` | `x_name` / `y_name` 必填 |
| 堆叠占比趋势 | `bar` | `"stack": true` |

### 图表数量建议

- 快速模式：1–2 张，每张必须有 `insight`
- 深度模式：4–8 张，每位专家至少贡献 1–2 张

---

## 11. 核心约束

1. **数据真实性** — 所有数字来自用户数据，不编造、不估算
2. **Token 安全** — 不将全量数据加载到 context，始终使用探查摘要
3. **专家独立性** — 第三步各专家只引用第一步探查结果，互不引用
4. **置信度标注** — 所有推断性结论必须标注置信度（高/中/低）
5. **离线优先** — 生成的 HTML 报告必须可脱网打开，禁止任何 CDN 引用
6. **中文输出** — 全程中文，字段名保持原始格式
7. **风格自动** — 根据数据场景和受众自动选择风格，不询问用户

---

## 12. 完整代码清单

### CLAUDE.md

```markdown
# Data Class 项目

本项目内置专属数据分析 Skill（v3.0），使用以下触发词激活：

- **超级分析** / **深度报告** / **深度分析** / **/data-pro**

触发时加载：@.claude/skills/data-analysis-pro/SKILL.md

> 本 Skill 与全局 `data-analysis` skill 触发词不同，互不干扰。
```

### requirements.txt

```
pandas>=2.0.0
openpyxl>=3.1.0
xlrd>=2.0.1
chardet>=5.0.0
```

### SKILL.md（核心指令）

详见 `.claude/skills/data-analysis-pro/SKILL.md`

关键内容摘要：
- 触发词：`超级分析 / 深度报告 / 深度分析 / /data-pro`
- 启动检查：验证 `echarts.min.js` 存在
- 四步工作流：探查 → 选角 → 分析 → 报告
- 引用规则：`expert-roles.md` 在第二步读取，`analysis-frameworks.md` 在第三步读取，`echarts-styles.md` 在第四步读取
- JSON 配置格式：含 `experts[]` 专家分析卡片

---

## 附录：实战案例

### 某药店 2023 Q1 销售分析

**数据：** 2,000 笔订单，20 个 SKU，Q1 三个月

**探查结果：**
```
[Sheet1] 2,000行×5列
  时间: 销售日期 → 2023-01-01~2023-03-31
  维度: 商品名称[20值], 价格区间[4值]
  指标: 单价(5~45,均22.49), 销售数量(1~333,均45.31), 销售额(5~1485,均888.31)
  样本(3行):
    2023-01-01 | 奥美拉唑 | 15.0 | 50 | 750.0
```

**自动选型：** 管理层受众 + 业务运营场景 → `mckinsey`

**专家团队：** 财务分析师 + 产品经理 + 运营效率专家

**核心发现：**
- 总销售额 176.7 万元，日均 1.97 万元
- 1月最高（63.9万），2月春节低谷（56.2万），3月小幅回升（57.6万）
- 厄贝沙坦 1→3 月降幅 36%（64,192 → 41,242），为最值得关注异常信号
- 中高价+高价药品合计占 72.6% 销售额，体现慢性病老患者稳定客群

**报告：** `output/20260310_111616/report.html`（1004 KB，mckinsey 风格）

---

*文档版本：v3.0.0 · 生成日期：2026-03-10*
