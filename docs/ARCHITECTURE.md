# CampusHub 系统架构设计

## 1. 技术栈

| 层 | 技术 | 版本建议 |
|---|---|---|
| 前端框架 | Vue 3（`<script setup>`，Composition API）+ Vite + JavaScript（不用 TS） | Vue ^3.5，Vite ^6 |
| UI | Element Plus（+ `@element-plus/icons-vue`） | ^2.9 |
| 路由 | Vue Router 4（history 模式） | ^4.5 |
| 状态 | Pinia（仅 `user` store） | ^2.2 / ^3 |
| HTTP | Axios | ^1.7 |
| 图表 | ECharts（仅 `StatsView` 使用） | ^5.5 |
| 后端 | Python 3.11/3.12 + FastAPI + Uvicorn | FastAPI ≥ 0.115 |
| ORM | SQLAlchemy 2.x（同步、`DeclarativeBase`、`Mapped`/`mapped_column`） | ^2.0 |
| 驱动 | PyMySQL + cryptography | ^1.1 |
| 配置 | pydantic-settings（读 `.env`） | ^2.x |
| 认证 | PyJWT（HS256）+ 标准库 PBKDF2 | PyJWT ^2.8 |
| 数据库 | MySQL 8.0+（utf8mb4） | 8.0/8.4 |
| 测试 | pytest + httpx（后端）；Vitest + @vue/test-utils + jsdom（前端）；Playwright（E2E） | — |
| 规范 | ESLint 9（flat config）+ Prettier；Ruff | — |
| 部署 | 前端静态托管 + 后端 uvicorn + 云 MySQL（平台由 C 在 D6 前按小组资源确定） | — |

依赖版本以首次安装的稳定版为准，`package-lock.json` 必须提交；`requirements.txt` 使用 `>=x,<y` 区间。

## 2. 总体架构与数据流

```
┌────────────── frontend (Vue 3 SPA) ──────────────┐        ┌────────── backend (FastAPI) ──────────┐
│ views/*.vue                                       │        │ api/*.py  薄路由：参数校验、鉴权依赖      │
│   └─ api/<module>.js  (返回已解包的 data)           │ HTTP   │   └─ services/*.py 业务规则、事务       │
│        └─ api/request.js                           │ ─────▶ │        └─ models/*.py SQLAlchemy ORM   │
│             ├─ VITE_USE_MOCK=true  → mock/index.js │ /api/v1│ core/: config, security, deps,        │
│             └─ VITE_USE_MOCK=false → Axios → Vite  │        │        exceptions, response, constants │
│ stores/user.js (token, user)                       │        │ db/: session, base, seed               │
└───────────────────────────────────────────────────┘        └───────────────────┬───────────────────────┘
                                                                                 ▼
                                                                        MySQL 8: users / activities /
                                                                        registrations / checkins
```

请求流程（真实后端）：页面调用 `api/activity.js` 中的 `listActivities(params)` → `request.js` 请求拦截器加 `Authorization: Bearer <token>` → 后端 `deps.get_current_user` / `require_admin` 鉴权 → 路由调用 service → service 用 Session 查询/事务 → 路由返回 `success(data)` → 响应拦截器检查 `code === 0`，成功 resolve `data`，失败 reject `ApiError` 并弹一次 `ElMessage.error`；`401` 额外清空登录态并跳转 `/login?redirect=<当前路径>`。

Mock 流程：`request.js` 检测到 `VITE_USE_MOCK === 'true'` 时，不经过网络，调用 `mock/index.js` 的 `mockRequest({ method, url, params, data })`；它按“方法 + 路径模板”匹配各模块 handler（如 `'GET /activities/:id'`），handler 读写 `mock/db.js` 的内存数据并返回业务 `data`；抛 `MockError(code, message)` 时包装为失败响应。之后与真实响应走同一套解包/报错逻辑。

## 3. 前端架构

### 3.1 路由表（`src/router/index.js`，A 负责；骨架阶段一次性建好）

