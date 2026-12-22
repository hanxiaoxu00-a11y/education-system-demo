# 海外留学教育平台 · 三 Agent 智能服务

> 业务 API 已启用 JWT。先在 /docs 调用 POST /sys/user/login，复制 access_token 到 Authorize。原客户端需改发 Bearer 令牌。见 [企业助手登录和测试](docs/企业Agent-MVP.md)。

> 用对话承接留学生服务全流程：**学生 Agent（7 大功能）+ 企业 Agent（入职 / 学生综管 / 审批 / 日报 / 客户研判）+ 客服 Agent（访客咨询）**，企业助手使用 Python 编排，原演示页保留 Dify 入口。详见 [MVC-S 迁移说明](docs/MVC-S.md)。

- 📄 **可视化项目介绍（推荐先看）**：[docs/project-intro.html](docs/project-intro.html)
- 🖥️ **汇报演示页（启动后打开）**：<http://127.0.0.1:8000/>
- 📚 **接口文档（启动后打开）**：<http://127.0.0.1:8000/docs>

![学生 Agent 演示页](docs/images/student-agent.png)

---

## 1. 这是什么

一个面向海外留学机构的**学生服务智能体 + 业务中台**演示项目。学生不用在微信群里翻消息，直接对助手说一句话，系统完成：

1. **理解意图**：7 类业务意图分类（行政 / 心理 / 售后 / 学业 / 进度 / 生活 / 增值）；
2. **多轮补参**：请假缺时间、投诉缺事实时，用同一套状态机追问、合并草稿、取消、纠正；
3. **执行业务**：FastAPI 写 MySQL（请假单、投诉工单、心理画像、情绪流水、预警），发邮件通知班主任/学生；
4. **安全兜底**：心理高危自动识别、落库、通知老师，回复固定安全资源块；不会把技术错误码给学生看；
5. **辅助经营**：从 CRM 线索/日报数据生成全域经营分析报告（指标 + AI 洞察），并从心理对话/预警生成学生心理健康周报（覆盖、趋势、六维风险与疏导建议）。

同时提供**汇报演示页**：三个 Agent 的 Dify 对话同屏展示，左侧能力说明、中间对话、右侧按功能/单轮/多轮分类的测试问题，点「复制」即可粘贴验收。

### 项目速览

| 维度 | 说明 |
| --- | --- |
| 形态 | FastAPI 单体后端 + Dify Chatflow（3 个应用）+ MySQL + 邮件 |
| 技术栈 | Python 3.10+ / FastAPI / SQLAlchemy 2 / MySQL / Dify 1.20 / DeepSeek |
| 学生 Agent | 7 大功能域，已发布 workflow **v50**（62 节点 / 69 边） |
| 数据 | 18 张业务表，独立初始化命令 |
| 测试 | **101 条 pytest 用例**（后端接口 + Dify 对话 + 多轮状态机 + 两类报告 + 集成客户端） |
| 当前阶段 | 功能已闭环、可演示；鉴权与部分跨组联调待后续（见「已知限制」） |

> **只想先跑起来？** 装好 Python 3.10+ 和 MySQL 后：
> `pip install -r requirements.txt` → 复制 `.env.example` 为 `.env` 并填数据库 → `python main.py` → 打开 <http://127.0.0.1:8000/docs>。
> 详细步骤、Dify 接入和常见问题见第 6~11 节。

---

## 2. 三大智能体与功能

| Agent | 面向 | 能做什么 | 运行位置 |
| --- | --- | --- | --- |
| **学生 Agent** | 学生 | 请假/证明/缓考、心理关怀与高危预警、投诉建议、成绩与考务、进度追踪、海外生活、学历提升 | 本仓库 Dify 工作流 + FastAPI 接口 |
| **企业 Agent** | 员工/主管 | 新人入职/公司架构、学生综管、请假审批、心理预警跟进、工单处理、成绩录入、客户访问与日报、日报周报汇总、客户研判 | Dify 应用（外部地址）+ 本仓库企业接口 |
| **客服 Agent** | 访客 | 公司信息、留学政策、课程项目、活动报名、FAQ、闲聊与越界拒答 | Dify 应用（外部地址） |

学生端 7 个功能域的输入 / 输出 / 数据表：

