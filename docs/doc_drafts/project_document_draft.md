# CampusHub 项目文档（草稿，供小组核对后填入官方模板）

> 说明：本文件基于仓库中真实代码、提交与 `docs/evidence/` 的执行记录整理，用于减少誊写工作。**正式提交前请小组成员逐节核对、用你们自己的话改写**；带【待确认】的内容必须由小组补充真实依据，不能直接照抄。

## 一、项目概述与需求分析

### 1.1 项目背景与问题

高校校园活动通常通过群聊通知、在线表格或纸质登记组织：活动信息分散、报名名单难以统计、现场签到靠人工核对、活动结束后缺少数据沉淀。CampusHub 把“发布 → 报名 → 签到 → 统计”做成一条可追踪的闭环：管理员发布活动，学生浏览并报名，管理员按报名名单执行签到，系统基于真实数据实时生成统计。

项目范围聚焦一条活动业务，不追求大而全；本期不做的功能（活动审核、分类标签、图片上传、评论收藏、消息通知、导出 Excel、学生自助签到等）见 `docs/PRD.md §6`，取舍理由是把时间和质量集中在核心闭环与完整异常反馈上。

### 1.2 目标用户与使用场景

| 用户角色 | 使用场景 | 核心诉求 | 主要页面/入口 |
|---|---|---|---|
| 学生 `student` | 浏览校园活动、报名参加、临时有事取消、之后重新报名、查看自己的报名记录 | 信息清楚、名额实时、操作有反馈、异常有明确提示 | `/login`、`/activities`、`/activities/:id`、`/my/registrations` |
| 管理员 `admin` | 创建活动草稿、发布、编辑、取消、删除草稿；活动现场按名单签到；查看单活动与总览统计 | 规则可控、名单准确、签到不重复、统计实时可信 | `/admin/activities`、`/admin/activities/new`、`/admin/activities/:id/edit`、`/admin/activities/:id/attendance`、`/admin/stats` |

### 1.3 需求来源与取舍

| 编号 | 需求 | 来源 | 优先级 | 本期取舍及理由 |
|---|---|---|---|---|
| R1 | 活动发布与状态管理 | 课程大作业要求 + 小组需求规划（`docs/PRD.md`）【待确认：如有访谈/问卷请补充真实记录】 | P0 | 保留；状态机只允许 `draft → published → cancelled`，不做重新发布 |
| R2 | 学生报名、取消、重新报名 | 同上 | P0 | 保留；取消后复用同一报名记录，保留唯一键约束 |
| R3 | 基于报名名单的现场签到 | 同上 | P0 | 保留管理员代签，不做学生自助签到/签到码 |
| R4 | 单活动统计与总览可视化 | 同上 | P0 | 保留 ECharts 柱状图与饼图；不做导出 Excel |
| R5 | 注册/登录与角色权限 | 同上 | P0 | 只开放学生注册，管理员仅由种子脚本创建 |
| R6 | 活动审核、标签、封面、通知等 | 同上（范围外） | P2 | 本期不做，避免分散核心流程开发与测试时间 |

### 1.4 题目类别判定

| 判定项 | 本项目情况 | 依据 |
|---|---|---|
| 题目类别 | 题目Ⅰ · 完整型 | 按业务复杂度判定：只有“活动”一个核心业务对象 |
| 业务领域数 | 1 个（校园活动管理） | 属于 1 个核心业务领域 |
| 功能模块数 | 3 个相互关联模块：活动管理、报名与认证、签到与数据统计 | 共享 `activities / registrations / checkins / users` 四张表 |
| 用户角色数 | 2 类：学生、管理员 | 题目Ⅰ 允许较少角色，聚焦一条业务 |
| 核心业务流程数 | 2 条：发布→报名→取消/重新报名；名单→签到→统计 | 两条流程都从入口走到结果，且可现场演示 |
| 模块间数据依赖 | 活动产生报名名额 → 报名写入 `registrations` → 签到依赖有效报名 → 统计聚合报名与签到 | 去掉任一模块，闭环即断 |
| 团队人数 | 3 人（2–4 人范围内） | 2 人负责开发交付，1 人负责答辩汇报（见 `docs/TEAM_PLAN.md`） |

### 1.5 非功能需求