| 路径 | name | 组件 | meta |
|---|---|---|---|
| `/login` | Login | `views/auth/LoginView.vue` | `guest: true` |
| `/register` | Register | `views/auth/RegisterView.vue` | `guest: true` |
| `/` | — | 重定向到 `/activities` | — |
| `/activities` | ActivityList | `views/activity/ActivityListView.vue` | `requiresAuth` |
| `/activities/:id` | ActivityDetail | `views/activity/ActivityDetailView.vue` | `requiresAuth` |
| `/my/registrations` | MyRegistrations | `views/registration/MyRegistrationsView.vue` | `requiresAuth, roles: ['student']` |
| `/admin/activities` | AdminActivityManage | `views/activity/admin/ActivityManageView.vue` | `requiresAuth, roles: ['admin']` |
| `/admin/activities/new` | AdminActivityCreate | `views/activity/admin/ActivityFormView.vue` | `requiresAuth, roles: ['admin']` |
| `/admin/activities/:id/edit` | AdminActivityEdit | `views/activity/admin/ActivityFormView.vue` | `requiresAuth, roles: ['admin']` |
| `/admin/activities/:id/attendance` | AdminAttendance | `views/checkin/AttendanceView.vue` | `requiresAuth, roles: ['admin']` |
| `/admin/stats` | AdminStats | `views/stats/StatsView.vue` | `requiresAuth, roles: ['admin']` |
| `/403` | Forbidden | `views/error/ForbiddenView.vue` | — |
| `/:pathMatch(.*)*` | NotFound | `views/error/NotFoundView.vue` | — |

守卫规则：有 token 且 `user` 为空时先 `await userStore.fetchMe()`（失败则登出）；未登录访问 `requiresAuth` → `/login?redirect=fullPath`；已登录访问 `guest` 页 → 按角色跳默认页（管理员 `/admin/activities`，学生 `/activities`）；角色不符 → `/403`。登录/注册成功后：有 `redirect` 则回跳，否则按角色跳默认页。

### 3.2 菜单（`MainLayout.vue`，A 负责）

- 顶栏：Logo“CampusHub”、当前用户 `real_name` + 角色标签、退出登录。
- 侧边菜单（`el-menu`，路由模式）：学生 → 活动列表 `/activities`、我的报名 `/my/registrations`；管理员 → 活动管理 `/admin/activities`、数据统计 `/admin/stats`。管理员的“报名与签到”入口放在活动管理列表行操作和活动详情页按钮，不单独设菜单。
- 主区域 `<router-view />`。768px 以下侧边栏收起为顶部横向菜单。

### 3.3 前端分层约定

- `views/` 只做页面编排与交互；`components/<module>/` 放本模块可复用组件；`components/common/` 只允许放 A 维护的公共组件。
- 组件命名 PascalCase，文件名与组件名一致；页面组件以 `View.vue` 结尾。
- 只通过 `src/api/<module>.js` 发请求，页面中禁止直接 import axios。
- 状态值、文案、标签颜色统一从 `src/constants/enums.js` 取：

```js
export const ROLE = { STUDENT: 'student', ADMIN: 'admin' }
export const ACTIVITY_STATUS = { DRAFT: 'draft', PUBLISHED: 'published', CANCELLED: 'cancelled' }
export const REGISTRATION_STATUS = { REGISTERED: 'registered', CANCELLED: 'cancelled' }
// 展示状态：'draft' | 'published' | 'ended' | 'cancelled'
export function getActivityDisplayStatus(activity) {
  if (activity.status === 'cancelled') return 'cancelled'
  if (activity.is_ended) return 'ended'
  return activity.status // 'draft' | 'published'
}
export const ACTIVITY_DISPLAY_META = {
  draft: { label: '草稿', tagType: 'info' },
  published: { label: '已发布', tagType: 'success' },
  ended: { label: '已结束', tagType: 'warning' },
  cancelled: { label: '已取消', tagType: 'danger' },
}
export const REGISTRATION_STATUS_META = {
  registered: { label: '已报名', tagType: 'success' },
  cancelled: { label: '已取消', tagType: 'info' },
}
```

