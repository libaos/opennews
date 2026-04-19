## ADDED Requirements

### Requirement: 记录类 API 暴露推荐 payload
系统 SHALL 在持久化记录包含 `recommendation` 对象时，通过现有记录类 API 返回推荐数据，而不是在 MVP 阶段额外新增独立推荐接口。

#### Scenario: 记录接口返回推荐字段
- **WHEN** 客户端请求 `/api/records`、`/api/batches/latest` 或 `/api/batches/<id>` 的记录数据
- **THEN** 任何带有推荐数据的记录项都会在 JSON 响应中包含已持久化的 `recommendation` 对象

#### Scenario: 旧记录仍然可以正常读取
- **WHEN** 客户端请求的是推荐能力上线前创建的旧记录
- **THEN** 接口依然成功返回，且缺失 `recommendation` 对象不会破坏其他字段的 payload 契约

### Requirement: Web 详情视图清晰展示候选上下文
Web 客户端 SHALL 在现有详情型视图中渲染推荐细节，使用户能够查看每条新闻对应的相关 ticker、推荐依据、置信度和风险标签。

#### Scenario: UI 展示推荐候选列表
- **WHEN** 一条记录包含一个或多个股票候选
- **THEN** 详情视图展示候选列表，并显示 ticker 标识、方向、分数或置信度提示、支撑理由和风险标签

#### Scenario: 没有推荐结果时优雅降级
- **WHEN** 一条记录没有 `recommendation` 对象，或者只有降级后的探索型输出
- **THEN** 详情视图不会出现破碎布局，并且表现为“无推荐区块”或清晰的低置信度/观察标的状态

### Requirement: 前后端推荐类型保持一致
系统 SHALL 在后端 payload 生成与前端类型声明之间保持一致的推荐字段定义，使推荐渲染逻辑可以依赖稳定的数据契约。

#### Scenario: 推荐 payload 结构与前端类型匹配
- **WHEN** 推荐字段被加入持久化 payload 和 API 响应
- **THEN** 前端类型定义中包含与之相同的推荐结构和字段名，满足 UI 渲染所需契约
