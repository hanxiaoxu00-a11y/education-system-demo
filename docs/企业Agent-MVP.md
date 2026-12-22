# 企业助手 MVP 演示与验收

## 先跑隔离验收

在仓库根目录、已安装项目依赖和 pytest 的 Python 环境运行以下命令。测试单独启动进程，绕过原 conftest，替换 db_manager 为 SQLite 内存数据库，模拟外部模型和 Milvus。不要把该文件导入现有服务进程。

```powershell
python -B -m pytest --noconftest -q -p no:cacheprovider tests/employee_agent_isolated.py
```

## 启动内部演示

使用配置到隔离测试库的环境，预置 sys_user 中状态正常的 EMPLOYEE，关联 employee_info 中未删除且在职的员工。业务接口改用 JWT，旧 x-user-id 不再生效。运行依赖已合并到 requirements.txt，测试额外安装 requirements-dev.txt 即可。

### 登录与测试

1. 在项目根目录用 out/bge_env/Scripts/python.exe main.py 启动。先设置本文末节的企业助手和模型环境变量。主应用地址为 http://127.0.0.1:8000/docs 。独立演示用末节的 8010 命令，两者选一个。
2. 在 Swagger 调用 POST /sys/user/login，使用测试员工的 username 和 password。复制响应顶层 access_token 的值，不要复制双引号。
3. 点击 Authorize，只粘贴令牌值。其他 HTTP 客户端发送 Authorization: Bearer <token>。令牌一小时过期，过期后重新登录。不要在截图、代码、日志中展示令牌。
4. POST /employee_agent/chat 发送 {"session_id":"demo","message":"今天的日报"}，保持会话编号，再发“昨天呢”。更换编号开启新对话。
5. data.turn 是本轮尝试的序号，失败不占用下一轮序号，会话异常时为 0，memory_turns 是已保留的非失败轮数，elapsed_ms 是业务处理毫秒数。观测日志记录序号、意图、状态、耗时。观测代码见 agents/employee/middleware/metrics.py。

本地未设置 JWT_SECRET 时启动会生成临时密钥，重启后原令牌失效。稳定部署应通过环境或本地 .env 提供至少 32 字节的随机密钥。历史默认写入 MySQL，每轮加载最近五条非失败记录，历史回复在内存中截取前 1000 字。模型路由接收之前的问题片段、意图和早期主题，不自动重发数据库回复。写入确认独立校验。

- 同一员工和会话下，写入前必须核对预览。回复“确认提交”会真正写入数据库。非确认消息替换旧预览。确认后重发确认无效。失败时先查记录再重试。
- MySQL 保存任务与预览，默认 30 分钟过期，重启后使用同一账号与会话编号继续。重启后不可凭历史记录直接执行写操作。日报按北京时间处理。原表未在 ORM 声明员工和日期联合唯一约束，多写入入口仍需数据库层约束。
- 通讯录只显示公开办公信息。日报默认本人，领导和管理员可用“查询部门日报”看本部门。CRM 限本人负责的客户。
- 仅管理员开放教务工具，审批还必须是该请假单指定审批人。投诉结单保留未通知状态。角色约定和成绩 0 到 100 分的限制上线前需业务核对。

| 功能 | 无模型也能使用的示例 |
|---|---|
| 日报 | 提交日报：跟进三个客户、查询昨天的日报 |
| CRM | 新增客户 小王、查询客户、客户1已签约 |
| 成绩 | 查询学生甲的成绩、查询成绩3、录入成绩 3 数学 91、修改成绩 1 89 |
| 请假 | 查询请假、请假1已通过、请假1已驳回 |
| 投诉 | 查询投诉、投诉1处理中、投诉1已解决 完成回访 |
| 入职 | 新人入职需要准备什么 |

查询成绩及录入使用学生 ID。修改、审批、工单和客户状态操作使用业务记录 ID。列表有条数上限，尚未实现翻页。使用演示数据时替换示例编号。

## 模型与知识库

确定已有 DeepSeek 模型服务获准处理对应信息后，在启动进程前设置 EMPLOYEE_AGENT_LLM=1。模型会接收未匹配短指令的消息、待补任务参数及日报草稿。默认关闭，仅运行本地短指令和原文检索。开启后复用 core.utils.llm 的 JSON 解析及一次重试，工具只执行白名单分支。

在已有依赖基础上，requirements.txt 列出 PyMilvus 版本。入库前准备独立测试 Milvus 及本机兼容 OpenAI embeddings 的 HTTP 服务，模型为 BAAI/bge-small-zh-v1.5，维度 512。以下命令会将新人指南原文和向量写入指定 Milvus，仅在授权的内部实例执行。

