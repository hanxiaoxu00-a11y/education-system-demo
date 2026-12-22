# 企业 Agent MVP 开发日志

- 基线：保留成绩接口未提交变更及 data、out、.vscode。main.py 原件保存在 out/agent_backup_20261221_232136/main.py 。无删除。
- 目标：原生 Python 编排、工具确认、入职资料检索。隔离测试，跳过主程序初始化与邮件任务。
- 已挂载 POST /employee_agent/chat。只改动 main.py 两行，新增独立 API、模型、编排服务、路由、业务工具和知识模块。
- 工具覆盖公开办公通讯录、日报、CRM、成绩、请假、投诉。默认关闭请。新增独立 FastAPI 演示工厂，避免触发主程序初始化。未启动真实服务。
- 最终验证：求头演示入口和外部 LLM，避免启动即暴露数据或发送员工消息。
- 入职指南离线解析成功，共 12 段。真实向量服务和 Milvus 未连接，已用模拟客户端验证写入、检索与降级路径。
- 首次测试发现模拟员工缺必填 job_category，修正夹具后 8 组通过。测试只用 SQLite 内存库，未执行主程序。
- 完成确认前目标锁定、日报草稿、投诉结单待通知处理、重复入库及向量维度测试python -B -m pytest --noconftest -q -p no:cacheprovider tests/employee_agent_isolated.py ，11 passed。main.py AST 解析、git diff --check -- main.py 通过。备份与 HEAD:main.py 的 Git 对象摘要相同。
- 新增目录 agent、knowledge，新增 api/employee_agent_api.py、api_body/employee_agent_body.py、service/employee_agent_service.py、requirements-employee.txt、tests/employee_agent_isolated.py、docs/企业Agent-MVP.md 和本日志。未安装依赖，未改旧 DAO、未删除文件、未提交 Git。
- 启动、验收及回滚见 docs/企业Agent-MVP.md。停用后按备份差异撤回 main.py 两行，新增文件如需移除请转存。真实 MySQL 并发、DeepSeek、向量模型、Milvus 及原项目全量回归未验证，未实际向 Milvus 写入数据。

## 真实联调（应用更新后复核）

- 修改前备份见 out/agent_live_20261222_041234。新增 tests/employee_live.py，调整 agent/router.py、utils/llm.py、knowledge/employee.py。未修改 .env 或用户 SQL 文件。
- 本机 MySQL 8.0.27 实测，FastAPI TestClient 37 次业务请求通过，覆盖权限、取消、重复确认、日报覆盖、CRM、成绩、请假和投诉。测试库 employee_agent_test_92dfbfd541fa 和 employee_agent_test_e7042829e260 保留空库，临时表随连接关闭释放。未使用业务库数据。
- 原 Milvus 容器未动，新容器 employee-agent-milvus-2321 仅绑定 127.0.0.1:19530，保持运行。Milvus 2.6.9 集合 employee_knowledge_lexical_v1_aee39498888b09bf，12 段，3090 维中文字符 TF-IDF。真实检索返回两条来源，无依据报销问题返回未找到。BGE 未部署，下载替代模型被网络策略阻止，未验证神经向量。
- Python 3.10 隔离测试 11 passed。更新后默认 Anaconda 缺 FastAPI，请使用原 Python310。DeepSeek 已适配 DEEPSEEK_API_KEY，官方 /models 和 /chat/completions 均返回 401 authentication_error，尚未跑通模型生成。未打印密钥，未发业务内容。
- 回滚时可停止新容器并保留数据，按备份差异恢复改动。未删除文件或旧集合。

## 2026-12-22 官方 DeepSeek 与 BGE 实测完成

- 官方模型列表 200，使用 deepseek-flash。未修改 .env。通过本地 ONNX Runtime 加载 Xenova 转换的 BGE-small-zh-v1.5，512 维归一化向量。独立集合 employee_knowledge_aee39498888b09bf 已核验 12 段，保留原词频集合。
- 变更 agent/router.py、agent/tools.py、knowledge/employee.py、tests/employee_live.py、演示文档和日志。备份 out/bge_backup_20261222_093549，tools_original.py 为根据两行变更反向还原的副本。无删除。
- 初测通过后增强断言，发现财务部门与财务不匹配，修复后两次连续全流程通过。真实 MySQL + FastAPI TestClient 37 次业务请求，另外验证 BGE 问答和无依据拒答、DeepSeek 通讯录、DeepSeek 路由到门禁卡知识检索、日报生成预览、确认写入和回查。隔离回归 11 passed。模型使用合成消息。未验证生产鉴权、并发和前端。
- 本轮保留 employee_agent_test_ 前缀空库，后缀 4d7fafa4b432、a0c9ae8b99d0、8175c1112615、9e946a174bae，临时表随连接释放。未启动常驻 FastAPI。配置与复测命令见 docs/企业Agent-MVP.md 末节。

