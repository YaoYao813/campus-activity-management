# 部分三汇报包：模块三 签到与数据统计 + 测试与部署

建议时长：6–8 分钟（含 2.5 分钟演示）。

## 1. 讲稿提纲

1. **模块边界（30 秒）**：模块三负责 `checkins` 表、报名名单、签到、单活动统计与总览统计；对 `activities / registrations / users` 只读，不修改其他模块的数据。
2. **名单与签到规则（1 分钟）**：
   - 名单只返回 `registrations.status='registered'` 的记录，已取消不出现；支持按用户名/姓名搜索、按签到状态筛选、分页，草稿活动返回空列表。
   - 签到事务加锁顺序：先普通查询拿到 `activity_id`，再锁 `activities` 行，再锁 `registrations` 行（与报名事务的全局顺序一致，不会死锁）。
   - 校验：报名存在（40401）、报名有效（40906）、活动 `published`（40907）、未结束（40904）、未重复签到（40905）；数据库唯一键 `uk_checkins_registration` 兜底。
3. **统计口径（1 分钟）**：
   - 有效报名数 = `registrations.status='registered'` 的行数；取消数 = `cancelled` 行数。
   - 已签到数 = 有效报名关联的 `checkins` 行数；未签到数 = 已报名 − 已签到；签到率 = 已签到 ÷ 已报名 × 100，保留 2 位小数，分母为 0 时为 0.0。
   - 总览：活动总数与三状态数量、有效报名总数、签到总数、总签到率；Top5 = 最近创建的 5 个非草稿活动（`created_at DESC, id DESC`），再按有效报名数降序、`activity_id` 升序。
   - 全部用 SQL 聚合查询完成，不加载全表到内存。
4. **前端可视化（演示 2.5 分钟）**：名单页信息、统计摘要与签到按钮状态；统计页总览卡片、ECharts 柱状图（Top5 报名/签到）、饼图（已签到/未签到占比）、单活动下拉统计；无数据时显示空态而不是空白图，窗口缩放自适应。
5. **测试与质量保障（1 分钟）**：
   - 单元测试：后端 pytest 覆盖 5 个 service 正常路径、边界和错误码（44 条）；前端 Vitest 覆盖展示状态、状态标签、报名按钮与 Mock 规则（28 条）。
   - 自动化脚本测试：Playwright 两条核心流程（`registration-flow`、`checkin-stats-flow`）在真实后端 + 种子数据上跑通，其中重复签到通过直接调接口断言 40905。
   - 规范检查：ESLint、Prettier、Ruff 全部留档到 `docs/evidence/`。
6. **部署（30 秒）**：前端静态产物 + 后端 uvicorn + 云 MySQL 8；环境变量管理 `DATABASE_URL / JWT_SECRET / CORS_ORIGINS / ADMIN_PASSWORD`；首次执行 seed；`/api/v1/health` 健康检查；线上用两个角色账号验收两条流程。

## 2. 演示步骤清单（管理员 `admin / Admin@123456`）

| 步骤 | 操作 | 预期反馈 |
|---|---|---|
| 1 | 登录管理员，进入“活动管理”，对“校园歌手大赛初赛”点击“报名与签到” | 进入名单页，顶部显示活动信息、统计摘要：已报名 2、已取消 1、已签到 1、未签到 1、签到率 50% |
| 2 | 名单中搜索 `student2`（李四），筛选“未签到” | 只显示李四，状态“未签到”，签到时间 `-` |
| 3 | 点击该行“签到”，确认 | 提示“签到成功”，名单刷新：李四显示“已签到 + 签到时间”，按钮变为禁用的“已签到”；摘要变为已签到 2、未签到 0、签到率 100% |
| 4 | 再次调用签到接口（或重复点击） | 返回 40905“已签到，请勿重复签到” |
| 5 | 点击右上角“查看统计” | 跳转 `/admin/stats?activity_id=2`，总览卡片与柱状图、饼图显示；下方单活动统计自动选中该活动：有效报名 2、签到 2、签到率 100% |
| 6 | 在“单活动统计”下拉框切换不同活动 | 数字随活动变化；切换到无报名活动时显示 0 与 0.0%（图表区域有空态） |
| 7 | 演示已结束活动“秋季篮球联赛”的名单页 | 顶部出现“活动已结束，不能执行签到”提示，签到按钮禁用 |