| 功能 | 典型对话 | 落库/副作用 |
| --- | --- | --- |
| 行政服务 | 我要请假 → 明天9点到12点 | `student_admin_service`、邮件通知班主任 |
| 心理关怀 | 我最近很难受 / 我不想活了 | `student_psych_profile`、`student_emotion_log`、`student_psych_alert`（高危）、邮件 |
| 售后反馈 | 食堂吃出异物，我要投诉 | `student_feedback_ticket`、摘要、处理履历 |
| 学业考务 | 我这学期成绩怎么样 / 最近有什么 DDL | `student_score`、`student_academic_node`（只读） |
| 进度追踪 | 我的请假批了吗 | 三类事项汇总 + 留学申请阶段 |
| 生活支持 | 新加坡发烧了怎么办 | 海外生活知识库 RAG |
| 增值转化 | 大专想读硕士，预算 30 万 | 政策/项目知识库 RAG |
| 全域经营报告 | 生成本周经营分析 | `report_analysis` 缓存 + LLM 提取/洞察 + 可选邮件 |
| 心理健康周报 | 生成最近一周心理态势 | `report_analysis` + 六维风险提取 + 风险名单 + 疏导建议 + 可选邮件 |

> 企业/客服 Agent 的 Dify 应用部署在独立机器上，本仓库通过接口和演示页 iframe 与它们协同；学生 Agent 的工作流 YAML 在 `docs/student_agent_workflow.yaml`。

---

## 3. 快速了解

### 3.1 解决什么问题

- **服务入口统一**：7 类学生事务收敛到一个对话入口，减少微信群/电话人工登记与漏回复。
- **风险不靠人盯**：心理高危自动落库并邮件通知班主任；同一学生 30 分钟内重复高危只建一条预警，不轰炸老师。
- **经营决策有数据**：意向 / 成交 / 流失、画像分布、流失归因、风险名单、AI 洞察，一页报告生成。
- **可现场演示**：一个页面同屏三个 Agent，右侧现成问题，点复制就能测；演示账号密码固定，数据可一键重建。

### 3.2 边界、状态与验收

- **功能边界清晰**：每个功能域都有明确输入、输出、数据表、异常兜底。
- **多轮状态机**：`IDLE / ADMIN_COLLECT / FEEDBACK_COLLECT` 三个状态；补充片段自动续办、取消可退出、跨业务先确认、只读插问不污染草稿；收集态出现高危会直接转心理分支（安全优先）。
- **安全与合规**：心理结构化评估（情绪标签/分值/风险等级/原话证据/是否需人工）；号码与机构名由系统拼接，模型不得编造；心理数据不进入营销推荐。
- **验收有据**：101 条 pytest、25 条分类回归样本、分角色用例与测试设计、跨 Agent 契约与合并门禁。
- **演示页即验收工具**：右侧问题按功能与「单轮 / 多轮」分类，企业问题带期望结果。

### 3.3 代码怎么跑、从哪改

- **分层**：`api`（路由）→ `service`（业务）→ `dao`（入库）→ `db_model`（模型），请求/响应模型在 `api_body`。
- **一条命令起服务**：`python main.py`，仅启动 Web 服务；`/docs` 直接调试接口。
- **对话工作流可版本化**：`docs/student_agent_workflow.yaml` + `scripts/dify_*.py`，改完先推草稿、用草稿预览/分类回归验证，再发布。
- **不踩坑**：常见环境问题、Dify 同步命令、数据库重建方式、测试命令都在本文第 6~11 节。

> 更完整的图文版见 [docs/project-intro.html](docs/project-intro.html)。

---

## 4. 技术架构

```text
学生/员工/访客
      │
      ▼
Dify Chatflow（3 个应用）
  问题分类器 → 状态路由(flow_state) → LLM（结构化/对话） → RAG → HTTP 节点
      │
      ▼
FastAPI（main.py，127.0.0.1:8000）
  学生服务 9 个接口 / 登录与用户 2 个 / 经营与心理报告 3 个 / 企业侧学生综管与通讯录接口
      │
      ├── MySQL（18 张表，最终事实源）
      ├── 邮件（SMTP：审批、预警、工单解决、提醒）
      ├── 教务 / CRM 适配层（未配置则降级读本地表）
      └── DeepSeek（报告提取与洞察；对话模型在 Dify 内）
```

一次多轮请假的关键链路：

