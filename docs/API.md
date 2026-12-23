# CampusHub API 接口文档（v1）

维护人：B。本文件是前后端唯一接口契约；任何字段、路径、错误码、业务规则变更必须先改本文件并通过 PR（B 审核，@ 受影响模块负责人）。

## 1. 通用约定

- 基础路径：`/api/v1`。本地开发：前端 `VITE_API_BASE_URL=/api/v1`，Vite 代理 `/api` → `http://127.0.0.1:8000`。Swagger：`http://127.0.0.1:8000/docs`。
- 请求体与响应体均为 `application/json; charset=utf-8`。
- 鉴权：除 `POST /auth/register`、`POST /auth/login`、`GET /health` 外均需请求头 `Authorization: Bearer <token>`。
- 时间格式：字符串 `YYYY-MM-DD HH:mm:ss`，北京时间，无时区后缀。
- ID：正整数（路径参数、外键均为 int）。布尔：`true/false`。可空字段返回 `null`，不省略字段。
- 分页参数：`page`（默认 1，≥1）、`page_size`（默认 10，1–50）；非法值返回 40001。分页响应 `data` 固定为 `{ "items": [...], "total": 0, "page": 1, "page_size": 10 }`。
- 字符串入参：后端先 `strip()` 再校验长度；`keyword` 为去空格后的子串模糊匹配（`LIKE %kw%`，kw 中的 `%`、`_` 按字面匹配）。

### 1.1 统一响应结构

成功（HTTP 200）：

```json
{ "code": 0, "message": "success", "data": { } }
```

失败（HTTP 为对应的 4xx/5xx）：`data` 恒为 `null`。

```json
{ "code": 40903, "message": "报名名额已满", "data": null }
```

说明：成功统一 HTTP 200（不区分 201/204）；`data` 为空的成功响应返回 `"data": null`（如删除、取消报名）。

### 1.2 错误码表

| code | HTTP | message（默认文案） | 触发场景 |
|---|---|---|---|
| 0 | 200 | success | 成功 |
| 40001 | 400 | 参数校验失败 | 字段缺失/类型错误/格式错误；业务参数不合法（`end_time <= start_time`、容量超范围、已发布活动改 `start_time` 等），具体原因写在 `message` 中 |
| 40101 | 401 | 未登录或登录已过期 | 缺少、无效、过期的 Token |
| 40102 | 401 | 用户名或密码错误 | 登录失败（不区分用户不存在与密码错误） |
| 40301 | 403 | 无权限执行该操作 | 角色不符；操作他人报名记录 |
| 40401 | 404 | 资源不存在 | 活动/报名记录不存在；学生访问草稿活动；接口路径不存在 |
| 40501 | 405 | 请求方法不允许 | — |
| 40901 | 409 | 用户名已存在 | 注册 |
| 40902 | 409 | 已报名该活动，请勿重复报名 | 重复报名 |
| 40903 | 409 | 报名名额已满 | 有效报名数 ≥ capacity |
| 40904 | 409 | 活动已结束 | 已过 `end_time` 后报名 / 取消报名 / 签到 |
| 40905 | 409 | 已签到，请勿重复签到 | 重复签到 |
| 40906 | 409 | 无有效报名记录，无法签到 | 报名记录状态为 `cancelled` |
| 40907 | 409 | 活动当前状态不允许该操作 | 状态机不允许（发布非草稿、取消已取消/已结束、编辑已取消/已结束、删除非草稿、对非 `published` 活动报名或签到、取消已取消的报名），`message` 可附具体说明 |
| 40908 | 409 | 人数上限不能小于当前已报名人数 | 编辑已发布活动 |
| 40909 | 409 | 已签到，不可取消报名 | 取消报名 |
| 40910 | 409 | 该活动存在报名记录，不可删除 | 防御性校验（正常流程不可达，外键 RESTRICT 兜底） |
| 50001 | 500 | 服务器内部错误 | 未捕获异常 |

