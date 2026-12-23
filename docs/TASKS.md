# CampusHub 任务清单与交付标准

排期基准：七天开发周期（D1–D7）。每个任务完成后在 PR 中引用任务编号；状态以 GitHub PR 为准，不在本文件打勾（避免多人编辑冲突）。

## 1. 日程总览

| 日期 | 目标 | 关键结果 |
|---|---|---|
| D1 | 仓库就绪、骨架合并、环境可用 | 三个骨架 PR 合入 develop；统一测试库确定；每人本地能启动前后端与跑测试 |
| D2 | 后端各模块接口完成 + 前端搭页面 | 活动接口（A）、认证+报名接口（B）、签到+统计接口（C）在 Swagger 可调通；前端 Mock 页面开工 |
| D3 | 前端页面在 Mock 模式走通 + 后端单测 | 每人负责的页面对 API.md 全部可用；本模块后端单测通过 |
| D4 | 联调（切换真实后端 + 统一测试库） | `VITE_USE_MOCK=false` 下两条核心流程走通；契约差异清零；问题记入 GitHub Issues |
| D5 | **功能冻结**、全量测试与规范检查 | lint/format/unit/E2E 全绿并保存输出；之后只接受 fix/test/docs |
| D6 | 部署上线、回归、整理证据 | 在线地址可访问并跑通两条流程；测试与检查记录归档 |
| D7 | 缓冲、答辩准备、发布 | `develop → main` PR 合并、打标签 `v1.0.0`、全员线上验收、录屏 |

## 2. 通用交付标准（DoD，每个任务都适用）

1. 代码与 `docs/API.md`、`docs/DATABASE.md`、`CLAUDE.md` 一致；接口或表结构有变化时，同一 PR 已更新对应文档。
2. 前端改动：`npm run lint`、`npm run format:check` 通过；后端改动：`ruff check .`、`ruff format --check .` 通过。
3. 新增业务逻辑有单元测试覆盖（正常路径 + 边界/异常路径），对应测试命令通过。
4. 功能已在 Mock 模式（前端）或本地后端 + MySQL（后端）自测通过，PR 描述写明自测方式与截图。
5. PR 关联任务编号，经至少 1 人 Approve 后由作者以 merge commit 合入 `develop`。
6. 未修改他人负责的文件；确需修改时已获负责人同意并在 PR 说明。
7. 无敏感信息、无调试输出残留（`console.log`、`print`）。

## 3. 跨模块工程任务

| 编号 | 任务 | 负责人 | 时间 | 产出与验收 |
|---|---|---|---|---|
| X-01 | 仓库初始化：创建/确认 GitHub 仓库、邀请成员、初始文档推送、`develop` 分支、分支保护、PR 模板、`.gitignore`、`.gitattributes` | A | D1 | 文档与规范在 `main`；`develop` 存在；B、C 可 clone 并推送功能分支 |
| X-02 | 项目骨架：前端骨架（A-01）、后端骨架与请求层（B-01/B-03）、工程化配置（C-01）三个 PR 合入 `develop` | A/B/C | D1 | 新 clone 后按 DEVELOPMENT.md 可启动前后端；所有路由可访问占位页；Mock 登录可用；lint/test 命令可运行 |
| X-03 | 真实后端联调：统一测试库就绪（B-08）；全员切换 `VITE_USE_MOCK=false`；按模块修复接口/字段不一致；所有偏差先改 API.md | 全员 | D4 | 两条核心流程真实环境可演示；PR 中列出联调发现的问题及修复 |
| X-04 | 功能冻结与全量回归：lint/format/unit/e2e 全量执行并保存输出（X-03 后只修 bug） | C 汇总，全员 | D5 | `docs/evidence/`（或组内约定位置）保存命令与结果截图；全绿 |
| X-05 | 发布：`develop → main` PR、tag `v1.0.0`、线上验收、演示账号与演示数据确认 | 全员（A 发起） | D7 | `main` 与线上一致；PRD §8 四项验收通过 |

## 4. A 的任务（活动管理 + 公共 UI 与全局布局）

