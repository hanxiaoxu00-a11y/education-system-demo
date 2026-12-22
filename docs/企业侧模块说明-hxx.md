# 企业侧模块说明（hxx）

> 本文说明 `_hxx` 后缀系列代码负责的 5 个企业侧模块：怎么分层、数据流怎么走、为什么这么设计、踩过哪些坑、还有哪些已知局限。
>
> 对应代码：`api/api_*_hxx.py`、`dao/dao_*_hxx.py`、`api_body/stu_org.py`、`docs/wlpj2_企业agent_*.yaml`

---

## 1. 我负责什么

企业 Agent 面向**内部员工**，学生侧那套（请假要通知班主任、心理高危预警）和我这部分的定位不同。我负责的是员工日常用的三件事：

| 模块 | 接口文件 | 数据访问 | 主要表 |
| --- | --- | --- | --- |
| 员工通讯录 | `api_contact_hxx.py` | `dao_contact_hxx.py` | `employee_info` |
| 学生综管-成绩 | `api_student_score_hxx.py` | `dao_student_score_hxx.py` | `student_score` + `sys_user` |
| 学生综管-请假 | `api_student_leave_hxx.py` | `dao_student_leave_hxx.py` | `student_admin_service` |
| 学生综管-投诉 | `api_student_feedback_hxx.py` | `dao_student_feedback_hxx.py` | `student_feedback_ticket` |
| 员工日报 | `api_daily_report_hxx.py` | `dao_daily_report_hxx.py` | `employee_daily_report` + `employee_info` |

对外还对应两个 Dify 工作流：`wlpj2_企业agent_入职指引.yaml`（通讯录 + 知识库）、`wlpj2_企业agent_学生业务综管.yaml`（成绩 / 请假 / 投诉三个 Agent）。

---

## 2. 分层怎么走

我这几块采用的是**两层**：`api → dao`，没有单独抽 `service`。

```
Dify 工作流 / Swagger
        ↓
api/api_*_hxx.py        收参数 + 校验（HTTP 层语义）
        ↓
dao/dao_*_hxx.py        拼 SQL + 返回 dict（数据层）
        ↓
MySQL（db_model 里的 ORM 模型）
```

学生 Agent 那边是 `api → service → dao` 三层，因为它有大量业务规则（分配班主任、发邮件、去重、跨系统降级）。我这边的规则集中在**参数校验**和**数据筛选**两处，落在 api 和 dao 里就够用，所以没有强行再切一层。

> **局限**：如果以后这块要加权限校验、审批流、跨系统调用，规则会变多，到时候应该补一层 service 把它们收拢。

---

## 3. 每个模块在做什么

### 3.1 员工通讯录 `/employee/contacts`

按关键词模糊匹配 **姓名 / 岗位 / 部门 / 岗位职责** 四个字段，返回联系方式。

```python
# dao_contact_hxx.py：四个字段 or_ 起来做 like
or_(
    EmployeeInfo.real_name.like(like),
    EmployeeInfo.job_title.like(like),
    EmployeeInfo.dept_name.like(like),
    EmployeeInfo.duty_desc.like(like),   # ← 关键：能按"职责"搜人
)
```

**为什么加 `duty_desc`**：员工问的是「报销找谁」「门禁谁管」，这些信息在岗位职责描述里，不在姓名或岗位名里。

**筛掉的数据**：只查 `is_deleted = 0` 且 `employ_status = '在职'` 的人，离职员工不出现。

**查不到的处理**：返回 **404**，而不是空列表 —— 让上游工作流能区分「查无此人」和「接口挂了」，对应节点可以走兜底回复而不是报错。

### 3.2 学生综管-成绩 `/student/scores`

**联级查询**：`student_score` 左连接 `sys_user` 拿学生姓名，支持按学生 ID / 姓名（模糊）/ 课程 / 学期 / 分数区间过滤，带分页（`offset/limit`），按分数倒序。

```python
db.query(StudentScore, SysUser.real_name.label("student_name"))
  .select_from(StudentScore)
  .outerjoin(SysUser, SysUser.id == StudentScore.student_id)
```

**为什么用 `outerjoin` 而不是 `join`**：学生记录被删掉时，成绩不该整条消失，显示为空名也比丢数据好。

**录入 / 修改**：`create_score` 新增一条；`update_score` 按 `score_id` 部分更新，只用 `exclude_unset=True` 取用户真正传的字段，没传的保持原值。

### 3.3 学生综管-请假 `/student/leaves`

查询（可按学生 + 状态筛选）、查单条、提交、审批。

**核心校验（在落库之前）**：

```python
if body.start_time >= body.end_time:
    raise HTTPException(400, "开始时间必须早于结束时间")
```