### 3.4 跨模块组件契约（只此一处，不得更改签名）

| 组件 | 负责人 | 使用方 | Props | Emits | 行为 |
|---|---|---|---|---|---|
| `components/registration/RegistrationButton.vue` | B | A 的 `ActivityDetailView.vue`（仅学生角色渲染） | `activity: Object`（必填，`ActivityDetail` 结构） | `changed`（报名/取消/重新报名成功后触发） | 挂载时调用 `GET /activities/{id}/registrations/me`；按“活动已取消 / 已结束 / 未报名 / 已报名 / 已取消(可重新报名) / 名额已满”渲染按钮与二次确认；成功后 emit `changed`，A 重新拉取详情以更新名额 |
| `components/common/StatusTag.vue` | A | 全部 | `type: 'activity' \| 'registration'`，`value: String`（展示状态或报名状态） | — | 按 `enums.js` 渲染 `el-tag` |
| `components/common/PageHeader.vue` | A | 全部 | `title`，`subtitle?` | — | 页面标题 + 可选返回/右侧插槽 |
| `components/common/EmptyState.vue` | A | 全部 | `description?` | — | 空列表占位 |

### 3.5 前端目录结构（唯一负责人）

```
frontend/
├── package.json / package-lock.json      [C] 依赖与脚本（骨架由 A 初始化后移交 C，其他人加依赖须经 C）
├── vite.config.js                        [C] /api 代理到 http://127.0.0.1:8000；test 配置
├── eslint.config.js / .prettierrc.json   [C]
├── index.html                            [A]
├── .env.development                      [B] VITE_USE_MOCK=true  VITE_API_BASE_URL=/api/v1（提交）
├── .env.production                       [C] VITE_USE_MOCK=false（提交，API 地址由 C 部署时设置）
├── .env.example                          [B] 列出全部 VITE_ 变量
├── src/
│   ├── main.js / App.vue                 [A]
│   ├── router/index.js                   [A]
│   ├── layouts/MainLayout.vue            [A]
│   ├── styles/variables.css, global.css  [A]
│   ├── constants/enums.js                [A]
│   ├── components/
│   │   ├── common/PageHeader.vue, StatusTag.vue, EmptyState.vue   [A]
│   │   ├── activity/*                    [A]
│   │   ├── registration/RegistrationButton.vue 及本模块组件         [B]
│   │   └── checkin/*                     [C]
│   ├── api/
│   │   ├── request.js                    [B] axios 实例、拦截器、Mock 分流、ApiError
│   │   ├── auth.js                       [B]
│   │   ├── activity.js                   [A]
│   │   ├── registration.js               [B]
│   │   ├── checkin.js / stats.js         [C]
│   ├── stores/user.js                    [B] state: token, user；actions: login, register, fetchMe, logout
│   ├── mock/
│   │   ├── index.js                      [B] 路由表聚合 + 匹配 + 300ms 延迟 + 错误包装；import 各模块 handlers
│   │   ├── db.js                         [B] 内存种子数据（users/activities/registrations/checkins）
│   │   ├── auth.js / registration.js     [B]
│   │   ├── activity.js                   [A]
│   │   └── checkin.js / stats.js         [C]
│   └── views/
│       ├── error/ForbiddenView.vue, NotFoundView.vue               [A]
│       ├── auth/LoginView.vue, RegisterView.vue                    [B]
│       ├── activity/ActivityListView.vue, ActivityDetailView.vue   [A]
│       ├── activity/admin/ActivityManageView.vue, ActivityFormView.vue [A]
│       ├── registration/MyRegistrationsView.vue                    [B]
│       ├── checkin/AttendanceView.vue                              [C]
│       └── stats/StatsView.vue                                     [C]
└── tests/unit/
    ├── setup.js                          [C]
    ├── activity/*.spec.js                [A]
    ├── registration/*.spec.js            [B]
    └── checkin/*.spec.js, stats/*.spec.js [C]
```

Mock handler 约定（`mock/index.js` 聚合）：