文件边界：前端 `src/main.js`、`App.vue`、`router/`、`layouts/`、`styles/`、`constants/`、`components/common/`、`components/activity/`、`api/activity.js`、`mock/activity.js`、`views/error/`、`views/activity/**`；后端 `models/activity.py`、`schemas/activity.py`、`services/activity_service.py`、`api/activities.py`、`tests/test_activity_service.py`；文档 `docs/*`（除 API.md）、`CLAUDE.md`、`README.md`。骨架阶段额外创建 `frontend/index.html` 与全部占位视图（之后归各负责人）。

| 编号 | 任务 | 依赖 | 时间 | 产出与验收 |
|---|---|---|---|---|
| A-01 | 前端骨架与公共布局：`main.js`（Element Plus、Pinia、Router）、`App.vue`、`router/index.js`（ARCHITECTURE §3.1 全部路由 + 守卫）、`layouts/MainLayout.vue`（角色菜单、退出）、`styles/`、`constants/enums.js`、`components/common/{PageHeader,StatusTag,EmptyState}.vue`、`views/error/*`、全部视图占位文件 | X-01；与 B-03 约定 `useUserStore` 的 state/actions 名 | D1 | `npm run dev` 后未登录访问受保护页跳 `/login`；登录学生/管理员分别看到对应菜单；访问无权路由跳 `/403`；未知路径显示 404 |
| A-02 | 活动模型与 Schema：`models/activity.py`、`schemas/activity.py`（`ActivityUpsert` 字段校验、时间格式校验） | X-02（B-01 骨架） | D2 | `python -m app.db.seed` 后 `activities` 表结构与 DATABASE.md §3.2 一致（字段、约束、索引） |
| A-03 | 活动业务逻辑：`activity_service.py` 实现列表、详情、创建、编辑、删除、发布、取消；`registered_count` 实时计数；全部规则按 PRD §5.3–5.7 | A-02 | D2 | 每条规则对应抛出 `AppError`（API.md 错误码）；发布/取消返回更新后的实体 |
| A-04 | 活动路由：`api/activities.py` #4–#10，角色依赖 `require_admin`/登录；全量 PUT | A-03 | D2 | Swagger 中 7 个接口手工测通正常与错误场景（403、404、40904/07/08 等） |
| A-05 | 前端活动 API 与 Mock：`api/activity.js`、`mock/activity.js`（读写 `mock/db.js`，复刻全部规则与错误码） | A-01；B-03（mock/index.js 约定） | D2–D3 | Mock 下列表筛选/分页、创建→发布→编辑→取消→删除流程可用 |
| A-06 | 活动列表与详情页：`ActivityListView.vue`（关键词/状态筛选、分页、卡片或表格、状态标签、名额显示、空态）、`ActivityDetailView.vue`（详情、名额、状态；学生端渲染 `RegistrationButton :activity @changed="reload"`；管理员端按状态显示 编辑/发布/取消/删除/报名与签到/查看统计 入口） | A-05；B-05 的组件契约（ARCHITECTURE §3.4） | D3 | Mock 下学生可见非草稿活动、管理员可见全部；详情页按钮按状态正确显隐；Loading/错误提示正常 |
| A-07 | 管理端活动页面：`ActivityManageView.vue`（表格、筛选、分页、行操作：编辑/发布/取消/删除/报名与签到/统计，带确认与结果刷新）、`ActivityFormView.vue`（新建/编辑共用，时间用 `el-date-picker type="datetime" value-format="YYYY-MM-DD HH:mm:ss"`，前端校验与后端规则一致，已发布活动禁用开始时间） | A-05 | D3 | Mock 下完整完成“新建→发布→编辑→取消→删除草稿”；表单错误提示与后端 40001 文案一致 |
| A-08 | 活动测试：`tests/test_activity_service.py`（创建校验、发布/取消状态机、编辑规则含已发布不可改开始时间与 40908、删除限制、`registered_count/remaining_slots/is_ended`）；`frontend/tests/unit/activity/*.spec.js`（`getActivityDisplayStatus` 与 `StatusTag` 映射） | A-03、C-01 | D4 | `pytest` 与 `npm run test:unit` 通过 |
| A-09 | 文档维护：本套文档与 `CLAUDE.md`、`README.md`、PR 模板的持续维护 | — | 全程 | 文档与实际实现一致；D7 更新 README 的在线地址与演示账号 |

