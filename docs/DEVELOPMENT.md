# CampusHub 开发环境与运行指南

适用于三台 Windows 10/11 电脑。若使用 macOS，命令仅虚拟环境激活方式不同。

## 1. 必需软件与版本

| 软件 | 版本 | 检查命令 |
|---|---|---|
| Git | 2.40+ | `git --version` |
| Node.js | 20 LTS 或 22 LTS（Vite 6/7 要求 ≥ 20.19 或 ≥ 22.12） | `node -v`、`npm -v` |
| Python | 3.11 或 3.12（3.13 亦可，但以 3.11/3.12 为准） | `python --version` |
| MySQL | 8.0 或 8.4 | `mysql --version` |
| VS Code（推荐） | 最新 | 扩展：Vue - Official、Python、ESLint、Prettier |
| 浏览器 | Chrome / Edge 最新 | — |

网络说明：访问 GitHub、npm、PyPI 需要可用网络/代理。若本机无法访问，先修复代理（例如启动 Clash 等本地代理后再执行 git/pip/npm；`git config --global --get http.proxy` 可查看 Git 是否配置了代理）。

## 2. 获取代码

```bash
git clone https://github.com/YaoYao813/campus-activity-management.git
cd campus-activity-management
git checkout -b feature/activity origin/develop     # A 用 feature/activity；B 用 feature/registration；C 用 feature/checkin
git config user.name "你的名字"
git config user.email "你的GitHub邮箱"
```

目录：`frontend/`（Vue）、`backend/`（FastAPI）、`e2e/`（Playwright）、`docs/`。

## 3. 数据库准备

### 3.1 本地 MySQL（每台电脑各自一套，用于后端开发和后端单元测试）

用 MySQL CLI 或 MySQL Workbench 以 root 登录后执行（密码自行设定，不要写进任何仓库文件）：

```sql
CREATE DATABASE IF NOT EXISTS campus_hub      CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS campus_hub_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'campus_user'@'%' IDENTIFIED BY '换成你自己的强密码';
GRANT ALL PRIVILEGES ON campus_hub.*      TO 'campus_user'@'%';
GRANT ALL PRIVILEGES ON campus_hub_test.* TO 'campus_user'@'%';
FLUSH PRIVILEGES;
```

### 3.2 统一测试库（联调、E2E、线上共用）

- 按小组确定的平台创建云 MySQL 实例（MySQL 8.0，白名单放行三人的公网 IP 与后端服务器），创建 `campus_hub` 库和专用账号。
- 三人在 `backend/.env` 中把 `DATABASE_URL` 指向同一实例（仅写在自己的 `.env`，不入库）。
- **种子脚本会清空四张表**：只有 B 在约定的联调节点（如 D4 上午全员切换前、E2E 前、部署首次）执行；执行前在群里通知。日常联调中个人不要随意重灌。

## 4. 后端启动

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate          # Git Bash；PowerShell 用 .venv\Scripts\Activate.ps1；CMD 用 .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env                   # 然后编辑 .env 填入真实值
python -m app.db.seed                  # 建表 + 写入种子数据（仅开发/测试库；APP_ENV=production 会拒绝）
uvicorn app.main:app --reload --port 8000
```

- Swagger：http://127.0.0.1:8000/docs （点右上角 Authorize 填入登录返回的 token 即可调试受保护接口）
- 健康检查：http://127.0.0.1:8000/api/v1/health → `{"code":0,"message":"success","data":{"status":"ok","database":"ok"}}`

`backend/.env.example`（提交；`.env` 不提交）：

```dotenv
APP_ENV=development
# 本地库示例；也可换成统一测试库地址（host 用公网地址，需 URL 编码密码中的特殊字符）
DATABASE_URL=mysql+pymysql://campus_user:your_password@127.0.0.1:3306/campus_hub?charset=utf8mb4
TEST_DATABASE_URL=mysql+pymysql://campus_user:your_password@127.0.0.1:3306/campus_hub_test?charset=utf8mb4
JWT_SECRET=please-change-to-a-long-random-string-at-least-32-chars
TOKEN_EXPIRE_MINUTES=10080
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
ADMIN_USERNAME=admin
ADMIN_PASSWORD=Admin@123456
```

说明：`TEST_DATABASE_URL` 仅供 pytest（`tests/conftest.py`）使用；`ADMIN_USERNAME`/`ADMIN_PASSWORD` 仅 `seed.py` 首次创建管理员时使用（开发默认 `admin / Admin@123456`；线上部署时务必改成其他值）。

后端常用命令（在 `backend/` 且已激活虚拟环境）：

```bash
pytest -q                               # 后端单元测试（使用 campus_hub_test）
ruff check .                            # 静态检查
ruff format --check .                   # 格式检查；修复用 ruff format .
python -m app.db.seed                   # 重建表并重灌种子数据（危险：清空数据）
```

## 5. 前端启动

```bash
cd frontend
npm install                             # 首次；之后建议 npm ci
npm run dev                             # http://localhost:5173
```

两种数据模式：

| 模式 | 配置 | 说明 |
|---|---|---|
| Mock（默认） | `.env.development` 中 `VITE_USE_MOCK=true` | 不启动后端也能完整操作各自模块（数据在内存，刷新页面后重置） |
| 真实后端 | 新建 `frontend/.env.development.local`：`VITE_USE_MOCK=false`、`VITE_API_BASE_URL=/api/v1` | 需先启动后端（Vite 将 `/api` 代理到 `http://127.0.0.1:8000`） |