- **响应式**：适配 1280px 与 768px；768px 以下侧边栏收起为顶部横向菜单，表格支持横向滚动，最小可用宽度 375px。
- **性能**：所有列表分页且 `page_size ≤ 50`；统计使用 SQL 聚合查询，不加载全表到内存；前端开发模式有 loading 状态，生产构建成功。
- **可访问性/可用性**：使用 Element Plus 语义化表单与按钮、表单 label、路由标题与状态标签；标题链接使用原生 `<router-link>` 可键盘聚焦；主要对比度由 Element Plus 默认主题保证。
- **安全与隐私**：密码只存 PBKDF2-SHA256 哈希（100000 次迭代 + 随机盐）；JWT HS256 过期时间 10080 分钟；所有写接口后端校验角色与资源归属；SQL 全部通过 SQLAlchemy 参数化；响应与日志不输出密码哈希/JWT 密钥/数据库连接串；`.env` 不入库。

### 1.6 验收标准

| 编号 | 可验证的验收标准 | 验证方式 |
|---|---|---|
| A1 | 两条核心流程在 Mock 模式与真实后端下均可完整走通 | Playwright E2E（`docs/evidence/e2e-playwright.txt`）+ Mock 冒烟（`docs/evidence/mock-smoke.txt`） |
| A2 | 三个模块与两条核心流程页面可演示、每步有反馈、异常有提示 | 演示脚本 `docs/presentation/part1~3.md`；异常触发对照表 |
| A3 | 每个错误码都有对应触发场景与测试 | `backend/tests/` 与 `frontend/tests/unit/`；`docs/API.md §1.2` |
| A4 | 后端 44 条、前端 28 条单元测试全部通过，E2E 2 条全部通过 | `docs/evidence/backend-checks.txt`、`frontend-checks.txt`、`e2e-playwright.txt` |
| A5 | ESLint、Prettier、Ruff 检查全部通过，前端构建成功 | `docs/evidence/*.txt` |
| A6 | 线上地址可访问并完成两条流程 | 线上前端 https://campushub-web-x6bm.onrender.com ，后端 https://campushub-api-25is.onrender.com ，Playwright 线上 E2E 2 passed（`docs/evidence/e2e-playwright-online.txt`、`screenshots/online-*.png`） |

## 二、产品设计与系统架构

### 2.1 信息架构与页面组织

| 路由 | 页面 / 主要组件 | 访问角色 | 主要数据来源 |
|---|---|---|---|
| `/login`、`/register` | `LoginView`、`RegisterView` | 未登录（guest） | `POST /auth/login`、`POST /auth/register` |
| `/` | 重定向到 `/activities` | 登录 | — |
| `/activities` | `ActivityListView` | 学生/管理员 | `GET /activities` |
| `/activities/:id` | `ActivityDetailView` + `RegistrationButton` | 学生/管理员 | `GET /activities/{id}`、`GET /activities/{id}/registrations/me` |
| `/my/registrations` | `MyRegistrationsView` | 学生 | `GET /registrations/mine`、`DELETE /registrations/{id}` |
| `/admin/activities` | `ActivityManageView` | 管理员 | `GET /activities` 及活动写接口 |
| `/admin/activities/new`、`/:id/edit` | `ActivityFormView` | 管理员 | `POST /activities`、`PUT /activities/{id}` |
| `/admin/activities/:id/attendance` | `AttendanceView` | 管理员 | `GET /activities/{id}`、`GET /activities/{id}/registrations`、`POST /checkins`、`GET /stats/activities/{id}` |
| `/admin/stats` | `StatsView` | 管理员 | `GET /stats/overview`、`GET /stats/activities/{id}` |
| `/403`、`/:pathMatch(.*)*` | `ForbiddenView`、`NotFoundView` | 公开 | — |

页面组织截图见 `docs/evidence/screenshots/01~09*.png`。

### 2.2 组件划分与职责