```text
“我要请假”
  → 分类器（行政服务）
  → 状态路由（IDLE → ADMIN_COLLECT）
  → 参数收集（缺时间）→ 保存草稿 → 固定追问模板
“明天9点到12点，事由体检”
  → 补充片段 → 合并草稿 → 参数齐全 → POST /student_agent/请假
  → 建单 + 邮件通知班主任 → 回执单号 → 状态回 IDLE、清空草稿
```

心理高危例外：任何状态下命中高危表述 → 直接进心理分支（草稿与状态保留），结构化评估 → 预警落库 → 邮件通知老师 → 回复安全资源块。

---

## 5. 目录结构

```text
.
├── main.py                     # FastAPI 入口；不自动初始化或发邮件
├── config.py                   # pydantic-settings 读取 .env
├── db_manager.py               # SQLAlchemy engine / session
├── controllers/                        # 路由层（学生、用户、报告、企业侧 Hxx 接口）
├── schemas/                   # 请求/响应模型（Pydantic）
├── services/                    # 业务层（学生服务、报告、用户）
├── dao/                        # 数据访问层
├── models/                   # SQLAlchemy 模型（18 张表）
├── sqls/                       # 建库建表与演示数据脚本（按顺序执行）
├── services/integration/                # 教务 / CRM 适配层（HTTP 客户端 + fake + 工厂）
├── core/utils/                      # 数据库初始化、邮件、LLM、元数据工具
├── views/index.html           # 汇报演示页（三 Agent 三栏布局）
├── scripts/                    # Dify 工作流 diff/push/pull、草稿预览、分类回归
├── tests/                      # pytest：接口、Dify 对话、多轮状态机、报告、集成
└── docs/                       # 需求/演示介绍页

```

---

## 6. 从 Git 克隆后，怎么把项目跑起来

### 6.1 前置环境

| 依赖 | 要求 | 是否必须 |
| --- | --- | --- |
| Git | 任意版本 | 必须 |
| Python | 3.10+（本项目在 3.10.4 验证） | 必须 |
| MySQL | 5.7 / 8.0，`utf8mb4` | 必须 |
| Dify | 1.20（Docker），装 DeepSeek 插件 | 可选（要对话界面才需要） |
| SMTP 邮箱 | 163/企业邮箱授权码 | 可选（要邮件通知才需要） |

### 6.2 克隆代码

```bash
# HTTPS（推荐新手）
git clone https://gitee.com/wolin-1015-six-core-ai-team/wlpj02_overseas_education_platform.git
cd wlpj02_overseas_education_platform

# 或 SSH
git clone git@gitee.com:wolin-1015-six-core-ai-team/wlpj02_overseas_education_platform.git
```

### 6.3 创建虚拟环境并安装依赖

```bash
python -m venv .venv
```

**Windows PowerShell：**

```powershell
.\.venv\Scripts\Activate.ps1
# 若提示“禁止运行脚本”，先执行：
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

pip install -r requirements.txt
```

**macOS / Linux：**

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

> 跑测试还需要开发依赖：`pip install -r requirements-dev.txt`（含 pytest）。

### 6.4 配置 `.env`

`.env` 已被 `.gitignore` 忽略，**不要提交真实密码/密钥**。

```bash
# Windows
copy .env.example .env
# macOS / Linux
cp .env.example .env
```

最少需要改数据库四项：

```ini
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=你的MySQL密码
DB_NAME=wlpj02_overseas_education_platform
```

要发邮件、接 Dify、调报告模型时再补对应配置（见第 8 节）。

### 6.5 准备 MySQL

已有数据库直接连接。仅在确认连接的是独立演示库后，才执行 python -m core.utils.init_data 初始化。此命令可以写入演示数据。正常启动 Web 服务不会运行该命令。

### 6.6 启动后端

```bash
python main.py
```

看到 `Uvicorn running on http://127.0.0.1:8000` 即成功。

### 6.7 打开页面

| 地址 | 用途 |
| --- | --- |
| <http://127.0.0.1:8000/> | 汇报演示页（三 Agent + 测试问题 + 智能报告） |
| <http://127.0.0.1:8000/docs> | Swagger，直接调后端接口 |
| <http://127.0.0.1:8000/dify/sysuser_openapi.json> | 给 Dify 自定义工具用的精简 Schema |

