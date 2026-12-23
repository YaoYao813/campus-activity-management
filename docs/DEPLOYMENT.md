# CampusHub 部署说明

目标拓扑：

```
前端静态托管（frontend/dist） ──HTTPS──▶ 后端 uvicorn（Docker / 常驻进程） ──▶ 云 MySQL 8
```

本地验收命令与 `docs/presentation/` 一致；线上验收使用同样的种子账号走两条核心流程。

## 1. 准备云 MySQL 8

1. 创建 MySQL 8.0 实例（如 Aiven MySQL / 云厂商 RDS 免费试用 / Railway 等），字符集 `utf8mb4`。
2. 创建数据库 `campus_hub` 与专用账号，白名单放行后端服务器出口 IP。
3. 记录连接串（密码中的特殊字符需 URL 编码）：
   `mysql+pymysql://user:password@host:port/campus_hub?charset=utf8mb4`

## 2. 部署后端

`backend/Dockerfile` 可直接用于支持 Docker 的平台（Render、Railway、Fly.io、云容器服务等）：

- Root Directory / 构建上下文：`backend`
- Dockerfile：`backend/Dockerfile`
- 环境变量：

| 变量 | 说明 |
|---|---|
| `APP_ENV` | 线上设为 `production`（seed 脚本会拒绝在 production 执行，防止误清库） |
| `DATABASE_URL` | 上一步的云 MySQL 连接串 |
| `JWT_SECRET` | 至少 32 位随机字符串，线上重新生成，不复用本地 |
| `TOKEN_EXPIRE_MINUTES` | 建议 `10080`（7 天） |
| `CORS_ORIGINS` | 前端线上域名，逗号分隔，如 `https://xxx.vercel.app` |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | 线上管理员账号与强密码（不要使用默认 `Admin@123456`） |
| `PORT` | 平台注入时自动使用；否则默认 8000 |

首次部署后初始化数据（仅第一次）：

```bash
# 在平台 Web Shell / 一次性任务中执行：临时跳过 production 保护，清空并写入种子数据
APP_ENV=init python -m app.db.seed
```

健康检查：`GET https://<后端域名>/api/v1/health` 返回 `{"code":0,"message":"success","data":{"status":"ok","database":"ok"}}`。

## 3. 部署前端

1. 构建：`cd frontend && npm ci && npm run build`，产物在 `frontend/dist/`。
2. 托管到任意静态平台（Vercel / Netlify / Cloudflare Pages / 对象存储 + CDN）。
3. 由于前端使用 Vue Router history 模式，需要把未匹配路径重写到 `index.html`（如 Vercel 的 SPA rewrite）。
4. 环境变量（构建时注入）：
   - `VITE_USE_MOCK=false`
   - `VITE_API_BASE_URL=/api/v1`（同源反向代理后端），或直接填写 `https://<后端域名>/api/v1`（此时后端 `CORS_ORIGINS` 必须包含前端域名）。
5. 重新构建并部署；打开线上地址确认可登录。

## 4. 上线验收清单

- [ ] 首页可打开，未登录访问受保护页跳转 `/login`
- [ ] `admin / <线上管理员密码>` 登录成功，能看到“活动管理 / 数据统计”
- [ ] `student1 / Student@123456` 登录成功，可走通：浏览活动 → 报名 → 我的报名 → 取消 → 重新报名
- [ ] 管理员可走通：新建 → 发布 → 报名与签到 → 签到 → 统计，重复签到返回 40905
- [ ] 总览统计卡片与 ECharts 图表正确显示
- [ ] `/api/v1/health` 返回正常
- [ ] 线上版本与 `main` 分支一致

## 5. 本地无 MySQL 的运行方式（演示/测试）

- 后端设置 `DATABASE_URL=sqlite:///./campus_hub.db`（或直接不设，默认值即 SQLite 文件）即可 `python -m app.db.seed` 后启动；业务代码与 MySQL 共用，事务加锁语句在 SQLite 下为无操作，并发防超卖以 MySQL 行为为准。
- 前端默认 Mock 模式（`.env.development` 中 `VITE_USE_MOCK=true`）无需后端即可演示完整流程；真实后端联调见 `docs/DEVELOPMENT.md`。

## 6. 记录要求

每次部署记录：日期、执行人、平台、前端 URL、后端 URL、seed 执行时间、验收截图，存入 `docs/evidence/`。
