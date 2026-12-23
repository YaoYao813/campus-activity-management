# 部分二汇报包：模块二 报名与认证

建议时长：6–8 分钟（含 2.5 分钟演示）。

## 1. 讲稿提纲

1. **模块边界（30 秒）**：模块二负责 `users`、`registrations` 两张表与认证、报名相关接口；对外通过活动详情的 `remaining_slots` 与活动详情页的 `RegistrationButton` 组件联动。
2. **认证实现（1 分钟）**：
   - 注册只开放学生角色，用户名 `^[a-zA-Z0-9_]{3,20}$`、密码 6–32 位、姓名 1–30 字；重复用户名 40901。
   - 密码只存 PBKDF2-SHA256 哈希（`pbkdf2_sha256$迭代次数$盐$哈希`），不存明文，响应不返回哈希。
   - 登录成功签发 JWT（HS256，payload 含 `sub / role / iat / exp`，有效期 10080 分钟）；用户不存在与密码错误统一返回 40102。
   - 前端 `stores/user.js` 只保存 `token` 与 `user`，token 持久化到 `localStorage`；路由守卫按 `requiresAuth / guest / roles` 控制访问，40101 时清空登录态并跳回 `/login?redirect=...`。
3. **统一请求层与 Mock（1 分钟）**：
   - `api/request.js` 负责 baseURL、Bearer 头、统一解包 `data`、失败转 `ApiError` 并用 `ElMessage.error` 统一提示一次。
   - `VITE_USE_MOCK=true` 时不发网络请求，走 `mock/index.js` 路由匹配 + 内存数据库 `mock/db.js`；成功/失败与真实接口走同一套解包逻辑。
4. **报名核心规则（演示 + 讲解 3 分钟）**：
   - 报名前提：学生角色、活动 `published`、未结束（`now >= end_time` 即结束）、无有效报名、有效报名数 < capacity。
   - 取消后重新报名**复用同一行记录**（唯一键 `(activity_id, user_id)`），更新 `registered_at` 与 `cancelled_at`。
   - 事务与锁：报名先锁 `activities` 行再查/写报名，同一活动的报名串行化，防止超卖；唯一键 `IntegrityError` 兜底转 40902。
   - 取消报名：本人校验、记录必须 `registered`、活动未结束、未签到（已签到返回 40909）；活动被管理员取消时仍允许学生取消。
5. **与模块一的联动**：详情页内嵌 `RegistrationButton :activity @changed="reload"`，报名/取消成功后 emit `changed`，父页面重新拉取详情刷新剩余名额。

## 2. 演示步骤清单

### 场景 A：注册与登录

| 步骤 | 操作 | 预期反馈 |
|---|---|---|
| 1 | 打开 `/register`，填写新用户名、姓名、两次密码并提交 | 提示“注册成功”，自动登录并进入活动列表 |
| 2 | 退出后，用新账号在 `/login` 输入错误密码 | 提示“用户名或密码错误”，停留在登录页 |
| 3 | 用正确密码登录 | 提示“登录成功”，进入 `/activities` |

### 场景 B：报名 → 取消 → 重新报名（`student3 / Student@123456`，种子数据中该生对“校园歌手大赛初赛”有一条已取消记录）

| 步骤 | 操作 | 预期反馈 |
|---|---|---|
| 1 | 登录 `student3`，在活动列表点击“校园歌手大赛初赛” | 详情页显示“已报名 2 / 上限 3，剩余名额 1”，按钮为“重新报名” |
| 2 | 点击“重新报名” | 提示“报名成功”，按钮区域变为“已报名”标签 + “取消报名”按钮，剩余名额变为 0 |
| 3 | 进入“我的报名” | 出现“校园歌手大赛初赛”记录，报名状态“已报名” |
| 4 | 点击该行“取消报名”，在确认框点击“确定取消” | 提示“已取消报名”，报名状态变为“已取消”，名额释放 |
| 5 | 点击“查看活动”回到详情，点击“重新报名” | 再次报名成功，按钮恢复“已报名 / 取消报名” |

### 场景 C：异常分支（任选 1–2 个）

