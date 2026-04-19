## 背景与动机

OpenNews 已经能够判断新闻的重要性，但还不能把这些信号转成具体、可解释的股票候选。现在补上一层股票候选推荐能力，可以在复用现有流水线、JSON payload 存储和 Web 详情视图的前提下，把产品从“新闻分析工具”推进到“投资研究辅助工具”。

## 变更内容

- 新增股票推荐阶段，把分类结果、特征分、实体抽取、主题趋势和报告分数组合成可排序的候选股票列表。
- 引入股票主数据与别名映射层，使新闻中的公司提及能够链接到上市证券，并附带市场和置信度信息。
- 将推荐结果持久化到记录 payload 中，包含候选列表、主推荐 ticker、推荐理由、置信度、方向和风险标签。
- 通过后端 API 暴露推荐数据，并在 Web 详情视图中展示。
- 为低置信度实体链接、短文本和非公司事件新闻定义保守降级规则，输出“观察标的”式提示，而不是过度自信的单股结论。

## 能力范围

### 新增能力
- `stock-candidate-recommendation`：基于新闻分析结果生成可解释的股票候选，并输出带置信度和风险标签的结构化推荐结果。
- `recommendation-display`：在记录 API 中返回推荐 payload，并在 Web 界面展示相关 ticker、推荐理由和风险标签。

### 修改能力

## 影响范围

- 受影响代码：`src/opennews/workflow/langgraph_pipeline.py`、`src/opennews/agents/feature_agent.py`、`src/opennews/agents/report_agent.py`、`src/opennews/nlp/entity_extractor.py`、`src/opennews/db.py`、`web/server.py`、`web/src/types.ts`
- 预计新增模块：`src/opennews/recommendation/stock_universe.py`、`src/opennews/recommendation/recommendation_agent.py`
- 数据与 API 影响：扩展持久化 JSON payload，并在 `/api/records` 等接口中返回推荐字段
- 运行维护影响：需要维护一份股票别名主数据，并为歧义映射设置保守回退规则
