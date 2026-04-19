## ADDED Requirements

### Requirement: 符合条件的公司事件新闻生成排序后的股票候选
系统 SHALL 对那些被分析为公司相关事件、且其提取出的实体能够以足够置信度映射到上市证券的新闻生成结构化推荐对象。该推荐对象 SHALL 包含排好序的 `stock_candidates` 列表；当第一候选的依据足够充分时，MAY 额外包含 `primary_ticker`。

#### Scenario: 公司事件成功映射到上市公司
- **WHEN** 一条新闻被分类为 `company_event`，并且实体解析器将其中提到的公司映射到高于接受阈值的上市 ticker
- **THEN** 持久化的推荐对象中包含至少一个已排序的股票候选，且该候选带有 `ticker`、`name`、`market`、`direction`、`score`、`confidence`、`reasons` 和 `risk_tags`

#### Scenario: 足够强的第一候选成为主推荐 ticker
- **WHEN** 排名第一的股票候选满足更严格的主推荐阈值
- **THEN** 推荐对象中包含值为该 ticker 的 `primary_ticker`，并且该候选保持在 `stock_candidates` 列表第一位

### Requirement: 推荐排序使用现有分析信号
系统 SHALL 使用现有新闻分析产物来排序股票候选，包括实体链接置信度、分类结果、特征分数、主题趋势上下文和报告分数，而不是依赖额外的黑盒模型单独做决定。

#### Scenario: 正向事件和趋势提升候选排名
- **WHEN** 同一条新闻解析出两个候选，且其中一个候选拥有更高的实体链接置信度，并且得到 `price_signal`、`market_impact` 或上升趋势上下文的支持
- **THEN** 支撑更强的候选获得高于另一个候选的推荐分数

#### Scenario: 支撑信号不足会降低推荐强度
- **WHEN** 某个候选缺乏足够的实体链接置信度，或上游分析显示其市场影响较弱
- **THEN** 该候选的推荐分数被降低，并排在支撑更充分的候选之后

### Requirement: 对歧义或依据不足的新闻进行安全降级
系统 MUST 在实体解析存在歧义、原文过短、或文章依据不足以支撑 ticker 级推荐时，避免输出过度自信的单股结论。

#### Scenario: 实体映射歧义时抑制主推荐 ticker
- **WHEN** 同一个实体提及存在多个合理 ticker 映射，或者最佳映射仍低于主推荐阈值
- **THEN** 推荐对象中不包含 `primary_ticker`，并附带用于解释歧义的风险标签

#### Scenario: 短文本或弱依据文本输出观察级结果
- **WHEN** 文章文本过短、分类置信度低于配置的可靠性阈值，或者新闻中缺少明确映射到上市公司的实体
- **THEN** 推荐输出被降级为空候选列表或不含主推荐的探索型候选，并附带解释降级原因的风险标签

### Requirement: 推荐 payload 与记录一同持久化
系统 SHALL 将推荐结果保存在每条分析记录内部，使下游 API 和客户端可以直接消费同一份结构化输出，而不需要在读取阶段重新计算推荐。

#### Scenario: 推荐字段被写入记录 payload
- **WHEN** 流水线完成一条新闻的处理
- **THEN** 存储的记录 payload 中包含顶层 `recommendation` 对象，其中包括生成的候选列表、摘要字段以及该条新闻对应的风险元数据
