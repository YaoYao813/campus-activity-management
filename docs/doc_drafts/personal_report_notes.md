# 个人报告素材包（每人按本人实际情况选用）

> 用途：把已完成的代码、提交、测试与证据对应到个人报告的五个部分，减少翻仓库时间。
> **注意**：正式报告需本人用自己的话撰写，只写自己真实做过的部分；“我的判断/反思/困难”必须本人确认，本文件只提供事实索引与候选素材。

## 一、各角色可引用的事实

### 模块一 / 部分一（活动管理）

- 负责文件：`backend/app/models/activity.py`、`schemas/activity.py`、`services/activity_service.py`、`api/activities.py`、`tests/test_activity_service.py`；`frontend/src/views/activity/**`、`api/activity.js`、`mock/activity.js`、`tests/unit/activity/*`。
- 关键实现：状态机 `draft → published → cancelled`；编辑规则（已发布不可改开始时间、容量不得小于有效报名数 40908）；删除仅草稿；可见性（学生访问草稿 40401）；`registered_count / remaining_slots / is_ended` 实时计算。
- 证据：`docs/presentation/part1.md`；`docs/evidence/screenshots/02~04*.png`；`docs/evidence/backend-checks.txt` 中 `test_activity_service.py` 13 条；`frontend-checks.txt` 中 `enums.spec.js`、`StatusTag.spec.js` 7 条。
- 相关提交：`66c284e`（后端）、`e2fa7b0`（前端）。

### 模块二 / 部分二（报名与认证）

- 负责文件：`backend/app/core/*`、`db/*`、`main.py`、`models/{user,registration}.py`、`services/{auth,registration}_service.py`、`api/{auth,registrations}.py`、`tests/test_{auth,registration}_service.py`；`frontend/src/api/request.js`、`stores/user.js`、`router/index.js`、`views/auth/**`、`views/registration/**`、`components/registration/RegistrationButton.vue`、`mock/{index,db,auth,registration}.js`、`tests/unit/registration/*`。
- 关键实现：PBKDF2 + JWT；统一响应与错误码；`ApiError` 统一提示与 401 重定向；路由守卫；报名事务 `FOR UPDATE` 防超卖；取消后重新报名复用同一行；已签到不可取消 40909。
- 证据：`docs/presentation/part2.md`；`docs/evidence/screenshots/01、07~09*.png`；`backend-checks.txt` 中 auth 7 条 + registration 10 条；`frontend-checks.txt` 中 registration 12 条；`e2e-playwright.txt` 中 `registration-flow`。
- 相关提交：`66c284e`、`e2fa7b0`、`cea1b21`。

### 模块三 / 部分三（签到与统计 + 质量与部署）

- 负责文件：`backend/app/models/checkin.py`、`schemas/{checkin,stats}.py`、`services/{checkin,stats}_service.py`、`api/{checkins,stats}.py`、`tests/test_{checkin,stats}_service.py`；`frontend/src/views/checkin/**`、`views/stats/**`、`api/{checkin,stats}.js`、`mock/{checkin,stats}.js`、`tests/unit/{checkin,stats}/*`；`e2e/**`、`backend/ruff.toml`、`frontend/{eslint.config.js,.prettierrc.json,vite.config.js}`、`docs/evidence/**`、`backend/Dockerfile`、`docs/DEPLOYMENT.md`。
- 关键实现：签到事务加锁顺序（活动→报名）与唯一键兜底；名单只含有效报名并支持搜索/筛选/分页；统计 SQL 聚合口径、签到率四舍五入、Top5 规则；ECharts 柱状图/饼图、空态与自适应；Playwright 两条流程。
- 证据：`docs/presentation/part3.md`；`docs/evidence/screenshots/05~06*.png`；`backend-checks.txt` 中 checkin 8 条 + stats 6 条；`frontend-checks.txt` 中 checkin 5 条 + stats 4 条；`e2e-playwright.txt` 两条；`mock-smoke.txt`。
- 相关提交：`66c284e`、`e2fa7b0`、`cea1b21`、`75d58bd`。

## 二、个人 ACU 可参考的真实事件（2026-12-23）

1. **Git Bash 环境变量路径转换导致登录“网络异常”**：现象是浏览器没有发出登录请求；通过临时打印请求层错误得到 axios `Unsupported protocol c:`；判断是 MSYS 把 `/api/v1` 转成 Windows 路径；最后改用 `.env.development.local` 文件，并用 Playwright 重跑通过。可作为“排查 + 验证”案例。
2. **SQLite 测试库主键不自增**：发现 SQLite 下 `BigInteger` 主键不自动递增；判断不能为了测试改变 MySQL 的 `BIGINT UNSIGNED` 设计；改为方言 variant 并离线编译 MySQL DDL 验证，pytest 全绿。
3. **E2E 等待标题链接超时**：原因是 `el-link` 渲染为 span，不具备 link 角色；判断应改业务组件为 `<router-link>` 而不是只改测试选择器；E2E 两条通过。
4. **测试断言与业务口径对齐**：多个单元测试初跑失败（排序、计数、时间窗口），按 `docs/PRD.md §5` 与 `docs/DATABASE.md §6` 核对后修正测试构造与断言，而不是放宽业务代码。

> 写 ACU 时按模板四要素：① 任务与情境 ② AI 的参与（关键输出/结论）③ 我的判断（依据：PRD 条款 / 数据库文档 / 实测 / 测试）④ 结果与验证（改了什么、命令或测试结果、对应文件/提交）。个人报告写 1–3 条即可。

## 三、个人技术决策（ADR 简版）候选

- 报名防超卖：仅应用层先查后写 vs 事务行锁 + 唯一键兜底 → 选后者，依据是并发下检查与写入必须原子。
- 前端数据状态：全部放 Pinia vs 仅用户态放 Pinia、服务端数据放组件 → 选后者，避免无效全局状态同步。
- 认证令牌：Session+Cookie vs JWT Bearer → 选 JWT，简化前后端分离与 Mock 切换。
- 测试数据库：强制 MySQL vs MySQL/SQLite 按 `DATABASE_URL` 切换 → 选后者适配本机无 MySQL，同时保留 MySQL 生产设计。

## 四、个人报告自查

- [ ] 每一节只写本人实际负责的内容，并标注文件路径/提交号/测试输出
- [ ] 至少 1 条 ACU 含“我的判断”和“结果与验证”，附证据链接
- [ ] 至少 1 项技术决策含备选方案与比较依据
- [ ] 写清一次审查、修正或拒绝 AI 建议的经历
- [ ] 测试部分写本人写的用例、断言点与结果
- [ ] 总结与反思用本人语言，不重复团队文档
