# 在 OpenNews 基础上扩展“股票候选推荐”功能的可行性报告

## 1. 结论

结论：可行，但应分阶段实施。

更准确地说，基于 OpenNews 现有能力，做出“新闻 -> 相关股票候选 TopN -> 推荐理由 -> 风险标签”的产品是可行的，且工程改造成本中等；但如果目标是一上来就做“直接荐股、方向稳定、可交易”的系统，则当前仓库还缺少实体链接、证券主数据、行情验证与回测闭环，直接上线会有较高误导风险。

建议的产品定义不是“直接告诉用户买哪只”，而是：

- 对每条新闻输出候选标的列表
- 给出推荐方向、置信度、理由和风险提示
- 明确区分“公司事件型新闻”和“宏观/政策/行业型新闻”

## 2. 评估范围

本报告基于 OpenNews 当前主干代码结构评估，重点审查以下模块：

- LangGraph 主流水线：`src/opennews/workflow/langgraph_pipeline.py`
- 新闻价值特征提取：`src/opennews/agents/feature_agent.py`
- 影响评分：`src/opennews/agents/report_agent.py`
- 实体抽取：`src/opennews/nlp/entity_extractor.py`
- 图谱载荷与图写入：`src/opennews/graph/upsert.py`、`src/opennews/graph/neo4j_client.py`
- 持久化与 Web 展示：`src/opennews/db.py`、`web/server.py`、`web/src/types.ts`

## 3. 现有系统已经具备的基础

### 3.1 已有完整新闻分析流水线

当前系统已经具备从新闻抓取到评分落库的完整链路，核心状态字段和节点已经预留得比较清晰：

- `news_batch -> docs -> embeddings -> entities -> topics`
- `classifications -> features -> payloads`
- `topic_trends -> reports`

对应实现见 `src/opennews/workflow/langgraph_pipeline.py`。

这意味着新增“股票候选推荐”并不需要重做底层框架，只需要在 `features/report` 之后插入新的推荐节点，或者在 `build_payload_node` 之后追加推荐信息。

### 3.2 已有金融语义判断能力

系统已经具备以下能力，可直接复用于股票候选排序：

- 金融新闻零样本分类
- 7 维价值特征提取
- 最终影响评分
- 主题趋势聚合

其中：

- `feature_agent.py` 已输出 `market_impact`、`price_signal`、`timeliness`、`regulatory_risk` 等特征
- `report_agent.py` 已计算 `stock_relevance`、`market_sentiment`、`policy_risk`、`spread_breadth`

这说明系统已经拥有“这条新闻是否值得关注”的判断基础，只是还没有把这个判断映射到具体证券代码。

### 3.3 现有数据结构可扩展

当前后端 payload 不是强耦合关系表，而是以 JSON 结构为主：

- PostgreSQL 的 `batch_records.payload` 为 `JSONB`
- `GraphPayload` 已支持扩展字段
- 前端 `BatchItem` 也是松耦合结构

这使得新增如下字段的成本较低：

- `stock_candidates`
- `primary_ticker`
- `recommendation_direction`
- `recommendation_reasons`
- `risk_tags`

换句话说，MVP 不需要先做大规模数据库重构。

### 3.4 当前前后端都适合增量改造

现有 Web 服务已经提供统一 API 出口，前端也按 `BatchItem` 展示详情。新增推荐信息只需要：

- 后端在 `/api/records` 和批次接口中返回扩展字段
- 前端详情面板新增“相关标的/推荐原因”区域

整体改造方式属于“加字段 + 加展示”，不是推倒重来。

## 4. 为什么说它“可行但不能一步到位”

### 4.1 真正缺的不是评分，而是“实体链接”

当前 `EntityExtractor` 使用通用 NER，只能抽取实体文本和标签，不能稳定回答下面这些关键问题：

- “英伟达”对应 `NVDA` 还是其他同名主体
- “阿里”对应 `BABA` 还是 `9988.HK`
- “比亚迪电子”与“比亚迪股份”如何区分
- “苹果供应链”该映射到哪一组 A 股或港股公司

因此，现阶段最大缺口不是“有没有模型”，而是“能不能稳定把新闻中的主体映射到证券主数据”。

### 4.2 宏观/政策新闻通常不对应单一股票

如果新闻是以下类型：

- 降息
- 地产新政
- 光伏补贴调整
- AI 基础设施投资加速

它们往往首先影响的是：

- 行业
- 概念板块
- ETF
- 供应链群组

而不是某一只单独股票。

所以产品应该先承认这一点，避免把“主题受益”伪装成“单股确定性推荐”。

### 4.3 缺少行情验证与回测闭环

当前系统能判断“新闻影响强不强”，但还没有验证：

- 推荐后 1 小时、1 天、3 天收益表现如何
- 推荐方向是否正确
- 不同新闻类型的命中率是否有显著差异

没有这一层，系统更适合做“研究辅助/投资线索发现”，还不适合宣称为“可靠荐股系统”。

## 5. 分阶段可行性判断

### 5.1 阶段一：公司事件新闻 -> 股票候选 Top3

可行性：高

适合处理的新闻类型：

- 财报
- 并购
- 回购
- 管理层变动
- 单一上市公司重大事件

原因：

- 现有分类器已经有 `company_event`
- 现有特征里已经有 `price_signal` 和 `market_impact`
- 只要补一个“公司别名 -> ticker”映射层，就能形成第一版结果

这是最适合先做的 MVP。

### 5.2 阶段二：主题/政策新闻 -> 板块/ETF -> 成分股候选

可行性：中

适合处理的新闻类型：

- 行业趋势
- 宏观政策
- 产业链变化