> 业务校验错误统一使用上表 code；FastAPI 校验错误（422）由全局处理器转换为 `40001 / HTTP 400`。

### 1.3 数据对象

**User**

```json
{ "id": 2, "username": "student1", "real_name": "张三", "role": "student", "created_at": "2026-12-20 09:00:00" }
```

**AuthData**

```json
{ "token": "<JWT>", "token_type": "Bearer", "user": { "id": 2, "username": "student1", "real_name": "张三", "role": "student", "created_at": "2026-12-20 09:00:00" } }
```

**ActivityListItem**

```json
{
  "id": 2, "title": "校园歌手大赛初赛", "location": "大学生活动中心 201",
  "start_time": "2026-12-24 14:00:00", "end_time": "2026-12-24 17:00:00",
  "capacity": 3, "registered_count": 2, "remaining_slots": 1,
  "status": "published", "is_ended": false, "created_at": "2026-12-20 10:00:00"
}
```

- `registered_count`：`registrations.status='registered'` 的行数；`remaining_slots = max(capacity - registered_count, 0)`；`is_ended = now > end_time`。

**ActivityDetail** = ActivityListItem 的全部字段 + `description`（string 或 null）+ `updated_at`。

**Registration**（当前用户对某活动的报名记录）

```json
{ "id": 1, "activity_id": 2, "user_id": 2, "status": "registered",
  "registered_at": "2026-12-21 08:30:00", "cancelled_at": null,
  "created_at": "2026-12-21 08:30:00", "updated_at": "2026-12-21 08:30:00" }
```

**MyRegistrationItem**（`GET /registrations/mine` 列表项）

```json
{ "id": 1, "status": "registered", "registered_at": "2026-12-21 08:30:00", "cancelled_at": null,
  "activity": { "id": 2, "title": "校园歌手大赛初赛", "location": "大学生活动中心 201",
    "start_time": "2026-12-24 14:00:00", "end_time": "2026-12-24 17:00:00",
    "status": "published", "is_ended": false } }
```

**RosterItem**（管理员报名名单项）

```json
{ "registration_id": 1, "user_id": 2, "username": "student1", "real_name": "张三",
  "registered_at": "2026-12-21 08:30:00", "checked_in": true, "checkin_time": "2026-12-24 14:05:12" }
```

**Checkin**

```json
{ "id": 1, "registration_id": 1, "activity_id": 2, "user_id": 2, "operator_id": 1,
  "checkin_time": "2026-12-24 14:05:12", "created_at": "2026-12-24 14:05:12" }
```

**ActivityStats**

```json
{ "activity_id": 2, "title": "校园歌手大赛初赛", "status": "published", "capacity": 3,
  "registered_count": 2, "cancelled_count": 1, "checked_in_count": 1,
  "not_checked_in_count": 1, "checkin_rate": 50.0 }
```

**OverviewStats**

```json
{ "activity_total": 4, "draft_count": 1, "published_count": 2, "cancelled_count": 1,
  "registration_total": 3, "checkin_total": 2, "overall_checkin_rate": 66.67,
  "top_activities": [
    { "activity_id": 2, "title": "校园歌手大赛初赛", "status": "published", "capacity": 3,
      "registered_count": 2, "checked_in_count": 1, "checkin_rate": 50.0 }
  ] }
```

## 2. 接口总览

