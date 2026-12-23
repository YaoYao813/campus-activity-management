# 质量与测试记录

执行日期：2026-12-23

## 环境说明

- 本机未安装 MySQL 8 与 Docker：后端单元测试与端到端测试使用 `DATABASE_URL=sqlite://` / `sqlite:///./e2e.db` 运行；后端代码、事务加锁语句与种子数据与 MySQL 口径一致，接入云 MySQL 时只需在 `backend/.env` 配置 `DATABASE_URL`。
- Python 3.13.14（backend/.venv）、Node.js 24.16.0、Playwright Chromium。

## 检查项与结果

| 检查 | 命令 | 结果 | 记录文件 |
|---|---|---|---|
| 后端格式 | `backend/.venv/Scripts/python.exe -m ruff format --check .` | 通过 | `backend-checks.txt` |
| 后端静态检查 | `backend/.venv/Scripts/python.exe -m ruff check .` | 通过（All checks passed） | `backend-checks.txt` |
| 后端单元测试 | `backend/.venv/Scripts/python.exe -m pytest -q` | 44 passed | `backend-checks.txt` |
| 前端 ESLint | `npm run lint` | 通过 | `frontend-checks.txt` |
| 前端 Prettier | `npm run format:check` | 通过 | `frontend-checks.txt` |
| 前端单元测试 | `npm run test:unit` | 6 个文件 / 28 passed | `frontend-checks.txt` |
| 前端构建 | `npm run build` | 构建成功（仅 chunk 体积提示） | `frontend-checks.txt` |
| 端到端测试 | `cd e2e && npx playwright test` | 2 passed（两条核心流程，真实后端 + 种子数据） | `e2e-playwright.txt` |
| Mock 模式冒烟 | Playwright 脚本走查 Mock 登录/报名/取消/注册/统计图表 | 全部通过，0 页面错误 | `mock-smoke.txt` |

## 覆盖范围

- 后端单元测试覆盖：认证与 JWT、活动状态机与编辑/删除规则、报名/取消/重新报名与各错误码、签到与名单、统计口径与 Top5 规则、接口端到端与权限。
- 前端单元测试覆盖：活动展示状态推导、状态标签、报名按钮各状态、Mock 报名/签到/统计规则。
- E2E 覆盖：流程一（student3 对“校园歌手大赛初赛”重新报名 → 我的报名 → 取消 → 再次重新报名）；流程二（管理员新建并发布活动 → student1 报名 → 签到 → 统计 100% → 重复签到接口 40905）。

## 线上与云数据库验证（2026-12-23）

| 项目 | 地址 / 环境 | 结果 | 记录文件 |
|---|---|---|---|
| 云数据库 | TiDB Cloud Serverless（MySQL 兼容，AWS Tokyo） | seed 成功；`pytest` 44 passed；E2E 2 passed | `tidb-mysql-checks.txt`、`e2e-playwright-tidb.txt` |
| 线上后端 | https://campushub-api-25is.onrender.com | `/api/v1/health` 正常；管理员登录、`/auth/me` 正常 | — |
| 线上前端 | https://campushub-web-x6bm.onrender.com | 线上 Playwright 两条核心流程 2 passed | `e2e-playwright-online.txt` |
| 线上截图 | `docs/evidence/screenshots/online-*.png` | 首页、活动管理、详情、报名与签到、数据统计、学生端 | — |

线上运行中发现并修复的缺陷：Render 容器时区为 UTC，原 JWT `iat/exp` 使用 naive 北京时间 `.timestamp()` 导致签发即被判为未来时间、接口返回 40101；已改为真实 UTC 时间戳并补充回归断言（提交 `e684b8f` / `d28425e`），重新部署后线上登录与 E2E 通过。

## 尚未完成（需要人工/外部资源）

- 线上演示数据清理：E2E 在云端 `campus_hub` 留下了测试活动（标题含 “E2E 签到流程活动”），正式演示前建议经确认后重新执行一次 seed 恢复基线。
- 项目文档与个人报告：需按小组真实过程填写模板（模板内含 AI 代填标记要求，不能由 AI 一次性代写）；草稿见 `docs/doc_drafts/`，【待确认】项需成员补齐。
