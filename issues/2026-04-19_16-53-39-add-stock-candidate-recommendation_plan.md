# add-stock-candidate-recommendation 工作模式计划

## 1. 开发依据

- 本计划唯一开发依据：`issues/2026-04-19_16-53-39-add-stock-candidate-recommendation.csv`
- 对应 change：`openspec/changes/add-stock-candidate-recommendation/`
- 本计划是对 CSV issue 快照的执行展开，不重新定义需求，不替换 CSV，也不替换 OpenSpec 原始文档。

## 2. CSV 参照标准

- `id`：唯一任务编号，开发、Review、提交都必须能回溯到这一行。
- `priority`：开发优先级，默认先做 `P1`，再做 `P2`。
- `phase`：阶段顺序，默认按 `1 -> 2 -> 3 -> 4 -> 5` 推进。
- `area`：改动边界，决定该任务是后端、前端、双端还是基础文档/流程。
- `acceptance_criteria`：完成判定主标准；没有满足这里的条件，任务就不能算结束。
- `test_mcp`：推荐的验收通道，决定本任务主要用哪类 MCP/测试方式验收。
- `refs`：回看依据，CSV 与实现有冲突时，先回到这里列出的 OpenSpec 文档判断。
- `notes`：风险、未决问题、边界提醒；实现时必须看，不是可选备注。

## 3. MCP / 工具 / 验收 Skill 约定

| 标记 | 用途 | 默认工具集 | 验收 Skill |
|---|---|---|---|
| `AUTOSERVER` | 后端代码、单测、接口逻辑 | `functions.apply_patch`、`functions.shell_command`、Python 运行命令、后端测试命令 | 无专用 Skill，按 CSV `acceptance_criteria` + `refs` 验收 |
| `CONTRACT` | API / schema / payload 契约 | `functions.apply_patch`、`functions.shell_command`、接口检查、类型检查 | 无专用 Skill，按 CSV 契约字段验收 |
| `AUTOFRONTEND` | 前端组件与显示逻辑 | `functions.apply_patch`、`functions.shell_command`、`npm --prefix web run build`、必要时页面联调 | 无专用 Skill，按 CSV `acceptance_criteria` + UI 实际表现验收 |
| `AUTOE2E` | 双端联调、样本链路验证 | 后端运行命令、前端构建命令、样本数据验证、必要时页面联调 | 无专用 Skill，按端到端结果验收 |
| `MANUAL` | 文档、阈值说明、人工核对 | `functions.apply_patch`、`functions.shell_command`、人工 review | 无专用 Skill，按文档完整性和 `refs` 验收 |

## 4. 通用提交边界

- 默认只提交当前 issue 直接相关的代码、测试、文档。
- 默认排除：`openspec/archive/**`、`web/dist/**`、缓存文件、临时脚本、无关文档、无关 Docker 文件。
- 如果一个任务要跨到下一个 phase，必须在提交说明里明确原因。
- 如果计划与 CSV 冲突，以 CSV 为准；如果 CSV 与实现细节冲突，以 CSV 的 `refs` 为准。

## 5. 分项计划

### 1-1 建立推荐模块与共享数据模型

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：推荐模块创建完成，并存在统一的推荐数据模型供 `stock_universe`、`recommendation_agent` 和 payload 持久化复用；`recommendation` 使用嵌套对象承载候选列表与摘要字段。
- 交付标准：提交推荐模块骨架和共享模型定义；不在本任务内引入具体推荐规则。
- MCP / 工具集 / 验收 Skill：`AUTOSERVER`；工具集为 `functions.apply_patch`、`functions.shell_command`、Python 后端运行/测试命令；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：`web/**`、`web/server.py`、`src/opennews/share/**`、`docker/**`
- 提交文件：`src/opennews/recommendation/**`；如有必要，可补充后端依赖或测试入口文件
- 依据：`issues/2026-04-19_16-53-39-add-stock-candidate-recommendation.csv` 中 `1-1` 行；`openspec/changes/add-stock-candidate-recommendation/design.md`；`openspec/changes/add-stock-candidate-recommendation/specs/stock-candidate-recommendation/spec.md`