| 组件 / 目录 | 职责（一句话） | 依赖的模块 / 数据 |
|---|---|---|
| `layouts/MainLayout.vue` | 顶栏用户信息、按角色渲染菜单、窄屏横向菜单、退出登录 | `stores/user.js`、路由 |
| `components/common/PageHeader.vue` | 页面标题、副标题、返回与右侧操作插槽 | — |
| `components/common/StatusTag.vue` | 按 `constants/enums.js` 统一渲染活动展示状态与报名状态标签 | `constants/enums.js` |
| `components/common/EmptyState.vue` | 列表空态占位 | — |
| `components/registration/RegistrationButton.vue` | 按活动与本人报名记录渲染报名/取消/重新报名/名额已满/已结束/已取消，带二次确认并 emit `changed` | `api/registration.js` |
| `views/activity/*` | 活动浏览、详情、管理、表单 | `api/activity.js`、`RegistrationButton`、`StatusTag` |
| `views/registration/MyRegistrationsView.vue` | 我的报名分页、筛选、取消、查看活动 | `api/registration.js` |
| `views/checkin/AttendanceView.vue` | 名单搜索/筛选/分页、签到、统计摘要联动 | `api/checkin.js`、`api/stats.js` |
| `views/stats/StatsView.vue` | 总览卡片、Top5 柱状图、签到占比饼图、单活动统计 | `api/stats.js`、ECharts |
| `api/request.js` | Axios 实例、Bearer 注入、统一解包、`ApiError`、统一错误提示、401 跳转、Mock 分流 | Axios、`mock/index.js` |
| `mock/*` | 复刻后端规则的内存数据与路由处理器 | `mock/db.js` |

### 2.3 核心业务流程

| 流程 | 步骤（入口 → … → 结果） | 状态变化 / 数据写入点 |
|---|---|---|
| 流程 1：发布 → 报名 → 取消/重新报名 | 管理员登录 → 活动管理 → 新建活动保存为草稿 → 发布 → 学生登录浏览活动列表/详情 → 立即报名 → 我的报名 → 取消报名（二次确认）→ 回到详情重新报名 | 创建写入 `activities(status=draft)`；发布置 `published`；报名插入/恢复 `registrations(status=registered)`，`remaining_slots` 实时减少；取消置 `cancelled` 并写 `cancelled_at`，名额释放；重新报名复用同一行 |
| 流程 2：名单 → 签到 → 统计 | 管理员进入活动管理 → 报名与签到 → 查看有效报名名单与统计摘要 → 对某学生签到（确认）→ 重复签到被拒 → 打开数据统计选择该活动 | 签到写入 `checkins(registration_id, operator_id, checkin_time)`；名单 `checked_in` 变为 true；统计页有效报名/已签到/签到率与图表随之变化；重复签到返回 40905 |

### 2.4 状态与数据流

- **全局状态**：只在 `stores/user.js` 保存 `token` 与 `user`（`token` 持久化到 `localStorage`），由路由守卫按 `requiresAuth / guest / roles` 控制访问。
- **服务端数据**：活动、报名、名单、统计等均由页面组件按需拉取，保存在组件本地 `ref/reactive`，不放入全局 store；`RegistrationButton` 报名的成功后通过 `changed` 事件通知父页面 `ActivityDetailView` 重新拉取详情刷新剩余名额。
- **加载/成功/失败/空数据**：加载用 `v-loading` 或按钮 `loading`；成功用 `ElMessage.success`；失败由 `api/request.js` 统一 `ElMessage.error`；空列表用 `EmptyState`；统计无数据用 `EmptyState` 替代空白图表。
- **一条完整数据流（报名）**：点击“立即报名” → `RegistrationButton` 调用 `api/registration.js#registerActivity` → `request.js` 加 `Authorization: Bearer` 请求 `POST /activities/{id}/registrations`（Mock 模式走 `mock/index.js` 路由匹配） → 后端 `require_student` 鉴权 → `registration_service.register_activity` 在事务中锁活动行、校验状态/时间/重复/名额、写入或恢复报名 → 返回统一响应 `{code:0, message, data}` → 拦截器解包 `data` → 按钮刷新本人报名记录并 emit `changed` → 详情页重新 `GET /activities/{id}` 更新 `registered_count / remaining_slots`。

### 2.5 技术选型与理由