新增要求：

- 行业/概念标签库
- ETF/板块映射
- 成分股权重或热度排序

这一步依然能做，但需要引入结构化知识库，复杂度明显上升。

### 5.3 阶段三：面向用户的“直接荐股”

可行性：低到中

只有在补齐以下能力后，才适合往这个方向靠近：

- 证券主数据管理
- 行情和财务数据接入
- 历史回测
- 规则校准
- 风险披露与免责设计

否则产品定位容易失真。

## 6. 推荐的 MVP 方案

### 6.1 产品定义

第一版不叫“直接荐股”，建议叫：

- 新闻关联标的推荐
- 新闻驱动股票线索
- News-to-Ticker Insights

输出结构建议如下：

```json
{
  "stock_candidates": [
    {
      "ticker": "NVDA",
      "name": "NVIDIA",
      "market": "US",
      "direction": "bullish",
      "score": 86,
      "confidence": 0.82,
      "reasons": [
        "news classified as company_event",
        "strong price_signal",
        "entity linked to listed company",
        "topic trend is rising"
      ],
      "risk_tags": ["single-source", "no-price-confirmation"]
    }
  ]
}
```

### 6.2 后端最小改造路径

建议增加两个新模块：

- `src/opennews/recommendation/stock_universe.py`
- `src/opennews/recommendation/recommendation_agent.py`

职责划分建议：

- `stock_universe.py`
  负责证券主数据、别名、市场、行业、ETF、概念映射
- `recommendation_agent.py`
  负责把 `classification + features + entities + topic trend` 组合成候选股票列表

### 6.3 推荐打分建议

第一版不需要上复杂模型，直接用可解释启发式打分即可：

- 实体命中上市公司：高权重
- `classification.category == company_event`：高权重
- `features.price_signal`：高权重
- `features.market_impact`：中高权重
- `report.final_score`：中权重
- `topic_trend.trend_direction == rising`：加分
- 宏观/政策新闻但无明确公司实体：降权，优先给 ETF/板块候选

这样做有三个好处：

- 上线快
- 可解释性强
- 后续容易回测和调权

## 7. 对现有代码的具体适配建议

### 7.1 流水线层

可在 `langgraph_pipeline.py` 中新增推荐节点，位置建议有两种：

- 方案 A：在 `build_payload_node` 后、`dump_output_node` 前插入 `recommendation_node`
- 方案 B：把推荐逻辑并入 `build_payload_node`

优先建议方案 A，因为更清晰，也方便后续单独开关。

### 7.2 数据层

PostgreSQL 现有 `JSONB payload` 足够支撑第一版，不必先改成多表。

建议先把推荐结果直接写入 payload：

- `recommendation.stock_candidates`
- `recommendation.primary_ticker`
- `recommendation.summary`

如果后续要做检索、排序、统计，再拆独立表。

### 7.3 图谱层

Neo4j 可以进一步引入：

- `(:Ticker)` 节点
- `(:Entity)-[:MAPS_TO]->(:Ticker)`
- `(:News)-[:SUGGESTS {score, direction}]->(:Ticker)`

但这一步不是 MVP 必需项。

建议先在 PostgreSQL payload 中落地，图谱层放到第二阶段。

### 7.4 前端层

前端第一版建议只做两处改动：

- Topic 详情面板增加“相关标的”卡片
- 新闻详情页增加“推荐原因/风险标签”区域

不建议第一版就做复杂交易看板，否则会把问题从“可用推荐”扩大成“准交易终端”。

## 8. 主要风险

### 8.1 证券映射错误

这是最大风险。

典型问题包括：

- 同名公司
- 非上市主体被误映射
- A/H/美股多地上市主体选择错误

应对策略：

- 建立显式 alias 表
- 对低置信度映射返回多个候选，不强行唯一化
- UI 显示置信度和市场信息

### 8.2 中文快讯噪声较大

当前新闻源包含快讯类内容，很多文本非常短，容易导致：

- NER 不完整
- 分类置信度偏低
- 理由生成过度自信

应对策略：

- 对短文本设最小可信阈值
- 低置信度时只输出“观察标的”，不输出强推荐

### 8.3 没有市场反馈验证

没有回测前，系统只能说“这是高相关候选”，不能说“这一定能涨”。

应对策略：

- 产品文案明确定位为研究辅助
- 推荐结果附带“未经过价格验证”标签

## 9. 开发工作量预估

以“第一阶段 MVP”为目标，工作量预估如下：

- 证券主数据与别名表：1 到 2 天
- 推荐 Agent 与打分规则：1 到 2 天
- 流水线接入与持久化：0.5 到 1 天
- 前端展示：0.5 到 1 天
- 联调与样本修正：1 到 2 天

总计：约 4 到 8 个工作日可形成第一版可演示系统。

如果要把宏观/政策新闻也做成较可靠的标的推荐，复杂度会显著上升，通常至少再增加 1 到 2 周。

## 10. 最终建议

最终建议如下：

- 这件事可行，且适合在 OpenNews 基础上继续做
- 第一版应聚焦“公司事件新闻 -> 股票候选推荐”
- 产品定位应是“投资线索发现”，而不是“自动荐股”
- 技术优先级应先补“实体到 ticker 的映射层”，而不是继续强化新闻评分模型
- 在没有回测和行情验证前，不建议对外宣传为高确定性的交易建议系统

一句话结论：

OpenNews 已经有了“判断新闻重要性”的骨架，现在距离“给出可解释的股票候选”只差一层证券映射和排序逻辑；这一步可做，而且值得做，但应该先做成研究辅助型产品，而不是一步做成交易决策系统。