## 5. B 的任务（报名管理 + Axios 统一请求层与 API 文档）

文件边界：后端 `requirements*.txt`、`.env.example`、`main.py`、`core/*`、`db/*`、`models/user.py`、`models/__init__.py`、`models/registration.py`、`schemas/common.py`、`schemas/auth.py`、`schemas/registration.py`、`services/auth_service.py`、`services/registration_service.py`、`api/router.py`、`api/auth.py`、`api/registrations.py`、`tests/test_auth_service.py`、`tests/test_registration_service.py`；前端 `api/request.js`、`api/auth.js`、`api/registration.js`、`stores/user.js`、`mock/index.js`、`mock/db.js`、`mock/auth.js`、`mock/registration.js`、`components/registration/`、`views/auth/`、`views/registration/`、`.env.development`、`.env.example`；文档 `docs/API.md`。骨架阶段额外创建 A/C 负责的后端文件占位（空 router、空 model 等）。

| 编号 | 任务 | 依赖 | 时间 | 产出与验收 |
|---|---|---|---|---|
| B-01 | 后端骨架与公共核心：`main.py`、`core/*`（配置、常量与错误码、`now()`、PBKDF2、JWT、`AppError` 与全局处理器、`success`、鉴权依赖）、`db/{base,session}.py`、`models/user.py`、`models/__init__.py`、`schemas/common.py`、`api/router.py`（预置 5 个 router + `/health`）、各模块空占位文件 | X-01 | D1 | `uvicorn` 启动；`/docs` 与 `/health` 正常；未捕获异常返回 50001 且不泄露堆栈；A、C 可在此骨架上开始编码 |
| B-02 | 认证模块与种子：`security.py` 落地、`auth_service.py`、`api/auth.py` #1–#3、`schemas/auth.py`、`db/seed.py`（数据见 DATABASE.md §7，相对时间） | B-01 | D1–D2 | 注册→登录→`/auth/me` 通过；重复用户名 40901；密码错误 40102；学生访问管理员接口 40301；seed 可重复执行 |
| B-03 | 前端请求层与登录注册：`api/request.js`（baseURL、Bearer、统一解包、`ApiError`、统一错误提示、401 跳转、Mock 分流）、`stores/user.js`（localStorage 持久化 token、`fetchMe`、`logout`）、`api/auth.js`、`mock/index.js`、`mock/db.js`（与 seed 对齐，含全部四张表的内存数据）、`mock/auth.js`、`LoginView.vue`、`RegisterView.vue`（表单校验与后端一致） | A-01 路由骨架 | D1–D2 | Mock 模式下注册/登录/刷新保持/退出/401 回登录页全部正常；登录后按角色跳转或回跳 `redirect`；真实后端模式下同样通过 |
| B-04 | 报名后端：`models/registration.py`、`schemas/registration.py`、`registration_service.py`（DATABASE.md §5.1/5.2 事务与加锁、取消后重新报名、40902/40903/40904/40907/40909、`IntegrityError` 兜底）、`api/registrations.py` #11、#12、#14、#15 | B-01、B-02；A-02 的表结构（契约） | D2–D3 | Swagger 测通报名/我的报名/取消/重新报名；两名学生并发报最后一个名额仅一人成功；重复报名 40902 |
| B-05 | 报名前端：`api/registration.js`、`mock/registration.js`（规则复刻）、`RegistrationButton.vue`（契约见 ARCHITECTURE §3.4；全部状态：可报名/已报名+取消/已取消+重新报名/名额已满/已结束/活动已取消；二次确认；成功后 emit `changed`）、`MyRegistrationsView.vue`（分页、状态筛选、活动信息、状态标签、取消报名确认、空态、“查看活动”链接；操作后刷新） | B-03、B-04 的契约 | D3 | Mock 下完成“报名→已报名→我的报名→取消→重新报名→名额满时禁用”全流程；与 A 的详情页联动（`changed` 后名额刷新） |
| B-06 | 报名与认证测试：`test_registration_service.py`（重复报名、满员、取消后重新报名、已签到不可取消、已结束不可报名/取消/重新报名、非本人取消 40301、并发不超卖、不变量 `checked_in_count ≤ registered_count`）；`test_auth_service.py`（哈希/校验、注册重复、登录失败）；`tests/unit/registration/*.spec.js`（Mock 报名处理器规则或 `RegistrationButton` 状态渲染关键用例） | B-02、B-04、B-05、C-01 | D4 | `pytest`、`npm run test:unit` 通过 |
| B-07 | `docs/API.md` 维护：任何接口变更先改文档，PR 中 @ 受影响模块负责人；D4 联调期间汇总偏差并更新 | — | 全程 | 文档与实现逐字段一致；每条变更在 PR 中可追溯 |
| B-08 | 统一测试库与种子管理：协助确定云 MySQL；初始化库与账号；在 D4 联调前、E2E 前、部署首次执行 seed；保持 `mock/db.js` 与 `seed.py` 一致 | X-01；云 MySQL 就绪 | D4 及按需 | 三人 `.env` 可连同一测试库；联调前数据为基线种子状态 |

