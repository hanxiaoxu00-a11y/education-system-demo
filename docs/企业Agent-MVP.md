# 企业助手 MVP 演示与验收

## 先跑隔离验收

在仓库根目录、已安装项目依赖和 pytest 的 Python 环境运行以下命令。测试单独启动进程，绕过原 conftest，替换 db_manager 为 SQLite 内存数据库，模拟外部模型和 Milvus。不要把该文件导入现有服务进程。

```powershell
python -B -m pytest --noconftest -q -p no:cacheprovider tests/employee_agent_isolated.py
```

## 启动内部演示

使用配置到隔离测试库的环境，预置 sys_user 中状态正常的 EMPLOYEE，关联 employee_info 中未删除且在职的员工。仅在可信入口使用。现有 x-user-id 可以由调用者填写，正式接入要由网关验证身份、清理外部同名请求头并注入真实员工 ID。

项目原 main.py 导入时执行 init_database()，直接运行还会发邮件。下面单独启动企业路由，绕过主入口初始化任务。已有应用也已挂载同一路由。

```powershell
$env:EMPLOYEE_AGENT_ENABLED = '1'
python -m uvicorn api.employee_agent_api:create_demo_app --factory --host 127.0.0.1 --port 8010 --workers 1
```

另开 PowerShell，将 1 换成测试员工的 sys_user.id。

```powershell
function Send-EmployeeDemo([string]$Message) {
    $json = @{session_id='demo'; message=$Message} | ConvertTo-Json
    $result = Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8010/employee_agent/chat' -Headers @{'x-user-id'='1'} -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($json))
    $result.data
}
Send-EmployeeDemo '财务怎么联系'
Send-EmployeeDemo '帮我写今天的日报'
Send-EmployeeDemo '今天整理了三个项目资料'
Send-EmployeeDemo '取消'
Send-EmployeeDemo '查询最近一周的日报'
```

POST /employee_agent/chat 接收 session_id、message。业务结果看 code 和 data.status，completed 完成，waiting_input 待补参数，waiting_confirmation 待确认，cancelled 取消，failed 失败。回复见 data.reply，来源见 data.sources。未启用返回 HTTP 503，缺少必填请求头或字段为 422。

- 同一员工和会话下，写入前必须核对预览。回复“确认提交”会真正写入数据库。非确认消息替换旧预览。确认后重发确认无效。失败时先查记录再重试。
- 单进程内存保存待补任务与预览，30 分钟过期，进程重启丢失。没有持久对话历史。日报按北京时间处理。原表未在 ORM 声明员工和日期联合唯一约束，多写入入口仍需数据库层约束。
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

确定已有 DeepSeek 模型服务获准处理对应信息后，在启动进程前设置 EMPLOYEE_AGENT_LLM=1。模型会接收未匹配短指令的消息、待补任务参数及日报草稿。默认关闭，仅运行本地短指令和原文检索。开启后复用 utils.llm 的 JSON 解析及一次重试，工具只执行白名单分支。

在已有依赖基础上，requirements-employee.txt 列出 PyMilvus 版本。入库前准备独立测试 Milvus 及本机兼容 OpenAI embeddings 的 HTTP 服务，模型为 BAAI/bge-small-zh-v1.5，维度 512。以下命令会将新人指南原文和向量写入指定 Milvus，仅在授权的内部实例执行。

```powershell
$env:EMPLOYEE_EMBED_PORT = '8080'
$env:EMPLOYEE_MILVUS_URI = 'http://127.0.0.1:19530'
python -m knowledge.employee
```

部署时入库与查询端使用同一份 data/公司信息/公司新人指南.docx 和相同的服务配置。向量接口为本机 /v1/embeddings。集合名为 employee_knowledge_ 加文件摘要前 16 位。相同文档按片段编号 upsert，不删除旧集合。更新时先完成新版本入库再替换查询端文档，回滚用原文档及对应集合。当前取余弦相似度前三段，EMPLOYEE_MIN_SCORE 默认 0.65，需以实际问答集校准。直接展示附来源的原文，知识服务故障不影响其他工具。

## 回滚

关闭 EMPLOYEE_AGENT_ENABLED 并重启可停用入口。核对 ai_work_log.md 中的备份，若 main.py 后续另有变更，只移除本次新增的导入和挂载两行。新增模块可移至备份目录。代码回滚不会撤销真实业务写入。

## 本机真实联调

本机现有独立 Milvus 容器 employee-agent-milvus-2321 使用中文词频向量，启动应用前也要设置 EMPLOYEE_EMBED_MODE=lexical。每次运行下列测试会创建独立空库，表为临时表。若需验证 DeepSeek，先确认官方密钥有效，再设置 LIVE_DEEPSEEK=1（会调用计费接口）。支持 DEEPSEEK_KEY 或 DEEPSEEK_API_KEY，模型由 EMPLOYEE_AGENT_MODEL 指定，默认 deepseek-v4-flash。仅在允许直连时对独立测试进程设置 LLM_DIRECT=1，该开关会让本进程的共享模型客户端忽略代理。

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
    & out/bge_env/Scripts/python.exe -m uvicorn api.employee_agent_api:create_demo_app --factory --host 127.0.0.1 --port 8010 --workers 1

确保 employee-agent-milvus-2321 容器正在运行。新人指南已入库，重建时使用相同环境执行 python -m knowledge.employee（使用上述虚拟环境解释器）。本地 ONNX 无需 8080 服务。默认相似度阈值现为 0.565，仅做过小样本校准。模型来源为 Hugging Face Xenova/bge-small-zh-v1.5 的 tokenizer.json 和 onnx/model.onnx，分别放在模型目录根部。虚拟环境继承 Python 3.10 系统依赖，另安装 onnxruntime==1.23.2 和 tokenizers==0.23.3。

复测命令（调用计费模型并创建隔离空库）：

    $env:LIVE_RAG='1'
    $env:LIVE_DEEPSEEK='1'
    & out/bge_env/Scripts/python.exe -B -c "import runpy;runpy.run_path('tests/employee_live.py',run_name='__main__')"
