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

## 尚未完成（需要人工/外部资源）

- 云 MySQL 8 实机联调：本机无 MySQL，未在真实 MySQL 上执行 DDL 与并发 `FOR UPDATE` 验证。
- 在线部署：需要云平台账号与 MySQL 实例，部署步骤见 `docs/DEPLOYMENT.md`；部署完成后把线上 URL、截图与验收记录补充到本目录，并更新 README 在线地址。
- 项目文档与个人报告：需按小组真实过程填写模板（模板内含 AI 代填标记要求，不能由 AI 一次性代写）。
