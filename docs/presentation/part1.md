# 部分一汇报包：产品定位 + 整体架构 + 模块一 活动管理

建议时长：6–8 分钟（含 2.5 分钟演示）。

## 1. 讲稿提纲

1. **产品定位（30 秒）**：CampusHub 面向高校学生和活动组织者，把“发布 → 报名 → 签到 → 统计”做成一条可追踪的闭环；一条活动业务从创建到统计全流程可用，每一步有反馈、异常有提示。
2. **角色与模块（30 秒）**：两类角色——学生（浏览、报名、取消、重新报名）与管理员（创建、编辑、发布、取消、删除、查看名单、签到、统计）；三个相互关联的模块——活动管理、报名与认证、签到与数据统计，共用四张表 `users / activities / registrations / checkins`。
3. **整体架构与数据流（1 分钟）**：
   - 前端 Vue 3 SPA：`views`（页面）→ `api/*.js`（接口函数）→ `api/request.js`（Axios 封装、Bearer Token、统一解包、错误提示、Mock 分流）。
   - 后端 FastAPI 分层：`api`（薄路由、鉴权依赖）→ `services`（业务规则、事务、加锁）→ `models`（SQLAlchemy ORM）→ MySQL/SQLite。
   - 统一响应 `{code, message, data}`；成功 HTTP 200，业务失败用错误码 + 对应 HTTP 状态。
4. **模块一 活动管理（演示 + 讲解 3.5 分钟）**：
   - 状态机：`draft → published → cancelled`，没有反向流转，`cancelled` 为终态。
   - 展示状态由前端推导：`cancelled → 已取消`，否则 `is_ended → 已结束`，否则 `draft / published`。
   - 名额不落库：`registered_count` 实时统计 `registrations.status='registered'`，`remaining_slots = max(capacity - registered_count, 0)`。
   - 权限：活动写接口全部 `require_admin`；学生访问草稿统一返回 40401，不暴露存在性。
   - 编辑规则：草稿可改开始时间但须晚于当前时间；已发布不可修改开始时间、新结束时间须晚于当前时间、人数上限不能小于当前有效报名数（40908）；已取消/已结束不可编辑。

## 2. 演示步骤清单（管理员 `admin / Admin@123456`）

| 步骤 | 操作 | 预期反馈 |
|---|---|---|
| 1 | 登录管理员账号 | 跳转 `/admin/activities`，左侧菜单为“活动管理 / 数据统计” |
| 2 | 点击“新建活动”，填写标题、地点、明天开始/结束时间、人数上限 5，保存 | 提示“活动已保存为草稿”，列表出现新活动，状态标签“草稿” |
| 3 | 在列表行点击“发布” | 提示“发布成功”，状态变为“已发布” |
| 4 | 点击“编辑”，观察“开始时间”被禁用并提示不可修改；修改标题并保存 | 提示“活动更新成功”，列表标题更新 |
| 5 | 在列表行点击“取消”，确认 | 提示“活动已取消”，状态变为“已取消”，操作只剩“报名与签到 / 统计” |
| 6 | 在列表行点击“删除”草稿活动（可用种子“社团招新宣讲会”演示） | 确认后提示“删除成功”，活动从列表消失 |
| 7（可选） | 退出，用 `student1` 登录查看活动列表 | 只看到“已发布 / 已取消”的活动，看不到草稿；访问草稿详情 URL 返回“活动不存在或无权访问” |

## 3. 关键实现与代码位置

- 后端业务规则：`backend/app/services/activity_service.py`（`list_activities`、`get_activity`、`create_activity`、`update_activity`、`delete_activity`、`publish_activity`、`cancel_activity`）。
- 路由与权限：`backend/app/api/activities.py`（`require_admin` 保护写接口）。
- 前端页面：`frontend/src/views/activity/ActivityListView.vue`、`ActivityDetailView.vue`、`admin/ActivityManageView.vue`、`admin/ActivityFormView.vue`。
- 状态展示：`frontend/src/constants/enums.js` 的 `getActivityDisplayStatus` 与 `StatusTag.vue`。
- Mock 规则复刻：`frontend/src/mock/activity.js`。

## 4. 预判问答

| 问题 | 回答要点 |
|---|---|
| 为什么展示状态不存数据库？ | 展示状态可由 `status` 和 `end_time` 推导，存库会产生冗余与不一致；PRD §5.2 明确不落库。 |
| 为什么注册人数不存冗余字段？ | 报名/取消会变化，实时聚合保证与 `registrations` 一致；列表聚合计数避免 N+1。 |
| 为什么学生看草稿返回 404 而不是 403？ | 不暴露草稿是否存在，避免信息泄露。 |
| 已发布活动为什么不能改开始时间？ | 学生已基于开始时间做报名决策，改时间会造成不一致；规则写在 PRD §5.4 与 API #7。 |
| 取消活动后报名记录怎么处理？ | 保持 `registered` 不变，不自动取消，仍计入统计；学生端看到“活动已取消”。 |
| 为什么删除只允许草稿？ | 有报名的活动删除会破坏数据完整性；数据库外键 `RESTRICT` 兜底，另有 40910 防御性校验。 |
| 状态机是否允许重新发布？ | 不允许，`cancelled` 为终态，任何反向流转返回 40907。 |
| 时间判断用服务器时间还是数据库时间？ | 统一用应用层 `app.core.time.now()`（北京时间 naive datetime），避免数据库时区差异。 |
| 编辑接口为什么用 PUT 全量替换？ | 契约简单、前后端字段一致；未传的可选字段按 null 处理。 |

## 5. 异常触发演示表

| 操作 | 预期错误码 | 页面/接口表现 |
|---|---|---|
| 已发布活动修改开始时间 | 40001 | 表单“开始时间”已禁用；直接调接口返回“已发布活动不可修改开始时间” |
| 已发布活动把人数上限改到小于已报名数 | 40908 | 保存失败，提示“人数上限不能小于当前已报名人数” |
| 删除非草稿活动 | 40907 | 列表中删除按钮不显示；直接调接口返回状态冲突 |
| 学生访问草稿详情 | 40401 | 页面显示“活动不存在或无权访问” |
| 学生按 `status=draft` 筛选 | 40001 | 学生端不提供草稿筛选项；接口返回参数校验失败 |
| 学生调用活动写接口 | 40301 | 提示“无权限执行该操作” |

## 6. 证据位置

- 后端单测：`backend/tests/test_activity_service.py`（创建校验、发布/取消状态机、编辑规则、删除限制、可见性、字段计算、接口端到端）。
- 前端单测：`frontend/tests/unit/activity/enums.spec.js`、`StatusTag.spec.js`。
- 执行结果：`docs/evidence/`。