> 演示页里的对话 iframe 指向外部 Dify 应用地址。如果你没有这些地址，页面仍可打开，但对话区域会空白；本机只有后端也能用 Swagger 验证接口。

### 6.8 演示账号（密码均为 `123456`）

| 角色 | 账号 | 用途 |
| --- | --- | --- |
| 员工 · 主管 | `wangjianguo` | 请假审批、查看智能报告 |
| 员工 · 顾问 | `lisiyuan` / `chenxiaowen` | 客户跟进、日报 |
| 员工 · 管理员 | `zhangmingyang` | IT / 通讯录 |
| 学生 | `zhangwei`（张伟） | 请假、心理、投诉、成绩、进度 |
| 学生 | `lina` / `wangfang` / `chenhao` / `liuyang` | 多学生数据隔离验证 |

学生 Agent 的 Dify 对话开始时会要求填学号：填 `zhangwei` 或数字 `5`。

### 6.9 跑测试

测试会真实发邮件、调真实模型，并依赖已启动的后端；Dify 对话用例还要求学生应用已发布并配置 API Key。

```bash
pip install -r requirements-dev.txt

# 全量（约 5 分钟）
python -m pytest tests -q

# 只跑后端接口
python -m pytest tests/test_student_agent_api.py -q

# 只跑 Dify 对话 / 多轮状态机（需 Dify 已发布）
python -m pytest tests/test_dify_chat.py tests/test_dify_state.py -q
```

Windows 下如遇 pytest 缓存目录权限警告，可加 `-p no:cacheprovider`。

---

## 7. 可选：接入 Dify 对话应用

### 7.1 准备 Dify

1. 本机安装 Dify 1.20（Docker），访问 `http://localhost`；
2. 安装 DeepSeek 插件（`langgenius/deepseek`），配置 `deepseek-v4-flash`；
3. 创建 3 个 Chatflow 应用：学生 / 企业 / 客服；
4. 学生端工作流可用本仓库 `docs/student_agent_workflow.yaml` 同步（见 7.2）。

### 7.2 同步学生 Agent 工作流

```bash
# 查看本地 YAML 与 Dify 草稿差异
python scripts/dify_diff.py

# 本地 YAML → Dify 草稿（自动备份到 backups/dify/）
python scripts/dify_push.py

# 草稿预览实测（不产生版本）
python scripts/dify_draft_run.py -q "我最近很想家" -s zhangwei

# 分类器回归（25 条固定样本）
python scripts/dify_classifier_regression.py

# 发布草稿（无 dry-run，调用即生效）
python scripts/dify_console.py publish --name "说明" --comment "变更说明"
```

Dify 应用环境变量：

| 变量 | 值 | 说明 |
| --- | --- | --- |
| `FASTAPI_BASE_URL` | `http://host.docker.internal:8000` | Docker 内访问宿主机后端 |
| `INTERNAL_API_TOKEN` | 任意占位 | 当前后端未校验（ISSUE-001），后续统一加鉴权 |

### 7.3 演示页 iframe 地址

演示页 `views/index.html` 里配置了三个 Agent 的 Dify 对话地址：

- 客服：`kefuFrame` 的 `data-src`；
- 学生：脚本中的 `XUE_URL`；
- 企业：`QIYE_MODULES` 数组里的三个 `url`。

把它们换成你自己的 Dify 应用地址即可；页面支持多模块切换与右侧问题联动。

---

## 8. 配置项说明（`.env`）

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `DB_HOST` / `DB_PORT` / `DB_USER` / `DB_PASSWORD` / `DB_NAME` | 是 | MySQL 连接；`DB_NAME` 需要提前准备 |
| `DB_CHARSET` | 否 | 默认 `utf8mb4` |
| `DEEPSEEK_KEY` / `DEEPSEEK_URL` | 报告需要 | 全域经营报告的提取/洞察；不配则报告降级为确定性指标 |
| `LLM_PROXY` | 视网络 | 本机 python 直连模型被 TLS 重置时填代理，如 `http://127.0.0.1:7897`；留空直连 |
| `EMAIL_FROM` / `EMAIL_PWD` / `EMAIL_HOST` / `EMAIL_PORT` | 邮件需要 | 审批、预警、工单、提醒邮件；`EMAIL_PWD` 用授权码 |
| `DIFY_BASE_URL` / `DIFY_API_KEY` / `DIFY_APP_ID` | Dify 测试需要 | Service API 地址（含 `/v1`）、应用 API Key、应用 ID |
| `DIFY_CONSOLE_BASE_URL` / `DIFY_CONSOLE_EMAIL` / `DIFY_CONSOLE_PASSWORD` | 同步脚本需要 | 登录 Dify Console，读写草稿/发布 |
| `ACADEMIC_BASE_URL` / `ACADEMIC_TOKEN` | 否 | 教务系统；留空则读本地 `student_score` / `student_academic_node` |
| `CRM_BASE_URL` / `CRM_TOKEN` | 否 | CRM；留空则读本地 `student_application` |
| `EXTERNAL_CONNECT_TIMEOUT` / `EXTERNAL_READ_TIMEOUT` / `EXTERNAL_RETRIES` | 否 | 外部系统超时与重试 |