## 2026-12-22 MVC-S 重构

- 先提交并推送 feature/hxx_v2，git ls-remote 已确认 7a41d3a242a65f1da9e7203a190abe2c26ef08d8。仅推送重构前代码。未提交 .env、业务资料、模型、IDE 配置及临时 SQL 移动。
- 基线归档 out/mvcs_7a41d3a/baseline.zip，另存 static/sqls 副本后将 7 个脚本移回 sqls，与基线一致。重构工作留在本地，目录对照和恢复方式见 docs/MVC-S.md。
- 路由、契约、展示、服务、数据访问、模型和企业工作流重新分层。以 hxx 实现统一日报提交、成绩、审批、投诉履历。活动报名事务移到服务。数据库初始化和邮件从应用启动分离，默认监听 127.0.0.1:8000。
- 比对归档与新代码，61 个控制器方法/路径/处理函数组合保持，主应用 OpenAPI 52 个路径。Python 编译通过。企业隔离 11 项、MVC-S 与集成适配及心理报告纯函数 33 项通过。新增用例覆盖跨入口日报覆盖、请假、投诉、报表、SQL 静态路径隔离、报名事务回滚。
- MySQL 两轮各 37 次业务请求通过，临时表释放，保留空测试库 employee_agent_test_873d7dd2e5ad、employee_agent_test_efa805b6bf85。首轮 Milvus 离线，恢复已有专用容器 employee-agent-milvus-2321 后复测原 BGE 集合，命中 3 个来源并通过无依据兜底。容器保留运行。
- 未调用计费模型、未跑全量外部 Dify 与真实业务数据测试、未发送邮件、未部署。旧展示页继续使用已有 iframe，正式鉴权和并发约束未改变。

## 企业助手五轮记忆、JWT、LangChain 中间件与精简

- 变更前源码、测试、页面和依赖快照 out/pre_jwt.zip，旧 requirements-employee.txt 软移至 out/mvcs_7a41d3a/。未提交或推送本轮改动。
- 同一生产目录和根目录 Python 文件按 splitlines 统计，8390 → 5589 行，减少 33.4%。含删除重复控制器、事务和 DAO、压缩注释与空行、合并多行表达式。排除空行及整行注释为 6419 → 4958，减少 22.8%，不等于删除三成业务逻辑。原 61 个路由方法、路径与函数名组合保留。
- 依赖整合为 requirements.txt 与继承它的 requirements-dev.txt。out/bge_env 已安装 PyJWT、LangChain 和 LangGraph，pip check 通过。
- 新增 core/auth.py、agents/employee/middleware.py，登录签发一小时 Bearer 令牌。校验账号状态与员工/学生入口，演示页面使用会话令牌。旧客户调用方需适配，历史密码散列和既有细粒度业务权限未全面改造。LangChain AgentMiddleware 前后钩子通过 LangGraph 调用，记录 turn、memory_turns、elapsed_ms，最近五轮按用户和会话分隔。
- 最终企业隔离 13 项、MVC-S 与适配器等 33 项通过。真实 MySQL 登录及 37 次业务请求通过，BGE + Milvus 命中 3 个来源，保留空测试库 employee_agent_test_f7b84a02819d。未发生产邮件或调用真实 DeepSeek，未验证原 Dify 和浏览器端到端。详见 docs/企业Agent-MVP.md。

## 2026-12-22 学生多轮投诉与自愿心理关怀

- 代码备份 out/student_backup_20261222_102200/source.zip，开发依赖另存同目录。MySQL 备份库 student_backup_20261222_102200 保存原工单、画像和情绪流水三张表，复制后和迁移后分别核对行数一致。备份包含敏感业务信息，须限制访问。未向外部上传。
- 项目库已执行 sqls/student_dialogue_v1.sql，新增对话表及 4 个原生 JSON 字段，补建原库缺失的 class_headteacher 空表。未创建虚构业务映射，未删除原记录。首次预演遇到缺表及校验查询百分号转义问题，已核实隔离库迁移结果后再迁移项目库。
- 修改 controllers/student_agent_api.py、core/auth.py、schemas/student_agent_body.py、学生相关 ORM/DAO/Service、views、测试和开发依赖。学生登录身份限定本人。新增本地投诉草稿、确认、进度及补充；心理关怀逐会话告知、同意、逐轮自评或规则评分、风险预警与撤回。请求编号去重，原子更新画像、历史快照与对话。修复工单首次 flush 时间字段非空约束和对话轮次路径。
- 真实 MySQL 隔离库 student_dialogue_test_102200 联调通过。验证 6 轮投诉、跨账号隔离、并发确认、员工处理、取消和续聊；6 轮画像版本与快照一致，并发不丢失，撤回阻止写入，注入异常事务回滚。无映射生成待分配预警，有映射时重复风险触发一次模拟通知。未发送真实邮件。
- Chrome 自动化通过学生登录、刷新恢复、提交、同意、自评和撤回，使用真实页面和 TestClient 路由至隔离库。另有 46 项回归通过，企业 MySQL 37 次请求与 BGE 检索通过，保留空库 employee_agent_test_e40dc4492eeb。没有对生产数据做对话测试，也未调用外部模型。
- 详见 docs/学生多轮对话.md。接口请求体有变，原 Dify 需另行适配。回退可先停服务、保存新增数据并对照源码备份恢复，保留新增表和列；不得直接用旧备份覆盖后续业务数据。未提交 Git。

