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