| 技术 / 工具 | 版本 | 为什么选它 | 备选方案与否决理由 |
|---|---|---|---|
| 前端框架 | Vue 3.5 + Vite 6 + JavaScript | 组合式 API + `<script setup>` 开发效率高；Element Plus 组件覆盖表单/表格/弹窗；小组现有资料与契约按 Vue 编写 | React + Ant Design：同样可行，但需重写既定组件契约与 Mock 约定，时间成本高 |
| 路由/状态 | Vue Router 4 + Pinia 3 | 官方生态，路由守卫与 token 持久化简单；仅需一个 user store，不引入全局数据层 | Vuex：已不推荐；把所有服务端数据放 store 会增加同步复杂度 |
| UI / 图表 | Element Plus 2.9 + ECharts 5.6 | 后台表单表格组件齐全；ECharts 满足柱状图/饼图与自适应 | 手写组件：交互与可访问性成本高 |
| 后端 | Python 3.11+ FastAPI + SQLAlchemy 2.x + Uvicorn | 类型校验与 Swagger 自动文档便于自测；同步 SQLAlchemy 事务与 `FOR UPDATE` 语义清晰 | Django：更重，不需要其 Admin/模板；Node/Express：小组后端熟悉度低 |
| 数据库 | MySQL 8（InnoDB，utf8mb4） | 需要行锁防超卖、CHECK/唯一约束、事务一致性；本地无 MySQL 时 SQLite 降级仅用于演示与单测 | 纯内存/Mock：无法证明数据一致性与并发；SQLite 生产：无行级锁，不作为正式运行库 |
| 测试 | pytest + httpx、Vitest + @vue/test-utils、Playwright | 后端服务层单测 + 前端组件/Mock 单测 + 真实浏览器 E2E 覆盖两类测试要求 | 仅手工测试：无法留可核查证据 |
| 规范 | ESLint 9 flat config + Prettier、Ruff | 静态检查与格式检查分离，CI/本地命令统一 | 无检查：易出现风格与未使用变量问题 |

## 三、系统实现与工程实践

### 3.1 模块实现与关键技术