## 2026-12-22 企业助手中间件与历史记忆
- 备份 out/pre_employee_memory.zip，原路径可按需恢复。新增 core/model_usage.py、dao/employee_memory.py、sqls/employee_memory.sql 和 docs/企业助手流程.html。未执行建表或修改真实数据库。
- 13 个包补中文说明。增加凭据和越权短语检查、工具角色限制、输出检查、SDK 用量与调用上限、5 轮窗口外的意图统计及可选 SQL 持久化。保留单进程确认机制。
- 首次架构检查发现 DAO 提交事务，已改为调用方使用 core.transactions.transactional。最终企业隔离测试 16 项及 MVC-S 等回归 33 项通过。Chrome 验证放大、缩小和重置。使用 SQLite 与模拟模型验证，未实连 MySQL 或 DeepSeek。

## 2026-12-22 企业中间件与浏览器验收

- 接手时 feature/hxx_v2 有 76 项删除、30 项修改和 27 项未跟踪记录。未清理、暂存或提交。交接记录称已完成目录合并、中文教学头和学生迁移，本轮未重复迁移。备份 out/employee_review_20261222_145601/source.zip 按相对路径保存，views/app.js 另存于同目录 app.js。恢复前先比较差异，按文件选取本轮改动。
- agents/employee/{middleware,workflow,router}.py、dao/employee_memory.py、core/model_usage.py 增加本地主题归纳、读取异常响应、预览保存失败取消和已报告 8192 Token 后停止后续调用。保留单进程待办和 SDK 计数。摘要仅覆盖固定业务主题，未实现自由文本长摘要、完整审计或跨进程确认。业务提交与历史保存仍分开。
- tests/employee_agent_isolated.py 共 20 项通过。首次发现异常返回缺字段及 ONNX 环境影响模拟测试，已修正。MVC-S、适配器、外部来源 20 项及心理报告单元 13 项通过。main.app.openapi() 与 out/merge_openapi.json 完整相等，52 条路径。未运行所有依赖在线服务的测试。
- 企业隔离库 employee_agent_test_6e3b024d5c88 基础 37 请求通过，BGE ONNX 与 Milvus 返回 3 个来源，DeepSeek 路由及草稿通过。新进程核对 38 条记录、末轮 8 个主题、3 次调用共 1747 Token。真实联调后仅在异常路径补齐字段与恢复统计，已做隔离复测。
- student_dialogue_test_102200 学生 MySQL 回归通过。旧 Chrome 测试定位器已失效，views/app.js 现按账号在 sessionStorage 暂存未完成投诉编号，tests/student_dialogue_browser.py 使用新版页面验证登录、刷新草稿、提交、同意、关怀及撤回，全部通过。新版页面未覆盖手动自评分。两个测试库保留测试数据，未操作正式迁移。
- 更新 docs/企业Agent-MVP.md、docs/企业助手流程.html。暂不迁移 create_agent 或增加第二套检查点存储。现有业务显式确认与权限核对仍由工作流负责。

## 2026-12-22 企业助手三层记忆及中间件目录改造

### 执行边界和恢复

- 分支 feature/hxx_v2。修改前备份 out/memory3_20261222_150632/source.zip、turn_schema.sql、openapi.json。原 agents/employee/middleware.py 软移至同目录 middleware.py，内容与压缩包原件一致。未执行 Git 写入。已有文件教学头核对通过，原中间件教学说明迁入 lifecycle.py。
- 项目 MySQL 库检查后仅执行 sqls/employee_memory_v2.sql 的三条增量建表语句，已核对列与主键。employee_agent_task、employee_agent_summary、employee_agent_preference 分别保存任务、摘要、偏好。原 employee_agent_turn 与学生迁移均未重跑。无生产业务数据导入或聊天向量化。
- 回滚时先停用企业助手并检查待确认操作，优先对比源文件备份。将本轮新增目录移到单独备份位置后按相对路径恢复对应旧文件，避免 middleware.py 与同名包冲突。新增表保留，旧版不引用。恢复旧版后未消费待办需重新预览，切回新版前检查仍在有效期内的任务。勿整库覆盖或直接 reset。