### 1-2 实现股票主数据与别名解析层

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：公司实体能被映射到高于接受阈值的上市 ticker，并输出 `ticker`、`name`、`market`、`direction`、`score`、`confidence`、`reasons`、`risk_tags`；解析层支持可替换的 alias 归一化与置信度解析。
- 交付标准：交付 `stock_universe.py` 及其所需的种子数据/配置读取能力；不把排序逻辑耦合进解析层。
- MCP / 工具集 / 验收 Skill：`AUTOSERVER`；工具集为 `functions.apply_patch`、`functions.shell_command`、Python 后端运行/测试命令；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：`web/src/**`、`web/server.py`、`src/opennews/workflow/langgraph_pipeline.py`、`web/dist/**`
- 提交文件：`src/opennews/recommendation/stock_universe.py`；必要时新增种子数据文件，如 `seeds/**` 或配置项文件
- 依据：CSV `1-2`；`proposal.md`、`design.md`、`specs/stock-candidate-recommendation/spec.md`

### 1-3 补齐股票主数据解析测试

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：测试覆盖别名匹配、歧义映射抑制主推荐、市场信息查找；同一实体存在多个合理 ticker 时，不强制输出单一高置信度结果。
- 交付标准：交付可重复执行的测试文件和必要样本；测试要能稳定卡住 alias 归一化与歧义解析的边界。
- MCP / 工具集 / 验收 Skill：`AUTOSERVER`；工具集为 `functions.apply_patch`、`functions.shell_command`、测试命令；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：`web/**`、`src/opennews/workflow/**`、`web/dist/**`
- 提交文件：后端测试文件；必要时新增测试样本文件
- 依据：CSV `1-3`；`design.md`；`specs/stock-candidate-recommendation/spec.md`

### 2-1 实现候选股票打分与排序 agent

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：同一条新闻的多个候选中，实体链接更强、且有 `price_signal`、`market_impact` 或上升趋势支持的候选获得更高推荐分数；排序依据来自实体链接、分类、特征、趋势和报告分数。
- 交付标准：交付 `recommendation_agent.py` 及其排序入口；结果可解释、可调权、可扩展。
- MCP / 工具集 / 验收 Skill：`AUTOSERVER`；工具集为 `functions.apply_patch`、`functions.shell_command`、Python 后端运行/测试命令；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：`web/**`、`src/opennews/db.py`、`web/server.py`
- 提交文件：`src/opennews/recommendation/recommendation_agent.py`；必要时更新 `src/opennews/recommendation/__init__.py`
- 依据：CSV `2-1`；`design.md`；`specs/stock-candidate-recommendation/spec.md`

### 2-2 实现低置信度与弱依据降级规则

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：歧义映射或低于主推荐阈值时，不输出 `primary_ticker` 且附带歧义风险标签；短文本、低分类置信度、缺少明确上市主体时，输出空候选或探索型候选，并附带降级原因。
- 交付标准：交付降级规则、风险标签生成和阈值处理逻辑；不得把所有新闻都变成强推荐。
- MCP / 工具集 / 验收 Skill：`AUTOSERVER`；工具集为 `functions.apply_patch`、`functions.shell_command`、Python 后端运行/测试命令；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：`web/src/**`、`web/server.py`、`src/opennews/db.py`
- 提交文件：`src/opennews/recommendation/recommendation_agent.py`；必要时补充配置或常量定义文件
- 依据：CSV `2-2`；`design.md`；`specs/stock-candidate-recommendation/spec.md`

### 2-3 补齐推荐 agent 单元测试

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：测试覆盖强主推荐、主推荐 ticker 产生条件、歧义或弱依据降级输出三类场景，并全部通过。
- 交付标准：交付推荐 agent 的回归测试文件；断言需要直接校验候选顺序、`primary_ticker` 和 `risk_tags`。
- MCP / 工具集 / 验收 Skill：`AUTOSERVER`；工具集为 `functions.apply_patch`、`functions.shell_command`、测试命令；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：`web/**`、`src/opennews/workflow/**`、`web/dist/**`
- 提交文件：推荐 agent 对应测试文件；必要时补充测试样本
- 依据：CSV `2-3`；`tasks.md`；`specs/stock-candidate-recommendation/spec.md`