> `.env.example` 是模板；`GIT_STATUS` 等历史字段可忽略。不要提交 `.env`。

---

## 9. 接口速查

### 学生 Agent（均 POST，前缀 `/student_agent`）

| 接口 | 作用 |
| --- | --- |
| `/请假` | 创建请假/证明/缓考申请，自动分配班主任并邮件通知 |
| `/心理关怀` | 记录情绪画像/流水；高危写预警并通知老师（支持结构化字段） |
| `/投诉或建议` | 创建工单、生成摘要 |
| `/学业考务` | 查询本人成绩与学业节点 |
| `/进度追踪` | 查询本人行政/工单/留学申请进度 |
| `/工单处理` | 老师处理工单，已解决时通知学生 |
| `/发送学业提醒` | 扫描临近节点并邮件提醒 |
| `/待审批列表` | 班主任待审批列表 |
| `/审批` | 审批通过/驳回并通知学生 |

### 用户与报告

| 接口 | 作用 |
| --- | --- |
| `POST /sys/user/login` | 账号密码登录（学生/员工） |
| `GET /sys/user/info?user_id=` | 查询用户信息 |
| `POST /report/全域经营` | 生成/读取全域经营分析报告 |
| `POST /report/心理周报` | 生成/读取学生心理健康周报（默认最近自然周，可指定周期、重算、邮件推送） |
| `POST /report/查询` | 历史报告列表 / 按 id 取全文 |

### 企业侧接口（学生综管 / 通讯录）

| 接口 | 作用 |
| --- | --- |
| `GET /employee/contacts?keyword=` | 按关键词查员工联系方式 |
| `GET/POST/PUT /student/scores` | 成绩查询 / 录入 / 修改 |
| `GET/POST/PUT /student/leaves` | 请假查询 / 提交 / 审批 |
| `GET/POST/PUT /student/tickets` | 投诉查询 / 提交 / 状态与履历 |

> 完整字段与示例见 Swagger（`/docs`）或 [docs/跨Agent契约.md](docs/跨Agent契约.md)。

---

## 10. 数据表（18 张）

| 分组 | 表 |
| --- | --- |
| 用户与组织 | `sys_user`、`employee_info`、`department_info`、`class_headteacher` |
| 学生服务 | `student_admin_service`、`student_feedback_ticket`、`student_application` |
| 心理 | `student_psych_profile`、`student_emotion_log`、`student_psych_alert` |
| 学业 | `student_score`、`student_academic_node` |
| CRM / 日报 / 报告 | `crm_lead`、`employee_daily_report`、`report_analysis` |
| 课程 / 活动 | `course_project`、`event_lecture`、`event_registration` |

演示数据包含 4 名员工、5 名学生、8 条线索、多门成绩、请假/投诉/心理/日报样例，时间基于 `NOW()` 生成。

---

## 11. 常见问题（FAQ）