```js
// mock/activity.js 示例形态
import { db, MockError, now } from './db'
export default {
  'GET /activities': ({ query, currentUser }) => { /* 返回 data */ },
  'GET /activities/:id': ({ params, currentUser }) => { /* 返回 data */ },
  // ...
}
// handler 参数：{ params, query, body, currentUser, token }；返回值 = 业务 data；抛 MockError(code, message)
// mock 登录后 token 形如 "mock-token-<userId>"，currentUser 由 mock/index.js 根据 token 解析
```

## 4. 后端架构

### 4.1 分层与职责

| 层 | 文件 | 职责 | 禁止 |
|---|---|---|---|
| 路由 `api/` | `auth.py` `activities.py` `registrations.py` `checkins.py` `stats.py` `router.py` | 声明路径/方法、依赖注入（`get_db`、`get_current_user`、`require_admin`、`require_student`）、调用 service、返回 `success(data)` | 写业务规则、直接 commit、拼 SQL |
| 业务 `services/` | 与模块同名 | 业务校验（抛 `AppError`）、事务边界、`SELECT ... FOR UPDATE`、聚合统计 | 依赖 FastAPI 的 Request/Response 对象 |
| 模型 `models/` | `user.py` `activity.py` `registration.py` `checkin.py` | 表结构、关系、约束、索引 | 写业务逻辑、import service |
| 结构 `schemas/` | 与模块同名 + `common.py` | Pydantic v2 请求体校验（格式类）与响应模型 | 访问数据库 |
| 核心 `core/` | 见下 | 配置、常量、时间、安全、异常、响应、依赖 | 依赖任何具体模块 service |
| 数据库 `db/` | `base.py` `session.py` `seed.py` | 引擎与会话、建表与种子 | 被业务代码绕过 session 直接使用 |

错误处理：业务代码只抛 `AppError(code, message, http_status)`（见 `core/exceptions.py`）；全局处理器将其转为统一响应；`RequestValidationError`（422）统一转 40001；`StarletteHTTPException`（404/405）转为 40401/40501；其余异常记录日志后返回 50001，不暴露堆栈。成功响应统一 `success(data)` → `{"code": 0, "message": "success", "data": data}`，HTTP 状态一律 200（错误除外）。

鉴权依赖：`get_current_user` 解析 `Authorization: Bearer` → `40101`；`require_admin` / `require_student` 角色不符 → `40301`。

### 4.2 后端目录结构（唯一负责人）

```
backend/
├── requirements.txt / requirements-dev.txt   [B]
├── ruff.toml                                 [C]
├── .env.example                              [B]
├── app/
│   ├── main.py                               [B] 创建 app、CORS、注册异常处理器、include api.router
│   ├── core/
│   │   ├── config.py                         [B] Settings：APP_ENV, DATABASE_URL, TEST_DATABASE_URL, JWT_SECRET,
│   │   │                                         TOKEN_EXPIRE_MINUTES, CORS_ORIGINS, ADMIN_USERNAME, ADMIN_PASSWORD
│   │   ├── constants.py                      [B] UserRole, ActivityStatus, RegistrationStatus, ErrorCode, 错误文案
│   │   ├── time.py                           [B] now()：Asia/Shanghai 的 naive datetime
│   │   ├── security.py                       [B] hash_password / verify_password / create_token / decode_token
│   │   ├── exceptions.py                     [B] AppError + 全局异常处理器
│   │   ├── response.py                       [B] success(data)；PageData 构造
│   │   └── deps.py                           [B] get_db, get_current_user, require_admin, require_student
│   ├── db/
│   │   ├── base.py                           [B] DeclarativeBase
│   │   ├── session.py                        [B] engine, SessionLocal
│   │   └── seed.py                           [B] python -m app.db.seed：建表 + 清空 + 种子数据（APP_ENV=production 拒绝执行）
│   ├── models/
│   │   ├── __init__.py / user.py             [B] __init__ 导入全部模型，保证 create_all 建 4 张表
│   │   ├── activity.py                       [A]
│   │   ├── registration.py                   [B]
│   │   └── checkin.py                        [C]
│   ├── schemas/
│   │   ├── common.py / auth.py               [B]
│   │   ├── activity.py                       [A]
│   │   ├── registration.py                   [B]
│   │   └── checkin.py / stats.py             [C]
│   ├── services/
│   │   ├── auth_service.py                   [B]
│   │   ├── activity_service.py               [A]
│   │   ├── registration_service.py           [B]
│   │   └── checkin_service.py / stats_service.py [C]
│   └── api/
│       ├── router.py                         [B] 汇总 6 个 router（骨架预置全部 include）+ /health
│       ├── auth.py                           [B]
│       ├── activities.py                     [A]
│       ├── registrations.py                  [B]
│       ├── checkins.py / stats.py            [C]
└── tests/
    ├── conftest.py                           [C] 测试库 campus_hub_test；每测试自动建表/清空；client、student_headers、admin_headers fixture
    ├── test_auth_service.py                  [B]
    ├── test_activity_service.py              [A]
    ├── test_registration_service.py          [B]
    └── test_checkin_service.py / test_stats_service.py [C]
```