### 3-1 把推荐节点接入 LangGraph 流水线

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：`recommendation_node` 在 `report_node` 之后、`dump_output_node` 之前执行，且能消费分类、特征、实体、趋势和报告分数；异常处理不破坏原有流水线。
- 交付标准：交付流水线接线代码和必要的运行保护；节点位置必须严格符合 design 决策。
- MCP / 工具集 / 验收 Skill：`AUTOSERVER`；工具集为 `functions.apply_patch`、`functions.shell_command`、Python 运行命令；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：`web/src/**`、`web/server.py`、`src/opennews/share/**`
- 提交文件：`src/opennews/workflow/langgraph_pipeline.py`；必要时更新推荐模块导入文件
- 依据：CSV `3-1`；`design.md`；`proposal.md`

### 3-2 持久化嵌套 recommendation payload

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：流水线完成后，记录 payload 中存在顶层 `recommendation` 对象，包含候选列表、摘要字段和风险元数据；继续使用增量 JSONB 持久化，不要求读时重算。
- 交付标准：交付 payload 写入逻辑和兼容旧记录的默认处理；禁止为首版强行拆独立 recommendation 表。
- MCP / 工具集 / 验收 Skill：`CONTRACT`；工具集为 `functions.apply_patch`、`functions.shell_command`、契约检查/接口检查；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：`web/src/components/**`、`web/src/App.vue`、`web/dist/**`
- 提交文件：`src/opennews/db.py`、`src/opennews/workflow/langgraph_pipeline.py`、必要的共享模型文件
- 依据：CSV `3-2`；`design.md`；`specs/stock-candidate-recommendation/spec.md`

### 3-3 校验记录类 API 的推荐字段兼容性

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：`/api/records`、`/api/batches/latest`、`/api/batches/<id>` 在存在推荐数据时返回 `recommendation` 对象；旧记录缺失该字段时接口仍然成功且不破坏其他字段契约。
- 交付标准：交付 API 契约检查结果与必要适配代码；保持现有记录类 API，不新增独立推荐接口。
- MCP / 工具集 / 验收 Skill：`CONTRACT`；工具集为 `functions.apply_patch`、`functions.shell_command`、接口检查、类型检查；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：`web/src/components/**`、`src/opennews/share/**`
- 提交文件：`web/server.py`、必要时 `src/opennews/db.py`、`web/src/api.ts`
- 依据：CSV `3-3`；`proposal.md`；`specs/recommendation-display/spec.md`

### 4-1 扩展前端推荐类型定义

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：前端类型定义与后端 recommendation payload 的结构和字段名一致，并兼容旧记录缺失 `recommendation` 的情况。
- 交付标准：交付稳定的前端推荐类型定义；类型要能表达候选列表、risk tags 和可选字段。
- MCP / 工具集 / 验收 Skill：`CONTRACT`；工具集为 `functions.apply_patch`、`functions.shell_command`、`npm --prefix web run build`；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：`src/opennews/**`、`web/server.py`、`web/dist/**`
- 提交文件：`web/src/types.ts`；必要时 `web/src/api.ts`
- 依据：CSV `4-1`；`design.md`；`specs/recommendation-display/spec.md`

### 4-2 在详情视图展示推荐候选上下文

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：详情视图在有候选股票时展示 ticker 标识、方向、分数或置信度提示、支撑理由和风险标签；不新建独立推荐大盘。
- 交付标准：交付详情页推荐展示 UI；展示必须增量集成到现有详情视图。
- MCP / 工具集 / 验收 Skill：`AUTOFRONTEND`；工具集为 `functions.apply_patch`、`functions.shell_command`、`npm --prefix web run build`，必要时页面联调；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：`src/opennews/**`、`openspec/archive/**`、`web/dist/**`
- 提交文件：`web/src/components/DetailPanel.vue`；必要时 `web/src/components/NewsItem.vue`、`web/src/App.vue`、`web/src/style.css`
- 依据：CSV `4-2`；`design.md`；`specs/recommendation-display/spec.md`