## 6. C 的任务（签到统计 + 自动化测试与部署）

文件边界：前端 `package.json`、`package-lock.json`、`vite.config.js`、`eslint.config.js`、`.prettierrc.json`、`.env.production`、`tests/unit/setup.js`、`tests/unit/checkin/`、`tests/unit/stats/`、`api/checkin.js`、`api/stats.js`、`mock/checkin.js`、`mock/stats.js`、`components/checkin/`、`views/checkin/`、`views/stats/`；后端 `ruff.toml`、`models/checkin.py`、`schemas/checkin.py`、`schemas/stats.py`、`services/checkin_service.py`、`services/stats_service.py`、`api/checkins.py`、`api/stats.py`、`tests/conftest.py`、`tests/test_checkin_service.py`、`tests/test_stats_service.py`；`e2e/**`；部署配置。

| 编号 | 任务 | 依赖 | 时间 | 产出与验收 |
|---|---|---|---|---|
| C-01 | 工程化与测试设施：`eslint.config.js`、`.prettierrc.json`、`ruff.toml`、`vite.config.js`（代理 + Vitest jsdom 配置）、`package.json` 脚本（`dev/build/preview/lint/lint:fix/format/format:check/test:unit/test:unit:watch`）、`tests/unit/setup.js`、`backend/tests/conftest.py`（读取 `TEST_DATABASE_URL`、每测试建表/清空、`client`、`student_headers`、`admin_headers`、`make_activity` 等工厂 fixture） | X-01；A 初始化 `package.json` 后移交 | D1 | `npm run lint`、`ruff check .` 在骨架上即通过；A、B 的 pytest 用例可运行；`conftest.py` 在 D1 内提交，避免阻塞 A/B 写测试 |
| C-02 | 签到后端：`models/checkin.py`、`schemas/checkin.py`、`checkin_service.py`（锁顺序 先 activity 后 registration；40904/05/06/07、`IntegrityError` 兜底）、`api/checkins.py` #16 | B-01；B-04 的 `registrations` 模型（契约） | D2 | Swagger 测通；对已取消报名签到 40906；重复签到 40905；已结束/已取消活动签到 40904/40907 |
| C-03 | 统计后端：`schemas/stats.py`、`stats_service.py`、`api/stats.py` #13、#17、#18（口径见 DATABASE.md §6；#13 名单支持 `keyword`、`checkin_status`、排除已取消） | C-02、B-04 | D2–D3 | 用种子数据核对：活动 2 为已报名 2 / 取消 1 / 已签到 1 / 未签到 1 / 签到率 50.0；名单只含有效报名 |
| C-04 | 签到与统计前端：`api/checkin.js`、`api/stats.js`、`mock/checkin.js`、`mock/stats.js`、`AttendanceView.vue`（活动信息来自 `getActivity`，统计摘要来自 `getActivityStats`，名单来自 `listRoster`；搜索、签到状态筛选、分页；签到按钮在活动非 `published` 或已结束时禁用并提示；签到成功刷新名单与摘要；已签到行显示签到时间）、`StatsView.vue`（总览卡片、ECharts 柱状图展示 `top_activities` 的报名数与签到数、饼图展示总报名中已签到/未签到占比、下拉选择活动查看 `ActivityStats`；无数据时显示空态而非空白图） | C-01、C-02、C-03 的契约；B-03 请求层 | D3 | Mock 下完成“进入名单→签到→重复签到被拒→统计变化”；图表随数据正确更新，窗口缩放自适应 |
| C-05 | 后端单元测试：`test_checkin_service.py`（有效报名签到成功、重复签到 40905、已取消报名 40906、不存在 40401、活动非 published 40907、已结束 40904）、`test_stats_service.py`（空数据 0.0、取消后重新报名、取消活动后的统计、签到率四舍五入、Top5 选取规则） | C-02、C-03、C-01 | D4 | `pytest` 通过 |
| C-06 | 前端单测与 E2E：`tests/unit/checkin/*`、`tests/unit/stats/*`（Mock 处理器或统计展示辅助函数的关键用例）；`e2e/playwright.config.js`、`e2e/tests/registration-flow.spec.js`、`e2e/tests/checkin-stats-flow.spec.js`（流程见下） | C-04、B-05、A-07、X-03 | D4–D5 | `npm run test:unit` 通过；真实后端 + 种子数据下 `npx playwright test` 全部通过并保存报告截图 |
| C-07 | 部署上线：按小组确定的平台部署前端静态站、后端 uvicorn、云 MySQL；配置全部环境变量（新 `JWT_SECRET`、新管理员密码、`CORS_ORIGINS`）；首次 seed；在 `docs/DEVELOPMENT.md` 追加“部署”一节（PR） | D5 全绿；部署平台与云 MySQL 就绪 | D6 | 在线前端地址可访问并完成登录、报名、签到、统计；`/api/v1/health` 正常；线上前后端与 `main` 一致 |
| C-08 | 质量记录：D5–D6 汇总 lint/format/unit/e2e 命令输出与截图，存入 `docs/evidence/`（或组内约定目录），供项目文档和答辩引用 | C-01、C-05、C-06 | D5–D6 | 记录包含命令、日期、执行人、结果；覆盖 A、B、C 三人的模块 |