**为什么必须前置**：时间倒挂的请假单一旦入库，后面审批、提醒、统计全都会算错，事后很难发现。所以这道门要在写库之前卡住。

**审批**：`action` 只允许 `已通过` / `已驳回` 两个值，其他值直接 400，避免脏状态入库。

### 3.4 学生综管-投诉 `/student/tickets`

查询、单条、**处理履历**、提交、更新状态。

**状态白名单**：

```python
ALLOWED_STATUS = {"待处理", "处理中", "已解决"}
```

**处理履历**：`_append_history` 每次改状态就往 `process_history` 的 JSON 里追加一条（操作人、时间、备注、解决方案），保留完整处理链路而不是只存最终状态。

### 3.5 员工日报 `/daily`

这块规则最多，也是这几个模块里最复杂的：

| 接口 | 作用 | 规则 |
| --- | --- | --- |
| `POST /daily` | 提交日报 | 按「姓名（+部门）」识别员工，无账号的人不允许写 |
| `GET /daily/mine` | 查自己的日报 | 支持时间范围 + 条数上限 |
| `GET /daily/dept` | 查部门日报 | **仅领导可查**，不传部门则查自己部门 |
| `GET /daily/weekly/source` | 取本周日报素材 | 给 AI 汇总周报用 |

**身份识别是这块的核心**（`resolve_employee`）：

```python
{
  "user_id": ...,     # sys_user.id，None 表示无系统账号
  "is_leader": any(k in job_title for k in ("经理","总监","主管")),
  "can_write": user_id is not None,
}
```

三个判断结果直接决定行为：
- `can_write = False` → 拒绝写日报，提示「没有系统账号」；
- `is_leader = False` → 拒绝查部门日报；
- 查不到人 → 返回明确提示，不是 500。

**错误码约定**：`1001` 未找到员工 / `1002` 无系统账号 —— 让 Dify 工作流能按码分支，而不是靠解析提示文字。

---

## 4. 踩过的坑

| # | 现象 | 原因 | 处理 |
| --- | --- | --- | --- |
| 1 | 请假单时间倒挂也能提交成功 | 校验写在落库之后 | 移到 `create_leave` 之前，并在测试里加了反向验证 |
| 2 | 投诉状态被改成任意字符串 | 没做枚举校验 | 加 `ALLOWED_STATUS` 白名单 |
| 3 | 员工问「报销找谁」搜不到人 | 只匹配了姓名/岗位/部门 | 加 `duty_desc`（岗位职责）模糊匹配 |
| 4 | 离职员工的联系方式还能搜到 | 没过滤在职状态 | 加 `is_deleted = 0` + `employ_status = '在职'` |
| 5 | 无系统账号的员工写日报报 500 | 直接用了 `None` 的 `user_id` | `resolve_employee` 先判断 `can_write`，返回 1002 |
| 6 | 重名员工查错日报 | 只按姓名查 | 支持 `dept_name` 二次筛选 |
| 7 | Dify 里「张伟的成绩」报 400 | 模型把整句塞进 `query` 参数 | 工具参数改为 `student_name`，提示词里写死「不存在 query 参数」 |

---

## 5. 已知局限

1. **没有独立 service 层** —— 规则散在 api 和 dao，规则变多时需要收拢。
2. **接口暂无鉴权** —— 与全项目一致（ISSUE-001），当前靠调用方自觉，后续统一处理。
3. **`x-user-id` 身份识别很弱** —— 另一套企业侧接口（`crm_lead` / `employee_daily_report`）用请求头识别员工，我这套用姓名+部门，两种方式并存，应该统一。
4. **日报与 `employee_daily_report` 存在两套实现** —— 一套按姓名识别，一套按请求头识别，维护时容易改一处漏一处。
5. **测试覆盖只有 3 条** —— 通讯录正常/404、请假时间边界，其余模块尚未覆盖，见 `tests/test_my_modules_hxx.py`。
6. **通讯录只返回联系人，不含组织架构树** —— 入职指引里"公司层级架构"是靠知识库回答的，没有走结构化查询。

---

## 6. 如何验证

```powershell
# 1. 确保后端在跑
python main.py

# 2. 跑本模块测试
python -m pytest tests/test_my_modules_hxx.py -v
```

| 用例 | 验证内容 |
| --- | --- |
| `test_contacts_found_by_keyword` | 关键词「运维」能查到人，返回结构与字段完整 |
| `test_contacts_not_found_returns_404` | 查不到时返回 404 而非空列表 |
| `test_leave_reject_start_after_end` | 时间倒挂被拒绝，且确认未写入脏数据 |

接口文档：启动后打开 <http://127.0.0.1:8000/docs>，分组为「员工通讯录」「员工日报」「学生综管-*」。
