# 留学教育服务平台

面向留学机构的教学与运营系统。学生可以查成绩、申请请假，员工可以通过对话处理审批、跟进客户和提交日报，客服可以查询课程与活动。

[本地启动](#本地启动) · [企业助手](#企业助手如何处理一次操作) · [知识库](#接入员工知识库) · [代码导览](#代码导览)

## 企业助手如何处理一次操作

以员工提交日报为例。员工在对话中描述今天的工作，助手根据上下文整理内容。信息不足时，助手继续追问。信息齐全后，员工可以先核对预览，再决定是否提交。

```mermaid
flowchart LR
    A[员工消息] --> B{识别意图}
    B -->|制度咨询| C[检索指南并返回出处]
    B -->|业务操作| D{信息齐全吗}
    D -->|否| E[追问缺失信息]
    E --> A
    D -->|是| F[生成操作预览]
    F -->|取消| G[结束任务]
    F -->|确认提交| H[复核权限与目标记录]
    H -->|校验通过| I[写入并返回结果]
```

企业助手使用 Python 编排。客户端通过 `POST /employee_agent/chat` 发送消息，同一轮任务沿用相同的 `session_id`。接口需要员工身份。

- **多轮补充**　会话记忆保存近期对话，待确认操作单独保存快照。
- **预览与撤销**　收到 `need_confirmation: true` 后，展示预览。回复“确认提交”执行，回复“取消”放弃本次操作。
- **防止误写**　确认时重新读取目标记录并核对快照，避免根据过期预览操作。确认请求只消费一次待办。

## 业务入口

| 使用场景 | 主要功能 | API 路径前缀 |
| --- | --- | --- |
| 学生服务 | 学业查询、请假、反馈 | `/student_agent` |
| 员工协作 | 对话办事、入职问答、员工日报 | `/employee_agent`、`/employee_daily_report` |
| 招生与客服 | 意向客户管理、课程与活动咨询 | `/crm_lead`、`/customer_service` |
| 经营分析 | 经营报告查询与生成 | `/report` |

## 本地启动

准备 Python 3.11 和 MySQL，在仓库根目录执行以下 PowerShell 命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

在本地 `.env` 中设置 `DB_HOST`、`DB_PORT`、`DB_USER`、`DB_PASSWORD` 和 `DB_NAME`。使用已有项目库时跳过初始化。仅在确认连接的是独立演示库后，才运行以下命令写入演示数据。

```powershell
.\.venv\Scripts\python.exe -m core.utils.init_data
```

启动本地服务。

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

打开 [演示首页](http://127.0.0.1:8000/) 和 [交互式 API 文档](http://127.0.0.1:8000/docs)。先确认页面能加载，再使用演示库中的员工身份测试对话。验证预览流程时可回复“取消”，避免写入业务记录。

模型调用、Dify 应用和邮件发送需要分别配置对应服务。请将凭据保留在本地。启动 Web 服务不会自动执行报告发送脚本。

## 接入员工知识库

[检索模块](agents/knowledge/employee.py) 从 Word 指南提取文本、切分片段并写入 Milvus。文档和模型文件需自行准备。

1. 将可用于演示的指南放到 `data/公司信息/公司新人指南.docx`。
2. 启动 Milvus，默认地址为 `http://127.0.0.1:19530`。其他地址可通过 `EMPLOYEE_MILVUS_URI` 指定。
3. 选择检索方式。使用本地 ONNX 推理时，将 `BAAI/bge-small-zh-v1.5` 模型及分词文件放入 `out/bge-small-zh-v1.5/`，设置 `EMPLOYEE_EMBED_MODE=onnx`。只想验证检索流程时可选 `lexical`，该模式仍需 Milvus。
4. 在演示环境执行下方入库命令，检查输出的集合名与片段数。服务端查询和入库应使用相同的检索模式。

```powershell
.\.venv\Scripts\python.exe -m agents.knowledge.employee
```

使用指南中确实有答案的问题测试检索，并核对响应中的 `sources` 与原文。

## 代码导览

| 想了解什么 | 从这里开始 |
| --- | --- |
| FastAPI 启动、静态页面与路由注册 | [main.py](main.py) · [controllers/routes.py](controllers/routes.py) · [views](views/) |
| 意图识别与多轮确认 | [router.py](agents/employee/router.py) · [workflow.py](agents/employee/workflow.py) |
| 会话记忆、权限检查与审计 | [memory](agents/employee/memory/) · [middleware](agents/employee/middleware/) |
| 业务操作与数据库访问 | [employee_operations.py](services/employee_operations.py) · [db_manager.py](db_manager.py) |
| 报告发送与架构说明 | [send_reports.py](scheduler/send_reports.py) · [MVC-S](docs/MVC-S.md) |