| 现象 | 原因与处理 |
| --- | --- |
| 启动报 `Can't connect to MySQL server` | MySQL 未启动 / 端口不对 / 账号密码错；先确认 `mysql -u root -p` 能连 |
| 启动报 `Unknown database` | 账号缺少建库权限；手动 `CREATE DATABASE wlpj02_overseas_education_platform` 后重启 |
| `cryptography package is required` | MySQL 8 使用 `caching_sha2_password`；`pip install cryptography`，或把该用户改为 `mysql_native_password` |
| `Address already in use` / 8000 被占 | `netstat -ano | findstr :8000` 找进程，结束旧服务后重启 |
| 报告接口返回空/降级 | 未配 `DEEPSEEK_KEY` 或网络不通；报告会降级返回确定性指标，不影响接口 |
| 模型调用 `SSLError` / TLS 重置 | 配 `LLM_PROXY`（如 `http://127.0.0.1:7897`），或换网络 |
| 邮件没收到 / `*_notified is False` | 检查 `EMAIL_*`；演示数据里王建国、张伟邮箱会被回填为 `EMAIL_FROM`，其余是 example.com |
| Dify 返回 400 `Conversation Not Exists.` | 多轮必须同一个 `user` + 同一个 `conversation_id` |
| Dify 草稿/编辑页打不开 | 先看 `AGENTS.md` 的 Dify 环境与 ISSUE-039；`localhost:80` 空回包先 `docker restart docker-nginx-1` |
| 演示页 iframe 空白 | 对应 Dify 地址不可达 / 被网络限制 / 应用未发布；点左侧「新窗口打开」排查 |
| 改了表结构但接口 500 | 检查迁移脚本和模型版本，在隔离库验证 |
| Windows 激活虚拟环境报执行策略 | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |

---

## 12. 文档导航（推荐阅读顺序）

1. [需求分析与概要设计](docs/学生agent需求分析及概要设计.md)：7 大功能、数据表、Dify 节点映射；
2. [问题清单](docs/issues.md)：已修复/未修复、验证方式、已知限制（当前 10 条未修复）；
3. [V2 提示词设计](docs/学生Agent-V2提示词设计.md)：分类器「两处分工写」、5 个 LLM 提示词、25 条分类回归；
4. [心理关怀提示词与编排](docs/学生Agent-心理关怀提示词与Dify编排设计.md)：风险判据、安全资源、验收用例；
5. [用例与测试设计](docs/学生agent用例与测试设计.md)：分角色、单轮/多轮、越权与兜底；
6. [跨 Agent 契约](docs/跨Agent契约.md)：表归属、状态枚举、接口、合并门禁；
7. [跨组协同计划](docs/跨组协同-开发计划与验收标准.md)：X 编号闭环、三处同步、合并验收；
8. [需求到上线研发流程规范](docs/需求到上线-研发流程与概要设计规范.md)：概要设计输入与收敛标准；
9. [Agent 踩坑日志](agent_task_logs.md)：突发问题先按关键词搜这里。

---

## 13. 当前状态与已知限制

- 学生 Agent 已发布 workflow **v50**（62 节点 / 69 边），本机全量 pytest **101 passed**；
- 演示页 `views/index.html` 为汇报演示用，三个 Agent 的 iframe 地址按环境配置（见 7.3）；
- 未修复项（详见 [issues.md](docs/issues.md)）：
  - **ISSUE-001** 后端接口暂无鉴权（用户明确后置，功能完成后统一处理）；
  - **ISSUE-004** 请假审批企业侧联调未完成；
  - **ISSUE-009** 个人学业提醒偏好表与定时调度未建；
  - **ISSUE-017** 教务/CRM 仅完成客户端，缺真实接口联调；
  - **ISSUE-019** 增值转化画像/线索待产品决策；
  - **ISSUE-020** 跨 Agent 契约待三方评审；
  - **ISSUE-021** 部分文档口径待统一；
  - **ISSUE-030** 全域报告企业侧接入未完成；
  - **ISSUE-042** 心理周报 A 阶段已实现（接口 + 测试），B 阶段结构化维度落库与企业侧接入待做；
  - **DBC-004** 心理预警跟进回写接口属企业侧。
- 心理、生活、增值依赖 Dify 知识库与模型；没有 Dify 时，后端接口与报告仍可运行。

---

## 14. 协作约定（开发必读）

- 先读 [AGENTS.md](AGENTS.md)：环境事实、禁止事项、Dify 同步流程、踩坑入口；
- 问题先记 [docs/issues.md](docs/issues.md)（位置 + 现象 + 方案 + 状态），修完更新状态与验证方式；
- 跨组功能三处同步：概要设计 + [跨 Agent 契约](docs/跨Agent契约.md) + issues；
- 改 `models/` 或 `sqls/` 要逐层检查数据流，并在隔离库验证迁移；
- 遇到新坑按模板追加 [agent_task_logs.md](agent_task_logs.md)；
- 不要提交 `.env`、密钥、真实学生隐私数据。