| # | 方法 | 路径 | 权限 | 负责人 | 说明 |
|---|---|---|---|---|---|
| 0 | GET | `/health` | 公开 | B | 健康检查 |
| 1 | POST | `/auth/register` | 公开 | B | 学生注册 |
| 2 | POST | `/auth/login` | 公开 | B | 登录 |
| 3 | GET | `/auth/me` | 登录 | B | 当前用户信息 |
| 4 | GET | `/activities` | 登录 | A | 活动列表（分页） |
| 5 | GET | `/activities/{activity_id}` | 登录 | A | 活动详情 |
| 6 | POST | `/activities` | 管理员 | A | 创建活动（草稿） |
| 7 | PUT | `/activities/{activity_id}` | 管理员 | A | 编辑活动（全量） |
| 8 | DELETE | `/activities/{activity_id}` | 管理员 | A | 删除草稿活动 |
| 9 | POST | `/activities/{activity_id}/publish` | 管理员 | A | 发布活动 |
| 10 | POST | `/activities/{activity_id}/cancel` | 管理员 | A | 取消活动 |
| 11 | POST | `/activities/{activity_id}/registrations` | 学生 | B | 报名 |
| 12 | GET | `/activities/{activity_id}/registrations/me` | 学生 | B | 我对该活动的报名记录 |
| 13 | GET | `/activities/{activity_id}/registrations` | 管理员 | C | 活动报名名单（含签到状态） |
| 14 | GET | `/registrations/mine` | 学生 | B | 我的报名记录（分页） |
| 15 | DELETE | `/registrations/{registration_id}` | 学生（本人） | B | 取消报名 |
| 16 | POST | `/checkins` | 管理员 | C | 执行签到 |
| 17 | GET | `/stats/activities/{activity_id}` | 管理员 | C | 单活动统计 |
| 18 | GET | `/stats/overview` | 管理员 | C | 总览统计 |

> 路由实现注意：所有路径前缀为 `/api/v1`。静态路径（如 `/registrations/mine`）必须在动态路径（如 `/registrations/{registration_id}`）之前注册；`/activities/{activity_id}/registrations` 的 `POST`（#11，B）与 `GET`（#13，C）方法不同、互不冲突。

## 3. 接口详情

### #0 GET `/health`（B）
- 权限：公开。逻辑：执行 `SELECT 1`。
- 成功 `data`：`{ "status": "ok", "database": "ok" }`；数据库不可用返回 50001。

### #1 POST `/auth/register`（B）
- 权限：公开。请求体：

| 字段 | 类型 | 必填 | 规则 |
|---|---|---|---|
| username | string | 是 | `^[a-zA-Z0-9_]{3,20}$` |
| password | string | 是 | 长度 6–32，任意字符（不 strip） |
| real_name | string | 是 | strip 后 1–30 字符 |

- 规则：角色固定为 `student`（请求体不接收 `role`，多余字段忽略）；用户名已存在 → 40901（并发由 `uk_users_username` 兜底，捕获 `IntegrityError` → 40901）。密码 PBKDF2 哈希后入库。
- 成功 `data`：AuthData（注册即登录）。错误：40001、40901。

### #2 POST `/auth/login`（B）
- 权限：公开。请求体：`{ "username": string, "password": string }`（均必填）。
- 规则：用户不存在或密码错误均返回 40102。成功签发 JWT：payload `{ "sub": "<user_id 字符串>", "role": "...", "iat": ..., "exp": ... }`，有效期 `TOKEN_EXPIRE_MINUTES`。
- 成功 `data`：AuthData。错误：40001、40102。

### #3 GET `/auth/me`（B）
- 权限：登录。成功 `data`：User。错误：40101。

### #4 GET `/activities`（A）
- 权限：登录（学生、管理员）。Query：

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| page / page_size | int | 否 | 分页，见通用约定 |
| keyword | string | 否 | 标题模糊匹配，≤ 50 字符 |
| status | string | 否 | `draft` / `published` / `cancelled` |

- 规则：学生可见范围强制为 `status IN ('published','cancelled')`；学生传 `status=draft` → 40001；管理员不传则返回全部状态。排序 `created_at DESC, id DESC`。
- 成功 `data`：分页结构，`items` 为 ActivityListItem。错误：40001、40101。