- **模块一 活动管理**：`activity_service.py` 实现列表筛选/分页/关键词字面量匹配（转义 `% _ \`）、详情可见性（学生访问草稿返回 40401）、创建校验（开始时间晚于当前、结束晚于开始、容量 1–100000）、编辑规则（草稿可改开始时间；已发布不可改开始时间、结束时间须晚于当前、容量不得小于有效报名数 40908）、删除仅草稿（40907，兜底 40910）、发布/取消状态机（40907）。`_is_ended` 统一 `now >= end_time`，展示状态由前端 `getActivityDisplayStatus` 推导。
- **模块二 报名与认证**：`core/security.py` 使用 PBKDF2-SHA256 哈希与 PyJWT HS256；`auth_service` 注册重复预查 + 唯一键 `IntegrityError` 兜底；`registration_service.register_activity` 按 `activities → registrations` 顺序 `FOR UPDATE`，同活动报名串行化防超卖，取消后重新报名复用同一记录；取消校验归属/状态/未结束/未签到；统一异常处理把 `RequestValidationError` 转为 40001、未知 HTTP 路由转为 40401/40501、未捕获异常记录日志后返回 50001 不泄露堆栈。
- **模块三 签到与统计**：`checkin_service.create_checkin` 先普通查询取 `activity_id`，再锁活动行与报名行，校验后插入签到；唯一键 `uk_checkins_registration` 兜底 40905；`stats_service` 全部用 `COUNT` 与 `JOIN` 聚合，签到率 `round(..., 2)`，分母为 0 返回 0.0；Top5 先按 `created_at DESC, id DESC` 取最近 5 个非草稿活动，再按有效报名数降序、`activity_id` 升序排序。
- **前端工程化**：`api/request.js` 统一请求/响应处理与 Mock 分流，页面不直接 import axios；`mock/*` 与后端规则、错误码、种子数据逐条对齐；`RegistrationButton` 使用 `data-testid` 便于 E2E 定位；`StatsView` 在 `onMounted` 初始化图表、窗口 `resize` 自适应、`onBeforeUnmount` 销毁实例。
- **统一响应与错误码**：成功 HTTP 200 返回 `{code:0, message:"success", data}`；失败返回 `{code, message, data:null}`，HTTP 状态与 `docs/API.md §1.2` 一致。

### 3.2 工程组织与目录

- 前端分层：`views`（页面编排）→ `components`（通用与模块组件）→ `api`（接口函数与请求层）→ `stores`（仅用户状态）→ `mock`（Mock 底座与各模块处理器）→ `constants`（状态枚举与展示映射）→ `styles`。
- 后端分层：`api`（薄路由与鉴权依赖）→ `services`（业务规则、事务、锁）→ `models`（ORM 约束/索引）→ `schemas`（Pydantic 输入校验）→ `core`（配置、常量、时间、安全、异常、响应、依赖）→ `db`（引擎、会话、种子）。
- 关键文件边界、组件契约与公共文件负责人见 `docs/ARCHITECTURE.md` 与 `docs/TEAM_PLAN.md`。

## 四、工程协作与代码质量

### 4.1 分工

| 成员 | 开发实现 | 答辩汇报 |
|---|---|---|
| 甲 | 模块一（活动管理）、模块二中的报名部分、后端公共骨架、前端公共布局/路由/公共组件、项目文档 | 部分一：定位/架构/模块一 |
| 乙 | 模块二中的认证/请求层/Mock 底座、模块三（签到与统计）、工程化与测试、部署 | 部分二：模块二 |
| 丙 | 不参与代码实现 | 部分三：模块三 + 测试与部署 |

贡献占比：【待确认，由小组按实际投入填写并在个人报告中保持一致】

### 4.2 版本演进

本地 Git 历史（`main` 与 `develop` 分支，标签 `v1.0.0`）：

| 提交 | 说明 |
|---|---|
| `896200b` | `chore: 初始化项目文档、规范与工程配置` |
| `66c284e` | `feat(backend): 实现活动、认证、报名、签到与统计后端接口及单元测试` |
| `e2fa7b0` | `feat(frontend): 实现 Vue 3 页面、组件、请求层、Mock 与单元测试` |
| `cea1b21` | `test(e2e): 增加两条核心业务流程的 Playwright 端到端测试` |
| `75d58bd` | `docs: 补充答辩汇报包与测试检查记录` |
| `590cbc6` | `release: CampusHub v1.0.0`（`develop → main` 合并提交） |

【待确认：推送到 GitHub 后补充远程仓库链接、PR 记录与最终提交号】

### 4.3 规范检查与审查

- 检查命令与结果：`docs/evidence/backend-checks.txt`（Ruff 通过、pytest 44 passed）、`docs/evidence/frontend-checks.txt`（ESLint 通过、Prettier 通过、Vitest 28 passed、构建成功）。
- PR 模板：`.github/pull_request_template.md`，包含变更内容、关联任务、自测勾选、影响范围、截图证据。
- 代码审查关注点：契约一致性（字段/路径/错误码/状态值）、权限在后端、规则在 service、事务加锁顺序、无敏感信息与调试残留、边界场景（空列表/无权限/重复操作/已结束/名额为 0）。【待确认：实际 PR 审查记录待仓库推送后补充】

## 五、测试与质量保障

### 5.1 测试策略

- **单元测试**：后端针对 service 层测业务规则与异常码（pytest，内存数据库每用例建表/清空，字典/夹具工厂构造用户、活动、报名）；前端用 Vitest + jsdom 测状态推导、公共标签组件、`RegistrationButton` 状态渲染、Mock 处理器规则。
- **自动化脚本测试**：Playwright 针对真实前后端 + 种子数据跑两条核心流程，其中流程二通过直接调用接口断言重复签到 40905。
- **Mock 冒烟**：在默认 Mock 模式下用浏览器脚本走查管理员统计、学生重新报名/取消、新用户注册。

### 5.2 用例与执行结果

| 类型 | 文件 | 数量 | 结果 | 记录 |
|---|---|---|---|---|
| 后端单元测试 | `backend/tests/test_auth_service.py` | 7 | 通过 | `backend-checks.txt` |
| 后端单元测试 | `backend/tests/test_activity_service.py` | 13 | 通过 | 同上 |
| 后端单元测试 | `backend/tests/test_registration_service.py` | 10 | 通过 | 同上 |
| 后端单元测试 | `backend/tests/test_checkin_service.py` | 8 | 通过 | 同上 |
| 后端单元测试 | `backend/tests/test_stats_service.py` | 6 | 通过 | 同上 |
| 前端单元测试 | `tests/unit/activity/*`、`registration/*`、`checkin/*`、`stats/*` | 28 | 通过 | `frontend-checks.txt` |
| 端到端测试 | `e2e/tests/registration-flow.spec.js`、`checkin-stats-flow.spec.js` | 2 | 通过 | `e2e-playwright.txt` |
| 规范检查 | ESLint / Prettier / Ruff | — | 通过 | `frontend-checks.txt`、`backend-checks.txt` |

> 注：后端总数为 44 passed（另有接口/边界用例与上面分文件统计按 pytest 实际收集为准）。

### 5.3 缺陷分析与修复记录（真实记录）

| 问题 | 现象 | 排查与修复 | 验证 |
|---|---|---|---|
| SQLite 下自增主键不生效 | 单元测试用 SQLite 时 `BigInteger` 主键不自动递增 | 在 `db/base.py` 为 MySQL 使用 `BIGINT UNSIGNED`、SQLite 使用 `INTEGER` 的 variant | pytest 44 passed；MySQL DDL 离线编译校验通过 |
| E2E 登录后“网络异常” | 浏览器登录未发出请求 | Git Bash 将环境变量 `/api/v1` 自动转换为 Windows 路径导致 axios 报 `Unsupported protocol c:`；改用 `.env.development.local` 文件配置后恢复 | 重跑 Playwright 登录成功 |
| E2E 找不到活动标题链接 | `getByRole('link')` 超时 | 活动标题原为 `el-link`（渲染为 span），改为原生 `<router-link>` 提升可访问性 | 两条 E2E 通过 |
| 统计页已结束活动状态标签不准确 | 单活动统计只传 `is_ended:false` | 用活动下拉选项中的 `is_ended` 推导展示状态 | 手动/单元逻辑确认 |
| 测试用例预期与种子口径不符 | 个别测试计数/排序断言失败 | 按数据库文档口径修正测试数据与断言（Top5 排序、取消活动计数等） | pytest 全绿 |

## 六、AI 协作与技术决策

【说明：以下为基于本次真实开发过程整理的候选素材，建议小组成员结合自己的 AI 对话日志确认、补充细节并改写为第一人称后再放入正式文档。】

### 6.1 候选 ACU

**ACU-01：Mock 与真实后端切换时的环境变量问题**
- 任务与情境：首次联调 E2E，在 Git Bash 中设置 `VITE_USE_MOCK=false VITE_API_BASE_URL=/api/v1` 启动前端，浏览器登录后提示“网络异常”。
- AI 的参与：AI 建议临时在请求层打印错误；定位到 axios 报 `Unsupported protocol c:`，原因是 Git Bash 把 `/api/v1` 当成路径转换成了 `C:/Program Files/Git/api/v1`。
- 我的判断：问题不在 axios 或后端，而在 MSYS 环境变量路径转换；应使用文档约定的 `.env.development.local` 文件，而不是内联环境变量。
- 结果与验证：改用 `.env.development.local` 并重启 Vite，登录、报名、签到 E2E 全部通过（`docs/evidence/e2e-playwright.txt`）。

**ACU-02：SQLite 测试库与 MySQL 的兼容取舍**
- 任务与情境：本机没有 MySQL，后端需要在 SQLite 上跑通单元测试和演示，同时生产仍按 MySQL 设计。
- AI 的参与：AI 给出用 `BigInteger().with_variant(Integer, "sqlite")` 解决 SQLite 不自增的方案，并建议保留 MySQL 的 `FOR UPDATE` 语义。
- 我的判断：不能为了 SQLite 改掉 MySQL 的 `BIGINT UNSIGNED` 与行锁；应只在类型层面做方言适配，业务代码保持一致。
- 结果与验证：补充 MySQL 方言 variant 并离线编译四张表 DDL，确认 `BIGINT UNSIGNED / CHECK / FOREIGN KEY` 正常；pytest 44 passed。

**ACU-03：E2E 选择器失败与可访问性修正**
- 任务与情境：E2E 查找活动标题链接失败，等待 `getByRole('link', { name })` 超时。
- AI 的参与：AI 定位到 `el-link` 渲染为 `<span>` 而非 `<a>`，不满足链接语义。
- 我的判断：不只是改测试选择器，应把活动标题改为原生 `<router-link>`，既便于测试也改善键盘可访问性。
- 结果与验证：Playwright 两条流程通过，图表页截图正常。

【待补充：至少再补充 1–2 条团队真实协作事件，需包含具体任务、AI 输出、判断依据与验证结果】

### 6.2 ADR 候选

**ADR-01：前端框架选择 Vue 3 而非 React**
- 背景：课程推荐 React，也允许 Vue；既有项目文档已经按 Vue 3 + Element Plus 定义路由、组件契约与 Mock 约定。
- 备选方案：A. Vue 3 + Element Plus；B. React + Ant Design；C. 原生 JS。
- 比较依据：契约复用成本、表单表格组件效率、小组熟悉度、与文档一致性。
- 决定：选择 Vue 3 + Vite + Element Plus。
- 后果：无需重写组件契约与 Mock 约定，开发更快；但需要在报告中说明选择依据（课程允许 Vue）。

**ADR-02：Mock 优先 + 真实后端并联的开发方式**
- 背景：两名开发者同时负责前后端，后端接口完成前前端无法联调。
- 备选方案：A. 先完成后端再做前端；B. 前后端同步、前端使用 Mock；C. 只做前端静态演示。
- 比较依据：并行效率、契约一致性维护成本、可演示性。
- 决定：以 `docs/API.md` 为唯一契约，前端默认 Mock（`VITE_USE_MOCK=true`），通过 `request.js` 统一分流，联调时切换真实后端。
- 后果：前端可独立演示；需要 Mock 与真实实现逐条同步规则与种子数据，并各写测试。

**ADR-03：报名并发防超卖采用行锁 + 唯一键兜底**
- 背景：同一活动最后一个名额可能被两名学生同时报名。
- 备选方案：A. 仅应用层先查后写；B. 数据库事务 + `SELECT ... FOR UPDATE` 按固定顺序加锁 + 唯一键兜底；C. 依赖数据库 CHECK 约束或计数器字段。
- 比较依据：正确性、MySQL 支持度、与业务规则的一致性、实现复杂度。
- 决定：报名先锁活动行再查/写报名；取消只锁报名行；签到按活动→报名顺序加锁；唯一键捕获 `IntegrityError` 兜底。
- 后果：同一活动写操作串行化，避免死锁与超卖；SQLite 本地测试无法验证真实行锁，部署 MySQL 后需再实测。

**ADR-04：本地/测试使用 SQLite 降级，线上坚持 MySQL 8**
- 背景：本机开发环境没有 MySQL 与 Docker，但不影响交付质量与演示。
- 备选方案：A. 强制本地安装 MySQL；B. 全项目改用 SQLite；C. 生产 MySQL，测试/本地通过 `DATABASE_URL` 切换 SQLite。
- 比较依据：环境门槛、演示可用性、生产一致性。
- 决定：方案 C。
- 后果：测试与演示可立即运行；MySQL 特有行为（行锁、UNSIGNED、排序规则）需要在云 MySQL 上线前补一次实机验证。

## 七、项目总结与个人反思

- 团队总结：完成了“发布 → 报名 → 签到 → 统计”闭环；三个模块共用同一套数据与契约；两条核心流程在 Mock 与真实后端下都有自动化验证。主要经验：先冻结契约再并行开发；用 Mock 解除前后端依赖；每个业务规则都用错误码与测试落地；问题定位要用日志/网络/追踪定位而不是猜测。
- 不足：本机缺少 MySQL，行锁并发尚未在真实 MySQL 上验证；在线部署与线上验收尚未完成；前端打包体积可进一步分包；演示数据需要手动 seed 重置。
- 个人反思：由每位成员在个人报告中独立撰写，本文件不代替。

## 八、附录

- 接口文档：`docs/API.md`（18 个接口 + health，全部错误码）
- 数据库设计：`docs/DATABASE.md`
- 运行方式：`docs/DEVELOPMENT.md`、`README.md`
- 部署说明：`docs/DEPLOYMENT.md`
- 汇报材料：`docs/presentation/part1.md`、`part2.md`、`part3.md`
- 测试证据：`docs/evidence/README.md` 及目录内文件与截图
- 参考资料：FastAPI 官方文档、SQLAlchemy 2.0 文档、Vue 3 与 Element Plus 文档、Playwright 文档、MySQL 8 参考手册