Playwright 两条流程脚本约定：

1. `registration-flow.spec.js`：以 `student1` 登录 → 活动列表打开“校园歌手大赛初赛” → 报名成功、按钮变为“已报名 / 取消报名” → 我的报名出现记录 → 取消报名（确认）→ 记录变为“已取消” → 回到详情重新报名成功。
2. `checkin-stats-flow.spec.js`：以 `admin` 登录 → 新建活动（开始时间为明天）→ 发布 → 退出 → `student1` 报名该活动 → 退出 → `admin` 登录 → 活动管理进入“报名与签到” → 对 `student1` 签到成功 → 统计页选择该活动，断言报名数 1、签到数 1、签到率 100；再对同一行验证按钮为已签到状态且接口返回 40905（可通过请求拦截或再次调用接口验证）。

## 7. 里程碑验收清单（D7）

- [ ] `main` 与线上版本一致，tag `v1.0.0` 已推送（A 确认）
- [ ] 在线地址可登录管理员与学生账号（全员确认）
- [ ] 两条核心流程在线上可完成（全员确认）
- [ ] Mock 模式仍可完整走通（评审时展示并行开发方式）（A 确认）
- [ ] `npm run lint`、`npm run format:check`、`ruff check .`、`ruff format --check .`、`npm run test:unit`、`pytest`、`npx playwright test` 全绿并留有记录（C 确认）
- [ ] `docs/API.md`、`docs/DATABASE.md` 与实现一致（B 确认）
- [ ] 无 `.env` 或任何密钥进入仓库历史（全员确认）