```powershell
$env:EMPLOYEE_EMBED_PORT = '8080'
$env:EMPLOYEE_MILVUS_URI = 'http://127.0.0.1:19530'
python -m agents.knowledge.employee
```

部署时入库与查询端使用同一份 data/公司信息/公司新人指南.docx 和相同的服务配置。向量接口为本机 /v1/embeddings。集合名为 employee_knowledge_ 加文件摘要前 16 位。相同文档按片段编号 upsert，不删除旧集合。更新时先完成新版本入库再替换查询端文档，回滚用原文档及对应集合。当前取余弦相似度前三段，EMPLOYEE_MIN_SCORE 默认 0.565，需以实际问答集校准。直接展示附来源的原文，知识服务故障不影响其他工具。

## 回滚

关闭 EMPLOYEE_AGENT_ENABLED 并重启可停用入口。核对 ai_work_log.md 中的备份，路由注册集中在 controllers/routes.py。新增模块可移至备份目录。代码回滚不会撤销真实业务写入。

## 本机真实联调

本机现有独立 Milvus 容器 employee-agent-milvus-2321 本轮使用 BGE ONNX，启动前设置 EMPLOYEE_EMBED_MODE=onnx。每次运行下列测试会创建独立空库，业务表为临时表，记忆表保留在隔离库。若需验证 DeepSeek，先确认官方密钥有效，再设置 LIVE_DEEPSEEK=1（会调用计费接口）。支持 DEEPSEEK_KEY 或 DEEPSEEK_API_KEY，模型由 EMPLOYEE_AGENT_MODEL 指定，默认 deepseek-flash。仅在允许直连时对独立测试进程设置 LLM_DIRECT=1，该开关会让本进程的共享模型客户端忽略代理。

    $env:EMPLOYEE_EMBED_MODE='lexical'
    $env:LIVE_RAG='1'
    & "$env:LOCALAPPDATA/Programs/Python/Python310/python.exe" -B -c "import runpy;runpy.run_path('tests/employee_live.py',run_name='__main__')"

## 已验证的 BGE + DeepSeek 配置（取代前面词频演示配置）

在项目根目录使用已有的 out/bge_env 虚拟环境和 out/bge-small-zh-v1.5 模型文件。只在可信测试环境启动。下面的开关允许官方 DeepSeek 接收用户输入和日报内容，直连开关仅用于允许直连的本机环境。

    $env:EMPLOYEE_EMBED_MODE='onnx'
    $env:EMPLOYEE_AGENT_MODEL='deepseek-flash'
    $env:LLM_DIRECT='1'
    $env:EMPLOYEE_AGENT_ENABLED='1'
    $env:EMPLOYEE_AGENT_LLM='1'
    & out/bge_env/Scripts/python.exe -m uvicorn controllers.employee_agent_api:create_demo_app --factory --host 127.0.0.1 --port 8010 --workers 1

确保 employee-agent-milvus-2321 容器正在运行。新人指南已入库，重建时使用相同环境执行 python -m agents.knowledge.employee（使用上述虚拟环境解释器）。本地 ONNX 无需 8080 服务。默认相似度阈值现为 0.565，仅做过小样本校准。模型来源为 Hugging Face Xenova/bge-small-zh-v1.5 的 tokenizer.json 和 onnx/model.onnx，分别放在模型目录根部。虚拟环境继承 Python 3.10 系统依赖，另安装 onnxruntime==1.23.2 和 tokenizers==0.23.3。

复测命令（调用计费模型并创建隔离空库）：

    $env:LIVE_RAG='1'
    $env:LIVE_DEEPSEEK='1'
    & out/bge_env/Scripts/python.exe -B -c "import runpy;runpy.run_path('tests/employee_live.py',run_name='__main__')"

## 企业记忆与中间件

[打开可独立缩放的流程图](企业助手流程.html)

当前项目库已经建表，无需重复执行 SQL。新环境依次检查 sqls/employee_memory.sql 与 sqls/employee_memory_v2.sql。默认启用 MySQL。EMPLOYEE_AGENT_MYSQL_MEMORY=0 仅用于进程内演示，最近五轮和任务空闲 30 分钟后失效，无跨进程恢复、幂等回放、长期摘要或持久偏好。

### 一次请求如何处理