> 注：种子数据中活动 2 已有 1 人签到，因此步骤 1 显示 50%；演示后可用 `python -m app.db.seed` 恢复初始数据。

## 3. 关键实现与代码位置

- 后端：`backend/app/services/checkin_service.py`（`create_checkin`、`list_roster`）、`backend/app/services/stats_service.py`（`get_activity_stats`、`get_overview_stats`）、`backend/app/api/checkins.py`、`backend/app/api/stats.py`、`backend/app/models/checkin.py`。
- 前端名单页：`frontend/src/views/checkin/AttendanceView.vue`；统计页：`frontend/src/views/stats/StatsView.vue`（ECharts 初始化、更新、`resize` 与销毁）。
- 接口封装：`frontend/src/api/checkin.js`、`api/stats.js`；Mock：`frontend/src/mock/checkin.js`、`mock/stats.js`。
- 测试：`backend/tests/{test_checkin_service,test_stats_service}.py`、`frontend/tests/unit/{checkin,stats}/mock.spec.js`、`e2e/tests/*.spec.js`。
- 工程配置：`backend/ruff.toml`、`frontend/eslint.config.js`、`frontend/.prettierrc.json`、`frontend/vite.config.js`、`e2e/playwright.config.js`。

## 4. 预判问答

| 问题 | 回答要点 |
|---|---|
| 为什么签到要先锁活动行再锁报名行？ | 与报名事务的加锁顺序（activities → registrations）保持一致，避免与报名并发时形成环路死锁；写操作在锁内完成检查+插入。 |
| 为什么重复签到既要业务判断又要唯一键？ | 业务判断给出友好错误提示；唯一键 `uk_checkins_registration` 是数据库最终防线，捕获 `IntegrityError` 回滚后统一返回 40905。 |
| 已取消的报名能签到吗？ | 不能，返回 40906“无有效报名记录，无法签到”；名单也不展示已取消记录。 |
| 签到率怎么四舍五入？ | `round(checked_in * 100.0 / registered, 2)`，分母为 0 直接返回 0.0，避免除零和 NaN；单测覆盖 1/3 → 33.33。 |
| Top5 怎么选？ | 先按 `created_at DESC, id DESC` 取最近 5 个非草稿活动，再按有效报名数降序、`activity_id` 升序排序；单测覆盖“更早的活动不进入 Top5”。 |
| 已取消活动的报名还计入统计吗？ | 计入；取消活动不自动取消报名，PRD §5.6 规定报名记录保持 `registered` 仍计入统计。 |
| 图表空数据怎么处理？ | 没有报名数据时显示 `EmptyState` 空态，不初始化空白图表；数据变化后重新 `setOption`，窗口缩放调用 `resize`，卸载时 `dispose`。 |
| 测试分哪几类？各证明什么？ | 单元测试验证业务规则与边界（服务层 + Mock 处理器 + 组件状态）；E2E 验证真实前后端 + 数据库下两条完整流程与跨模块协作；规范检查保证代码风格与静态质量。 |
| 如何保证线上和本地一致？ | 部署前执行全量检查与 E2E 并留档，线上用种子账号复验两条核心流程，`git` 打标签 `v1.0.0`，`/api/v1/health` 可检查数据库连通性。 |
| 部署时哪些是敏感配置？ | 数据库连接串、`JWT_SECRET`、线上管理员初始密码、Token；全部只放平台环境变量或各自 `.env`，`.env` 不入库。 |

## 5. 异常触发演示表

| 操作 | 错误码 | 提示文案 |
|---|---|---|
| 重复签到 | 40905 | 已签到，请勿重复签到 |
| 对已取消报名签到 | 40906 | 无有效报名记录，无法签到 |
| 对草稿/已取消活动签到 | 40907 | 活动当前状态不允许该操作 |
| 对已结束活动签到 | 40904 | 活动已结束 |
| 报名记录不存在 | 40401 | 资源不存在 |
| 学生访问名单/统计 | 40301 | 无权限执行该操作 |
| 学生访问活动统计（活动不存在） | 40401 | 资源不存在 |

## 6. 证据位置

- 后端单测：`backend/tests/test_checkin_service.py`、`test_stats_service.py`。
- 前端单测：`frontend/tests/unit/checkin/mock.spec.js`、`stats/mock.spec.js`。
- 端到端：`e2e/tests/checkin-stats-flow.spec.js`。
- 规范检查与测试输出：`docs/evidence/`。
- 部署说明：`docs/DEPLOYMENT.md`。
