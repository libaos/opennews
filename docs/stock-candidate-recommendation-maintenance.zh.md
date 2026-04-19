# Stock Candidate Recommendation 维护说明

本文档记录当前 recommendation MVP 的实现事实，供维护者在扩展主数据、调阈值或回归问题时快速对照。

## 1. 当前落点

- 股票主数据与别名解析：`src/opennews/recommendation/stock_universe.py`
- 推荐打分与降级：`src/opennews/recommendation/recommendation_agent.py`
- 持久化 payload：`src/opennews/workflow/langgraph_pipeline.py`
- 前端类型与详情展示：`web/src/types.ts`、`web/src/components/DetailPanel.vue`

## 2. 主数据种子来源

当前 alias 种子来自仓库内手工维护的静态文件 `seeds/stock_universe_seed.json`，不是外部实时主数据源。

截至当前实现，种子共 10 条，覆盖：

- US：6 条（`NVDA`、`MSFT`、`AAPL`、`TSLA`、`BABA`、`TSM`）
- HK：3 条（`9988.HK`、`0700.HK`、`0285.HK`）
- CN：1 条（`002594.SZ`）

每条记录包含：

- `ticker`
- `name`
- `market`
- `aliases`

维护约束：

- 优先补充公司事件场景中高频出现的上市主体别名。
- 新增 alias 时优先写中英文简称、正式公司名和 ticker 自身。
- 若同一 alias 对应多地上市主体，应允许并保留歧义，不要为了“唯一命中”删除真实候选。

## 3. 当前阈值与降级规则

### 3.1 实体解析阈值

`StockUniverse` 当前阈值：

- `acceptance_threshold = 0.70`
- `fuzzy_threshold = 0.74`

当前实现行为：

- 单一 exact alias 命中使用 `0.93` 置信度。
- 多候选 exact alias 命中使用 `0.78` 置信度，并写入 `entity-ambiguous`。
- fuzzy 命中使用相似度作为基础置信度，并写入 `fuzzy-alias-match`。

### 3.2 `primary_ticker` 阈值

`RecommendationAgent` 当前阈值：

- `primary_score_threshold = 75.0`
- `primary_confidence_threshold = 0.85`

只有同时满足以下条件才会输出 `primary_ticker`：

- 没有降级标签
- 顶部候选不带 `entity-ambiguous`
- 顶部候选 `score >= 75.0`
- 顶部候选 `confidence >= 0.85`

### 3.3 保守降级规则

当前 MVP 会把以下情况视为降级信号：

- `short-text`
- `low-classification-confidence`
- `non-company-event`
- `weak-entity-confidence`
- `weak-support`
- `entity-ambiguous`

当前实现口径：

- 只要存在降级标签，就不会输出 `primary_ticker`。
- 降级但仍保留候选时，只返回前 3 个候选，并追加 `exploratory-only`。
- 同时出现 `short-text` 与 `low-classification-confidence` 时，直接压成空候选列表。

## 4. MVP 已知限制

- 目前只支持“公司实体 -> 上市 ticker”路径，不做宏观/政策新闻到板块、ETF、成分股的映射。
- 主数据仍是手工维护的小型种子，不是完整的 US/HK/CN 股票全集。
- 推荐逻辑是启发式规则，不是训练式排序模型，也没有历史回测闭环。
- 存储仍为记录 payload 顶层嵌套 `recommendation` 对象，没有独立 recommendation 表。
- Web 端只在现有详情视图中增量展示 recommendation，不提供独立推荐大盘或交易终端能力。

## 5. 维护时必须同步的事项

当你修改以下内容时，请同步更新本文档并重跑验证：

- `seeds/stock_universe_seed.json`
- `StockUniverse` 的 alias / fuzzy 阈值
- `RecommendationAgent` 的 `primary_*` 阈值或降级规则
- recommendation payload 字段结构

建议至少执行：

```bash
python tests/run_recommendation_contract_suite.py
PYTHONPATH=src python -m unittest tests.test_recommendation_sample_validation
```

如果修改了流水线接线或持久化路径，还应补跑：

```bash
PYTHONPATH=src python -m py_compile src/opennews/workflow/langgraph_pipeline.py
```