### 4-3 补齐无推荐与降级输出空状态

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：没有 `recommendation` 或只有降级探索型输出时，详情视图不出现破碎布局，并明确表现为“无推荐”或“低置信度/观察标的”状态。
- 交付标准：交付空状态与降级状态展示逻辑；不能把低置信度结果渲染成强推荐。
- MCP / 工具集 / 验收 Skill：`AUTOFRONTEND`；工具集为 `functions.apply_patch`、`functions.shell_command`、`npm --prefix web run build`，必要时页面联调；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：`src/opennews/**`、`web/server.py`、`web/dist/**`
- 提交文件：`web/src/components/DetailPanel.vue`；必要时 `web/src/components/NewsItem.vue`、`web/src/style.css`
- 依据：CSV `4-3`；`design.md`；`specs/recommendation-display/spec.md`

### 5-1 运行推荐契约与渲染路径的定向测试

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：记录接口、旧记录兼容、推荐候选展示和空状态渲染路径全部通过定向测试。
- 交付标准：交付一轮可复现的测试执行结果；覆盖后端契约和前端渲染两侧。
- MCP / 工具集 / 验收 Skill：`CONTRACT`；工具集为 `functions.shell_command`、后端测试命令、`npm --prefix web run build`；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：功能性新增代码、无关文档、`openspec/archive/**`
- 提交文件：仅提交为测试补充而必须新增的测试文件、脚本或配置；若无必要，不提交生产代码
- 依据：CSV `5-1`；`specs/recommendation-display/spec.md`；`specs/stock-candidate-recommendation/spec.md`

### 5-2 用代表性样本做端到端推荐验证

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：公司事件强信号样本能生成排序后的候选列表，并在满足阈值时给出 `primary_ticker`；歧义或依据不足样本能输出空候选或探索型候选并附带风险标签。
- 交付标准：交付真实链路验证结果与样本说明；必须覆盖 design 中提到的高风险输入。
- MCP / 工具集 / 验收 Skill：`AUTOE2E`；工具集为 `functions.shell_command`、后端运行命令、`npm --prefix web run build`，必要时页面联调；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：无关 UI 重构、无关后端重构、`openspec/archive/**`
- 提交文件：必要的样本数据、验证脚本、测试记录文档；如验证暴露缺陷，则提交与缺陷直接相关的修复文件
- 依据：CSV `5-2`；`design.md`；`specs/stock-candidate-recommendation/spec.md`；`specs/recommendation-display/spec.md`

### 5-3 沉淀主数据种子、阈值与 MVP 限制说明

- 当前进度：开发 `未开始` / 初审 `未开始` / 回归 `未开始` / Git `未提交`
- 结束验收标准：维护者能从文档中看到初始股票主数据来源、`primary_ticker` / 降级阈值，以及 MVP 已知限制和适用边界。
- 交付标准：交付维护文档或 README 补充；要明确回答 change 中尚未完全收敛的阈值和范围问题。
- MCP / 工具集 / 验收 Skill：`MANUAL`；工具集为 `functions.apply_patch`、`functions.shell_command`、人工 review；验收 Skill 为“无专用 Skill，按 CSV 与 refs 验收”。
- 排除文件：生产逻辑代码、`web/dist/**`、无关 OpenSpec 文件
- 提交文件：`docs/**` 下的说明文档；必要时更新 `README.zh.md` 或相关维护文档
- 依据：CSV `5-3`；`design.md`；`proposal.md`

## 6. 执行顺序建议

1. 先完成 `1-1`、`1-2`、`1-3`，把推荐模块和解析层基础打稳。
2. 再做 `2-1`、`2-2`、`2-3`，把排序和降级行为封装完成。
3. 然后做 `3-1`、`3-2`、`3-3`，把推荐结果接入流水线、存储和 API。
4. 前端阶段做 `4-1`、`4-2`、`4-3`，先类型，后展示，再空状态。
5. 最后执行 `5-1`、`5-2`、`5-3`，作为交付前的测试、端到端验证和维护文档收口。

## 7. 最终原则

- 开发时始终以 `issues/2026-04-19_16-53-39-add-stock-candidate-recommendation.csv` 为唯一任务清单。
- 本计划只是把 CSV 转成工作模式语言，方便按条执行，不新增任务、不删除任务、不改优先级。
- 每个任务是否完成，以该任务在 CSV 里的 `acceptance_criteria` 为最终判断口径。