| 操作 | 预期反馈 |
|---|---|
| 用 `student1` 打开“校园歌手大赛初赛” | 已报名且已签到，点击取消报名会提示“已签到，不可取消报名”（40909） |
| 另开学生把活动 2 名额报满后，再让一名未报名学生进入详情 | 按钮显示“名额已满”且禁用（40903） |
| 打开已结束的“秋季篮球联赛” | 按钮显示“活动已结束”且禁用（40904） |
| 打开已取消的“电影放映夜” | 按钮显示“活动已取消”且禁用（40907） |

## 3. 关键实现与代码位置

- 认证：`backend/app/services/auth_service.py`、`backend/app/core/security.py`、`backend/app/api/auth.py`、`backend/app/schemas/auth.py`。
- 报名：`backend/app/services/registration_service.py`、`backend/app/api/registrations.py`。
- 核心基础设施：`backend/app/core/`（config、constants、time、exceptions、response、deps）、`backend/app/db/`（base、session、seed）、`backend/app/models/{user,registration}.py`。
- 前端：`frontend/src/api/request.js`、`frontend/src/stores/user.js`、`frontend/src/router/index.js`、`frontend/src/views/auth/*.vue`、`frontend/src/views/registration/MyRegistrationsView.vue`、`frontend/src/components/registration/RegistrationButton.vue`。
- Mock 底座：`frontend/src/mock/index.js`、`mock/db.js`、`mock/auth.js`、`mock/registration.js`。

## 4. 预判问答

| 问题 | 回答要点 |
|---|---|
| 为什么用 PBKDF2 而不是明文/MD5？ | 慢哈希加随机盐，抗彩虹表和暴力破解；数据库只存 `pbkdf2_sha256$...`，响应永远不返回哈希。 |
| 为什么登录失败不区分用户不存在和密码错误？ | 防止用户名枚举，统一返回 40102。 |
| JWT 里为什么存 `role` 还要查数据库？ | 鉴权依赖解析 token 后按 `sub` 查用户，确保用户被删除/变化后仍以数据库为准；`role` 用于辅助校验。 |
| 报名如何防止两人抢最后一个名额？ | 报名事务先 `SELECT ... FOR UPDATE` 锁住活动行，所有报名者串行进入计数判断；加唯一约束兜底，SQLite 测试验证串行逻辑，MySQL 发版由行锁保证。 |
| 为什么取消后重新报名不新增一行？ | 唯一键 `(activity_id, user_id)` 保证一人一活动只有一行；复用记录保留首次创建时间，更新 `registered_at` 并清空 `cancelled_at`。 |
| 为什么取消报名先查签到？ | 已签到不可取消，保证不变量 `checked_in_count ≤ registered_count`，也避免“已签到但报名已取消”的脏数据。 |
| 活动被取消后学生还能取消自己的报名吗？ | 可以；PRD §5.10 明确允许，后端取消逻辑不检查活动状态，只检查是否结束、是否已签到。 |
| 请求层的错误提示为什么不会再弹第二次？ | `ApiError` 统一在一处 `ElMessage.error` 提示，页面 catch 只负责收尾，不再重复弹窗。 |
| Mock 和真实后端如何保持一致？ | 两边种子数据、状态机、错误码按 API.md / DATABASE.md 逐条实现，Mock 处理器和 service 各有单元测试覆盖同一批规则。 |

## 5. 异常触发演示表

| 操作 | 错误码 | 提示文案 |
|---|---|---|
| 重复报名 | 40902 | 已报名该活动，请勿重复报名 |
| 名额已满 | 40903 | 报名名额已满 |
| 活动已结束时报名/取消 | 40904 | 活动已结束 |
| 对草稿/已取消活动报名 | 40907 | 活动尚未发布/已取消，无法报名 |
| 取消已签到的报名 | 40909 | 已签到，不可取消报名 |
| 取消已取消的报名 | 40907 | 该报名已取消，无需重复操作 |
| 取消他人报名 | 40301 | 无权限执行该操作 |
| 注册已存在用户名 | 40901 | 用户名已存在 |
| 未登录/Token 过期 | 40101 | 未登录或登录已过期，清登录态并跳登录页 |

## 6. 证据位置

- 后端单测：`backend/tests/test_auth_service.py`、`test_registration_service.py`。
- 前端单测：`frontend/tests/unit/registration/mock.spec.js`、`RegistrationButton.spec.js`。
- 端到端：`e2e/tests/registration-flow.spec.js`（真实后端 + 种子数据）。
- 执行结果：`docs/evidence/`。
