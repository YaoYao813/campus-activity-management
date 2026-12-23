# CampusHub 校园活动管理平台

面向高校学生和活动组织者的校园活动管理平台：管理员发布活动，学生浏览并报名，管理员按报名名单执行签到，系统基于真实数据生成活动统计。

**题目类别**：题目Ⅰ · 完整型（1 个核心业务领域、3 个相互关联模块、2 条完整核心流程、在线可访问）

- 仓库地址：https://github.com/YaoYao813/campus-activity-management
- 在线地址（前端）：https://campushub-web-x6bm.onrender.com
- 后端 API：https://campushub-api-25is.onrender.com/api/v1 （健康检查：`/api/v1/health`）
- 数据库：TiDB Cloud Serverless（MySQL 兼容，AWS Tokyo）
- 部署平台：Render（后端 Docker Web Service + 前端 Static Site，蓝图见 `render.yaml`）

## 技术栈

- 前端：Vue 3 + Vite + JavaScript + Element Plus + Vue Router + Pinia + Axios + ECharts
- 后端：Python 3.11+ + FastAPI + SQLAlchemy 2.x + PyMySQL + MySQL 8（本地无 MySQL 时可用 SQLite 快速演示/跑测试）
- 测试与规范：pytest、Vitest、Playwright、ESLint + Prettier、Ruff

## 项目文档

- [CLAUDE.md](CLAUDE.md)：开发规范与常用命令
- [docs/PRD.md](docs/PRD.md)：产品需求、角色权限、业务流程与业务规则
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)：架构、目录结构、组件契约
- [docs/DATABASE.md](docs/DATABASE.md)：表结构、约束、索引、事务与加锁顺序、种子数据
- [docs/API.md](docs/API.md)：全部接口、响应结构、错误码、前端调用对照
- [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)：环境配置、数据库、启动、调试与常见报错
- [docs/TASKS.md](docs/TASKS.md)：任务清单与排期
- [docs/presentation/](docs/presentation/)：三个模块的答辩汇报包（讲稿、演示、预判问答）
- [docs/evidence/](docs/evidence/)：规范检查与测试执行记录

## 目录结构

```
campus-activity-management/
├── CLAUDE.md            Claude Code 开发规范
├── README.md
├── docs/                项目文档、汇报包与测试证据
├── frontend/            Vue 3 前端
├── backend/             FastAPI 后端
└── e2e/                 Playwright 端到端测试
```

## 三个业务模块

| 模块 | 业务内容 | 后端 | 前端 | 数据表 |
|---|---|---|---|---|
| 模块一：活动管理 | 活动列表/详情、新建草稿、编辑、删除、发布、取消 | `models/activity.py`、`services/activity_service.py`、`api/activities.py` | 活动列表/详情/管理/表单页 | `activities` |
| 模块二：报名与认证 | 注册、登录、当前用户；报名、取消、重新报名、我的报名 | `core/`、`db/`、`models/user.py`、`models/registration.py`、`auth_service.py`、`registration_service.py` | 登录/注册/我的报名、`RegistrationButton`、请求层与 Mock 底座 | `users`、`registrations` |
| 模块三：签到与数据统计 | 报名名单、签到、单活动统计、总览与图表 | `models/checkin.py`、`checkin_service.py`、`stats_service.py`、`api/checkins.py`、`api/stats.py` | 报名与签到页、数据统计页（ECharts） | `checkins` |

核心数据链：`activities` → `registrations` → `checkins` → 统计聚合。两条核心流程：

1. 管理员创建并发布活动 → 学生报名 → 取消报名 → 重新报名。
2. 管理员查看报名名单 → 执行签到 → 重复签到被拒 → 统计数字与图表实时更新。

## 团队分工与汇报

- **开发与交付**：甲、乙负责全部代码实现、测试、规范检查与部署。
- **答辩汇报**：按三个模块拆成三个部分，三人各负责一部分（模块三的汇报材料见 `docs/presentation/part3.md`）；丙负责汇报与问答。
- 书面材料分别列出“开发实现”与“汇报分工”，各自如实填写。

## 快速开始

完整说明见 [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)。

### 1. 后端

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt -r requirements-dev.txt

# 方式 A：SQLite 快速启动（无需安装 MySQL）
export DATABASE_URL="sqlite:///./campus_hub.db"
python -m app.db.seed
uvicorn app.main:app --reload --port 8000

# 方式 B：MySQL 8（推荐用于联调/部署）
cp .env.example .env          # 填入本地数据库连接与 JWT_SECRET
python -m app.db.seed
uvicorn app.main:app --reload --port 8000
```

### 2. 前端

```bash
cd frontend
npm install
npm run dev                   # http://localhost:5173，默认 Mock 模式（无需后端）
```

切换真实后端：新建 `frontend/.env.development.local`，写入 `VITE_USE_MOCK=false` 与 `VITE_API_BASE_URL=/api/v1`，重启 `npm run dev`。

### 3. 测试与规范检查

```bash
# backend/
pytest -q
ruff check . && ruff format --check .

# frontend/
npm run lint && npm run format:check && npm run test:unit && npm run build

# e2e/（需后端 + 真实后端模式前端已启动，且已执行 seed）
npm install && npx playwright install chromium
npx playwright test
```

## 演示账号（仅开发/演示环境）

| 角色 | 账号 | 密码 |
|---|---|---|
| 管理员 | `admin` | `Admin@123456` |
| 学生 | `student1` / `student2` / `student3` | `Student@123456` |

## 分支约定

- `main`：稳定版本（仅通过 PR 合并）；`develop`：日常集成分支（仅通过 PR 合并）
- 功能分支：`feature/activity-registration`、`feature/auth-checkin-stats`
- 提交信息：`<type>(<scope>): <简述>`，type ∈ feat / fix / docs / test / refactor
- 流程详见 [docs/GIT_WORKFLOW.md](docs/GIT_WORKFLOW.md)
