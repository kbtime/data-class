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