演示账号（Mock 与种子数据一致）：管理员 `admin / Admin@123456`；学生 `student1 / Student@123456`、`student2 / Student@123456`、`student3 / Student@123456`。

前端常用命令（在 `frontend/`）：

```bash
npm run dev                             # 开发服务器
npm run build                           # 生产构建（输出 dist/）
npm run preview                         # 预览构建产物
npm run test:unit                       # Vitest 单测（vitest run）；开发时可 npm run test:unit:watch
npm run lint                            # ESLint 检查；npm run lint:fix 自动修复
npm run format                          # Prettier 格式化 src 与测试；npm run format:check 只检查
```

## 6. 端到端测试（Playwright，C 维护）

```bash
cd e2e
npm install
npx playwright install chromium
# 前置：① 统一测试库已由 B 执行 seed；② 后端已在 8000 端口启动；
#       ③ 前端以真实后端模式启动（5173 端口，VITE_USE_MOCK=false）
npx playwright test                     # 无头运行；加 --headed 可看浏览器；--ui 可交互调试
npx playwright show-report              # 查看报告
```

`e2e/playwright.config.js` 约定：`baseURL` 取环境变量 `E2E_BASE_URL`，默认 `http://localhost:5173`；失败自动截图与 trace。E2E 会写入数据，运行前由 B 重灌种子数据。

## 7. 调试方法

1. **后端接口**：优先用 Swagger `/docs` 调试；`POST /auth/login` 拿到 token → Authorize 填入 → 调其他接口。观察终端日志（异常处理器会打印 traceback）。
2. **后端断点**：VS Code 运行与调试 → 新建 Python 调试配置，`module: uvicorn`，参数 `app.main:app --reload --port 8000`，工作目录 `backend/`，在 service 函数中打断点。
3. **前端请求**：浏览器 DevTools → Network 查看请求头（是否带 `Authorization`）、响应体 `{code, message, data}`；Console 查看 Vue 警告。
4. **Mock 调试**：在 `src/mock/` 对应 handler 中观察传入参数与 `mock/db.js` 状态；Mock 报错信息通过统一 `ElMessage.error` 展示。
5. **数据库核对**：`mysql -u campus_user -p campus_hub` 后执行 `SELECT id,title,status,start_time,end_time,capacity FROM activities;` 等；或使用 MySQL Workbench 查看。
6. **权限问题**：40101 → 检查 token 是否存在/过期/请求头格式；40301 → 检查登录账号角色（`GET /auth/me`）。

常见错误速查：

| 现象 | 原因与处理 |
|---|---|
| `Can't connect to MySQL server (2003)` | MySQL 服务未启动或 host/端口错误；Windows 服务里启动 MySQL80 |
| `Access denied for user (1045)` | `.env` 中账号/密码错误；密码含 `@ : / #` 等需 URL 编码 |
| `cryptography is required for sha256_password / caching_sha2_password` | 未装 `cryptography`：`pip install -r requirements.txt` |
| `RuntimeError: 'cryptography' package is required` 或驱动报错 | 同上；确认在虚拟环境中安装 |
| `Can't connect to MySQL server on '<云主机>' (10060)` | 云实例白名单未放行当前公网 IP |
| 前端请求 404 且路径为 `http://localhost:5173/api/...` | `.env.development.local` 未设 `VITE_API_BASE_URL=/api/v1` 或 `VITE_USE_MOCK` 仍为 true（改完重启 `npm run dev`） |
| 浏览器 CORS 报错 | 后端 `CORS_ORIGINS` 缺少前端地址（含端口），逗号分隔 |
| 401 后反复跳登录 | token 已过期或被清空；重新登录；检查 `stores/user.js` 的 `fetchMe` |
| 时间判断错误/差 8 小时 | 检查是否绕过了 `app.core.time.now()`；环境变量中不要写带时区的时间串 |
| `npm run dev` 报 Node 版本错误 | 升级到 Node 20.19+ / 22.12+，删除 `node_modules` 后重装 |
| `npm install` 很慢/超时 | 检查代理；必要时 `npm config set registry https://registry.npmmirror.com` |
| Playwright 找不到浏览器 | `npx playwright install chromium` |
| 端口被占用 | Windows：`netstat -ano \| findstr :8000` 找 PID，任务管理器结束，或改端口 |
| git push 连接超时 | 本机代理未启动或 Git 代理配置失效；`git config --global --get http.proxy` |

## 8. GitHub 认证与敏感信息处理

- 认证推荐两种之一：① 安装 Git for Windows 后使用 Git Credential Manager 弹出的浏览器登录；② 生成 Personal Access Token（GitHub → Settings → Developer settings → Tokens，勾选 `repo`），push 时用户名填 GitHub 用户名、密码填 token；或配置 SSH key。
- 若本机配有本地代理（如 `http://127.0.0.1:7890`），可在代理启动后执行 `git config --global http.proxy http://127.0.0.1:7890`（不用时 `git config --global --unset http.proxy`）。
- 敏感配置清单：数据库地址/账号/密码、`JWT_SECRET`、`ADMIN_PASSWORD`、线上 Token。全部只放各自 `.env` 或部署平台环境变量；`.env.example` 只写占位值。
- 若误提交了 `.env`：立即改数据库密码与 `JWT_SECRET` 并通知全组；请 A 协调清理历史（如 `git filter-repo`）或直接更换仓库，不要在记录里继续扩散。