1. controllers/employee_agent_api.py 从认证上下文获取账号。可选 HTTP 请求头 Idempotency-Key 应为每个新操作生成不同值，网络重试沿用同一个值。相同员工、会话、消息与键可重放已成功响应，重复键配不同消息会失败。重放反映当时的结果，预览仍受过期与再次校验约束。失败轮次不占用成功序号。
2. agents/employee/memory/manager.py 按员工行锁串行处理，同一员工不同会话也会排队。短期窗口加载最近五条非失败问答，回复在内存中截取前 1000 字。employee_agent_task 只保存结构化参数、预览和到期时间，恢复时重新校验权限和业务记录。超时在下次访问时处理。
3. employee_agent_turn 保存非失败轮次的完整问题、回复、意图、状态、用量和主题统计。dao.employee_memory.page(db, key, after=0, limit=20) 按轮次升序分页，每页最多 50 条。调用方须使用已认证的员工编号和当前会话。业务服务使用绑定同一连接的内部 Session，业务写入、任务变化和历史统一提交。异常时回滚，遇到不确定提交结果先核实业务记录。
4. 开启 EMPLOYEE_AGENT_LLM=1 后，达到第 10 轮首次处理前五轮。每次最多处理一批五条，旧数据逐批追赶。仅向摘要模型发送上一版摘要和允许的意图、状态及词表命中项。排除成绩、投诉、联系方式原文及业务回复。跳过整批无可用事件的内容并推进游标。有效 JSON 最长 800 字符，字段包含概述、主题、已解决与未解决话题。模型失败保留旧版，下次重试。employee_agent_summary 记录版本与扫描轮次。summarized_turns 仅表示移出五轮窗口的数量。
5. 偏好按账号隔离，示例有“记住日报格式为分点式”“修改日报格式为段落式”“查看偏好”“忘记日报格式”。支持分点、段落及三段式，生成日报草稿时作为格式提示。忘记会清空当前偏好，原始对话记录仍按历史策略保留。模型关闭时使用原文草稿。
6. 中间件在 agents/employee/middleware/ 下，lifecycle 负责编排，metrics 记录业务节点耗时，security 和 permission 负责输入与工具权限。模型调用统计在 core/model_usage.py。单轮最多四次尝试，包括摘要，已报告用量达到 8192 Token 时停止新调用。单次响应仍可能超出阈值。elapsed_ms 不含后置摘要和提交时间。

### 数据边界与验证

近期问题片段、当前任务参数与日报草稿仍可能包含业务信息，启用模型前需核对处理范围。记忆表无自动历史清理。没有将聊天记录向量化。沿用固定 LangGraph 工作流，MySQL 作为状态来源，未启用第二套 Checkpointer。

在项目根目录设置 PYTHONPATH=. 后执行 python -B tests/employee_memory_live.py。脚本在本机新建并保留隔离测试库，验证分进程补充任务、并发确认、偏好与分页。生产环境不要执行测试脚本。

## 企业助手开发者调试面板

员工登录后在工作台打开“老师智能助手”。每条企业助手回复下方显示 Token 数和调用次数。展开“明细”可查看每次模型尝试的用途、模型、耗时、输入、输出与状态，以及本轮短期记忆和持久化状态。所有能使用企业助手的员工均可查看本轮数据，界面没有全员审计查询入口。

接口保留 usage，增加 call_details、trace_id、request_ms、audit_saved。request_ms 包含后置摘要与业务保存，不含审计入库和网络传输。无调用时沿用 elapsed_ms。reported 小于 calls 表示合计不完整。超时且无用量时明细为 null，页面显示未知。重试单列，调用前被预算拒绝不计入尝试。历史回放不产生新审计。

项目库已创建 employee_model_call_audit，新环境参考 sqls/employee_model_call_audit.sql。每次模型尝试以 trace_id 与 seq 联合标识，turn_no 在失败后可能复用。status 记录模型尝试结果，turn_status 表示业务结果。invalid_json 表示 JSON 解析失败，invalid_result 表示返回内容未通过业务校验。失败时若模型报告用量仍计入。审计独立于业务提交，不存对话原文。审计故障时响应标注 audit_saved=false 并记录错误，不重试业务请求。当前无自动清理或断电补写机制。

按面板审计编号查询本轮明细，将问号替换为绑定的编号参数。

```sql
SELECT seq, purpose, model, status, turn_status, prompt_tokens,
       completion_tokens, total_tokens, elapsed_ms
FROM employee_model_call_audit WHERE trace_id = ? ORDER BY seq;
```

统计全部尝试时直接汇总审计表，不和对话表重复相加。

```sql
SELECT DATE(created_at) AS day, purpose, COUNT(*) AS attempts,
       SUM(status <> 'ok') AS failed_calls,
       SUM(total_tokens IS NULL) AS unknown_calls,
       SUM(total_tokens) AS known_tokens
FROM employee_model_call_audit
GROUP BY DATE(created_at), purpose ORDER BY day DESC;
```
