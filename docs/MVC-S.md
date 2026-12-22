# MVC-S 迁移及运行说明

重构前基线为 Gitee 的 `feature/hxx_v2` 分支提交 `7a41d3a`。本次更换 Python 包名并重划职责，HTTP 路径、请求模型和静态资源 URL 保留。已有数据库无需执行迁移。

| 旧位置 | 新位置 | 负责内容 |
|---|---|---|
| api | controllers | HTTP 请求、响应、异常映射，路由在 routes.py 注册 |
| api_body | schemas | 请求体、响应体、字段校验 |
| db_model | models | SQLAlchemy 模型 |
| static | views | 页面，通过 /static 提供，不包含 SQL |
| service | services | 业务判断、事务、跨模块协作 |
| agent 与企业编排服务 | agents/employee | 会话、意图识别、追问、确认 |
| agent/tools.py | services/employee_operations.py | 权限、工具预览和执行 |
| dao/dao_*_hxx.py | dao 下同名业务模块与 services | 数据查询和业务规则分开 |
| report | reports | 报表计算及展示，查询由 dao/report_sources.py 提供 |
| main.py 的邮件任务 | scheduler/send_reports.py | 独立执行的邮件批处理 |

## 业务约定

- 日报保留姓名和员工 ID 两种入口。提交都调用 services.daily_report.create_report，使用原 hxx 同人同日覆盖规则。Agent 先确认。普通 HTTP 提交不经过聊天确认。旧分页接口继续提供增删改查。
- 学生端和员工端复用请假审批、投诉履历和状态变更。学生端继续负责班主任匹配、去重与通知。企业 Agent 结单仍保留待通知状态。
- 活动报名写入和人数更新在同一事务提交。DAO 可以 flush，不得自行 commit。控制器通过业务服务访问数据库。
- 企业工作流从 agents/employee/workflow.py 进入，规则和模型路由在 router.py。知识库在 knowledge。原有学生和客服业务仍通过各自控制器、服务及已有外部系统接入。原展示页的 Dify iframe 未替换。

## 启动与验证

在项目根目录打开 PowerShell。连接既有数据库，确认本机 BGE 文件和专用 Milvus 容器可用。下面只启用本机测试入口，使用规则路由。需要真实 DeepSeek 时按 [企业助手配置](企业Agent-MVP.md) 的末节设置模型开关。

```powershell
$env:EMPLOYEE_AGENT_ENABLED='1'
$env:EMPLOYEE_EMBED_MODE='onnx'
& out/bge_env/Scripts/python.exe main.py
```

打开 [Swagger](http://127.0.0.1:8000/docs)。默认监听本机，先调用 /sys/user/login 再用 JWT 授权。运行 main.py 不会自动初始化数据库或发送邮件。初始化和邮件由独立模块 utils.init_data 与 scheduler.send_reports 显式触发，均有外部副作用。

回归分两个进程运行，企业助手隔离测试需要替换数据库模块。

```powershell
& out/bge_env/Scripts/python.exe -B -m pytest --noconftest -q -p no:cacheprovider tests/employee_agent_isolated.py
& out/bge_env/Scripts/python.exe -B -m pytest --noconftest -q -p no:cacheprovider tests/test_mvcs.py tests/test_service_external_source.py tests/test_integration_clients.py tests/test_psych_weekly_report.py::TestPsychReportUnits
```

## 恢复

重构前源码压缩包和 SQL 副本位于本地 out/mvcs_7a41d3a。可解压 baseline.zip 到独立目录比较，或从 Gitee 检出基线至新工作区。不要直接覆盖当前目录。压缩包不含密钥、模型和本地业务资料。