### 功能与限制

- middleware/ 拆分生命周期、权限、安全及耗时。memory/ 组织 manager、short_term、task_state、summary、preference。复用固定 LangGraph 及 SDK 的调用限制，没有新增依赖或向量记忆。
- 最近五轮与 30 分钟可恢复任务，确认重新校验。MySQL 按员工串行，业务写入、任务、历史同一外层事务。可选 Idempotency-Key 仅回放已成功记录，需客户端重试复用。分页在 DAO 中提供，未增加公开接口。同一员工并行请求可能因模型调用排队。
- 第 10 轮开始归纳，每次最多扫描五条窗口外事件。只提交允许的意图、状态和词表命中项，跳过敏感类别。不是逐字全文摘要。失败保留旧版，旧积压逐批追赶。明确偏好本轮仅支持日报分点、段落和三段式的设置、查询及忘记。关闭持久化时无长期偏好，历史记录未做自动删除。详见 docs/企业Agent-MVP.md、docs/架构与文件用途.md、docs/企业助手流程.html。

### 验收

- 修复切换持久化后本地旧待办可继续确认的问题。企业隔离 24 项通过，含异常回滚、过期、摘要失败重试、幂等请求头。MVC-S、集成适配、外部来源、心理报告单元 33 项通过。OpenAPI 全文一致，52 路径。Chrome 离线打开八步流程图，放大、缩小、重置通过。未重跑全部学生在线、邮件或外部服务测试。
- tests/employee_memory_live.py 在 employee_agent_test_457f4825d55b、employee_agent_test_71715b3412ed 验证独立进程恢复、并发重复确认仅写一条日报、分页、跨会话读取和忘记偏好。
- tests/employee_live.py 两次均通过 37 个基础请求、Milvus/BGE 三来源与 DeepSeek 路由和草稿。employee_agent_test_8084a0fef026 用量 5358，employee_agent_test_78f50db2f6db 用量 7224，合计 12582 Token，均为 6 次调用、38 条成功记录、摘要版本 5 扫描至第 25 轮。因前段关闭模型，末轮窗口外还有 8 条未进入语义摘要。四个隔离库均保留。
- 精简目标未达成。按 agents/controllers/services/dao/models/schemas/core/scheduler 与 main.py、db_manager.py 同口径统计，不计空行和整行注释。原 4693 行，现 4860 行，净增 167 行（3.56%），workflow.py 从 100 降至 91。基线 AST 扫描未发现跨度至少五行且函数体完全相同的重复函数。未删除业务分支或教学注释凑数。

## 2026-12-22 企业助手 Token 调试面板与调用审计

- 修改前备份 out/token_audit_20261222_151907/source.zip 和 turn.sql。原教学注释已核对，未提交 Git。仅在项目库新建 employee_model_call_audit，校验列、联合主键与员工时间索引。未重跑历史迁移。回滚时按备份差异恢复原文件，将本轮新增的 audit.py、model_audit.py、employee_model_call_audit.sql 与 employee_audit_browser.py 移入备份，保留新增表及审计数据。
- core/model_usage.py、core/utils/llm.py 记录 SDK 尝试，router 与 memory/summary 标记用途，middleware/audit.py 在业务事务结束后独立落库。workflow、manager 统一处理回滚与回放。views/app.js、app.css 提供折叠详情。员工可看自己当前企业助手回复明细，学生界面未改动。接口路径仍为 52 条，OpenAPI 路径定义一致，Answer 新增可选字段及 CallDetail 模型。文档和查询 SQL 见 docs/企业Agent-MVP.md。
- 企业隔离 26 项、架构与业务回归 33 项通过。初测发现重复回滚警告，已统一由外层处理，复测无警告。覆盖超时、无效 JSON 重试、保存回滚后的审计、幂等回放。真实 MySQL 隔离库 employee_agent_test_744151075284 完成 37 个基础请求、RAG 三来源和 DeepSeek 路由、日报、摘要。共 7 次真实调用 9179 Token，与已保存对话合计一致。一次摘要校验失败消耗 2032 Token，独立记录并计入总数，随后成功。
- Chrome 测试库 employee_agent_test_0368a37ea986 和 employee_agent_test_12f9caa2db1e 分别返回 432、464 Token。验证本地零调用、真实模型明细、390 像素宽度及模拟超时的未知用量。三库保留。真实模型共报告 10075 Token，模拟超时不计费用。审计为请求结束时批量保存，进程中断或数据库不可用可能缺记录。未回填历史，不记录凭据及问答正文。
