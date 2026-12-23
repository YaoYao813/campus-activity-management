# CLAUDE.md — CampusHub 开发规范

本项目是 Web 编程期末大作业（题目Ⅰ · 完整型）：CampusHub 校园活动管理平台。所有开发以 `docs/` 下的契约为准：`PRD.md`、`ARCHITECTURE.md`、`DATABASE.md`、`API.md`、`DEVELOPMENT.md`。

## 项目结构

- `frontend/`：Vue 3 + Vite + Element Plus + Pinia + Vue Router + Axios + ECharts
- `backend/`：FastAPI + SQLAlchemy 2.x（默认支持 MySQL 8；未配置 MySQL 时可使用 SQLite 快速演示/测试）
- `e2e/`：Playwright 端到端测试（两条核心流程）
- `docs/`：需求、架构、数据库、接口、开发、任务、汇报材料与证据

## 常用命令

```bash
# 后端（backend/）
python -m venv .venv && .venv/Scripts/python.exe -m pip install -r requirements.txt -r requirements-dev.txt
# SQLite 快速运行（无需 MySQL）：
DATABASE_URL=sqlite:///./campus_hub.db python -m app.db.seed
DATABASE_URL=sqlite:///./campus_hub.db uvicorn app.main:app --port 8000
# MySQL：复制 .env.example 为 .env 并填写 DATABASE_URL
python -m app.db.seed
uvicorn app.main:app --reload --port 8000
pytest -q
ruff check . && ruff format --check .

# 前端（frontend/）
npm install
npm run dev            # 默认 Mock 模式（.env.development）
npm run build
npm run lint && npm run format:check && npm run test:unit

# 端到端（e2e/）
npm install && npx playwright install chromium
npx playwright test
```

真实后端联调：在 `frontend/.env.development.local` 写 `VITE_USE_MOCK=false` 与 `VITE_API_BASE_URL=/api/v1`，后端起在 8000 端口（若端口被占用，可在启动前端时设置 `VITE_PROXY_TARGET`）。

## 代码规范

- 前端：`<script setup>` + Composition API；页面组件以 `View.vue` 结尾；页面只通过 `src/api/<module>.js` 发请求；状态文案与标签颜色统一从 `src/constants/enums.js` 取；成功/失败提示由 `src/api/request.js` 统一处理。
- 后端：路由层只做参数/鉴权/调用 service；业务规则、事务、`FOR UPDATE` 在 `services/`；统一响应 `{code, message, data}`；错误抛 `AppError(code, message)`；时间统一用 `app.core.time.now()`（北京时间 naive datetime）。
- 业务口径以 `docs/PRD.md §5`、`docs/API.md §1.2`、`docs/DATABASE.md §5–6` 为准，不得在代码中自行发明字段或错误码。
- 不提交 `.env`、密钥、数据库真实密码、`node_modules`、构建产物；无 `console.log`/`print` 调试残留。
- 提交信息：`<type>(<scope>): <中文简述>`，type ∈ feat / fix / docs / test / refactor。

## 分工与汇报

- 三个业务模块：模块一 活动管理、模块二 报名与认证、模块三 签到与数据统计（文件边界见 `docs/ARCHITECTURE.md`）。
- 开发与交付：甲、乙负责全部实现、测试与部署；丙负责汇报与答辩。答辩按三个模块拆成三部分，一人讲一部分，汇报包见 `docs/presentation/`。