### #5 GET `/activities/{activity_id}`（A）
- 权限：登录。规则：不存在 → 40401；学生访问 `draft` → 40401（不暴露草稿存在性）。
- 成功 `data`：ActivityDetail。错误：40001（id 非整数）、40101、40401。

### #6 POST `/activities`（A）
- 权限：管理员。请求体（`ActivityUpsert`）：

| 字段 | 类型 | 必填 | 规则 |
|---|---|---|---|
| title | string | 是 | strip 后 1–100 字符 |
| description | string \| null | 否 | strip 后 ≤ 5000 字符；空串按 null 存 |
| location | string | 是 | strip 后 1–200 字符 |
| start_time | string | 是 | `YYYY-MM-DD HH:mm:ss`，必须晚于当前时间 |
| end_time | string | 是 | 同上，必须晚于 `start_time` |
| capacity | int | 是 | 1–100000 |

- 规则：始终创建为 `draft`；`created_by = 当前用户`。时间格式错误统一 40001。
- 成功 `data`：ActivityDetail。错误：40001、40101、40301。

### #7 PUT `/activities/{activity_id}`（A）
- 权限：管理员。请求体同 #6（全量替换，未传的可选字段按 null 处理）。
- 规则：不存在 → 40401；`status='cancelled'` 或 `is_ended` → 40907；`end_time > start_time` 否则 40001；若当前为 `draft`：新的 `start_time` 必须晚于当前时间（40001）；若当前为 `published`：`start_time` 必须与库中原值一致（否则 40001“已发布活动不可修改开始时间”）、新 `end_time` 必须晚于当前时间（否则 40001）、`capacity ≥ registered_count`（否则 40908）。
- 成功 `data`：ActivityDetail。错误：40001、40101、40301、40401、40907、40908。

### #8 DELETE `/activities/{activity_id}`（A）
- 权限：管理员。规则：不存在 → 40401；`status != 'draft'` → 40907；存在报名记录（防御性）→ 40910。
- 成功 `data`：null。错误：40101、40301、40401、40907、40910。

### #9 POST `/activities/{activity_id}/publish`（A）
- 权限：管理员。无请求体。规则：不存在 → 40401；`status != 'draft'` → 40907；`start_time <= now` → 40907（message：“活动开始时间必须晚于当前时间，无法发布”）。成功后 `status='published'`、`updated_at=now`。
- 成功 `data`：更新后的 ActivityDetail。错误：40101、40301、40401、40907。

### #10 POST `/activities/{activity_id}/cancel`（A）
- 权限：管理员。无请求体。规则：不存在 → 40401；`status` 为 `cancelled` 或 `is_ended` → 40907。成功后 `status='cancelled'`、`updated_at=now`；已有报名记录不修改。
- 成功 `data`：更新后的 ActivityDetail。错误：40101、40301、40401、40907。

### #11 POST `/activities/{activity_id}/registrations`（B）
- 权限：学生。无请求体。规则（事务）：
  1. 活动不存在 → 40401；
  2. `status != 'published'` → 40907（message 区分：活动尚未发布 / 活动已取消）；
  3. `now >= end_time` → 40904；
  4. 本人已有 `registered` 记录 → 40902；
  5. 有效报名数 ≥ `capacity` → 40903；
  6. 本人有 `cancelled` 记录 → 恢复该记录（`status='registered'`、`registered_at=now`、`cancelled_at=null`）；否则新增记录。
  加锁与兜底见 DATABASE.md §5.1。
- 成功 `data`：Registration。错误：40101、40301、40401、40902、40903、40904、40907。

### #12 GET `/activities/{activity_id}/registrations/me`（B）
- 权限：学生。规则：活动不存在或为 `draft` → 40401；无记录返回 `data: null`；已取消返回该记录（`status='cancelled'`）。
- 成功 `data`：Registration 或 null。错误：40101、40301、40401。