说明：`api/router.py` 骨架阶段即写入 `auth_router / activities_router / registrations_router / checkins_router / stats_router` 五个 `include_router`，各模块只需在自己的 router 文件里挂路由，**不需要再改 `router.py`**。`models/__init__.py` 同理导入四个模型。

## 5. 公共文件唯一负责人总表

| 文件 | 负责人 | 其他人如何提出修改 |
|---|---|---|
| `docs/API.md` | B | 先改文档的 PR，B 审核并 @ 受影响负责人 |
| `docs/PRD.md` `ARCHITECTURE.md` `DATABASE.md` `GIT_WORKFLOW.md` `TASKS.md` `DEVELOPMENT.md`、`CLAUDE.md`、`README.md`、`.gitignore`、`.gitattributes`、`.github/pull_request_template.md` | A | PR 修改，A 审核 |
| `frontend/package.json`、`package-lock.json`、`vite.config.js`、`eslint.config.js`、`.prettierrc.json`、`.env.production`、`tests/unit/setup.js` | C | 在 PR 中说明并请 C 审核 |
| `frontend/src/api/request.js`、`stores/user.js`、`mock/index.js`、`mock/db.js`、`.env.development`、`.env.example` | B | PR + B 审核 |
| `frontend/src/main.js`、`App.vue`、`router/index.js`、`layouts/*`、`styles/*`、`constants/enums.js`、`components/common/*`、`views/error/*` | A | PR + A 审核 |
| `backend/requirements*.txt`、`.env.example`、`app/main.py`、`app/core/*`、`app/db/*`、`app/models/__init__.py`、`app/models/user.py`、`app/schemas/common.py`、`app/schemas/auth.py`、`app/services/auth_service.py`、`app/api/router.py`、`app/api/auth.py` | B | PR + B 审核 |
| `backend/ruff.toml`、`backend/tests/conftest.py`、`e2e/**` | C | PR + C 审核 |
| 各模块自有文件（见 §3.5、§4.2 标注） | 各自 | 需要他人改时由负责人改；紧急情况经同意后 PR 中注明 |

## 6. 配置与环境变量

后端 `.env`（不入库）见 DEVELOPMENT.md；前端只有 `VITE_USE_MOCK`、`VITE_API_BASE_URL` 两个变量。生产环境：前端构建产物为静态文件，`VITE_API_BASE_URL` 指向线上后端（如 `https://<api-host>/api/v1`），后端 `CORS_ORIGINS` 填前端域名。

## 7. 部署拓扑（平台由 C 在 D6 前按小组资源确定，结构不变）

```
静态托管（frontend/dist） ──HTTPS──▶ 后端 uvicorn（单进程即可） ──▶ 云 MySQL（campus_hub）
```

C 负责在 D6 完成部署并在 `docs/DEVELOPMENT.md` 追加“部署”一节；上线后执行一次 seed（仅首次）。