### #13 GET `/activities/{activity_id}/registrations`（C）
- 权限：管理员。Query：`page`、`page_size`、`keyword`（匹配 `username` 或 `real_name` 子串，≤ 50 字符）、`checkin_status`（`all`（默认）/ `checked_in` / `not_checked_in`）。
- 规则：活动不存在 → 40401；只返回 `registrations.status='registered'` 的记录（已取消不出现）；`checked_in = EXISTS(checkins)`；排序 `registrations.id ASC`。草稿活动返回空列表（不报错）。
- 成功 `data`：分页结构，`items` 为 RosterItem。错误：40001、40101、40301、40401。

### #14 GET `/registrations/mine`（B）
- 权限：学生。Query：`page`、`page_size`、`status`（可选 `registered` / `cancelled`）。
- 规则：仅本人记录；内嵌活动摘要（包含已取消的活动）；排序 `registrations.id DESC`。
- 成功 `data`：分页结构，`items` 为 MyRegistrationItem。错误：40001、40101、40301。

### #15 DELETE `/registrations/{registration_id}`（B）
- 权限：学生（本人）。规则（事务）：
  1. 记录不存在 → 40401；
  2. 非本人 → 40301；
  3. `status != 'registered'` → 40907（message：“该报名已取消，无需重复操作”）；
  4. 所属活动 `now >= end_time` → 40904；
  5. 已存在签到记录 → 40909；
  6. 更新 `status='cancelled'`、`cancelled_at=now`、`updated_at=now`（`registered_at` 保留）。所属活动被管理员取消时仍允许取消。
- 成功 `data`：null。错误：40101、40301、40401、40904、40907、40909。

### #16 POST `/checkins`（C）
- 权限：管理员。请求体：`{ "registration_id": int（必填） }`。
- 规则（事务，先锁活动行再锁报名行）：
  1. 报名记录不存在 → 40401；
  2. 报名 `status != 'registered'` → 40906；
  3. 所属活动 `status != 'published'` → 40907；
  4. `now >= end_time` → 40904；
  5. 已存在该报名的签到 → 40905（并发由 `uk_checkins_registration` 兜底 → 40905）；
  6. 插入签到：`operator_id = 当前管理员`、`checkin_time = created_at = now`。
- 成功 `data`：Checkin。错误：40001、40101、40301、40401、40904、40905、40906、40907。

### #17 GET `/stats/activities/{activity_id}`（C）
- 权限：管理员。规则：活动不存在 → 40401；口径见 PRD §5.12 与 DATABASE.md §6；包含草稿/已取消/已结束活动（均可统计）。
- 成功 `data`：ActivityStats。错误：40101、40301、40401。

### #18 GET `/stats/overview`（C）
- 权限：管理员。无参数。口径见 PRD §5.12 与 DATABASE.md §6。
- 成功 `data`：OverviewStats。错误：40101、40301。

## 4. 前端调用对照（防止重复实现）

| 前端函数（文件） | 负责人 | 对应接口 |
|---|---|---|
| `register(data)` / `login(data)` / `fetchMe()`（`api/auth.js`） | B | #1 / #2 / #3 |
| `listActivities(params)` / `getActivity(id)` / `createActivity(data)` / `updateActivity(id, data)` / `deleteActivity(id)` / `publishActivity(id)` / `cancelActivity(id)`（`api/activity.js`） | A | #4–#10 |
| `registerActivity(activityId)` / `getMyRegistration(activityId)` / `listMyRegistrations(params)` / `cancelRegistration(registrationId)`（`api/registration.js`） | B | #11 / #12 / #14 / #15 |
| `listRoster(activityId, params)`（`api/checkin.js`） | C | #13 |
| `createCheckin(registrationId)`（`api/checkin.js`） | C | #16 |
| `getActivityStats(activityId)` / `getOverviewStats()`（`api/stats.js`） | C | #17 / #18 |

所有函数成功时 resolve 解包后的 `data`；失败时 reject `ApiError { code, message }`（`api/request.js` 导出 `class ApiError`）。
