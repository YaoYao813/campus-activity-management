# 答辩汇报分工（三个部分）

答辩内容按三个业务模块拆成三个部分，三人各负责一部分；每部分都有独立的汇报包，照着演练即可。

| 部分 | 负责内容 | 汇报包 | 对应核心实现 |
|---|---|---|---|
| 部分一 | 产品定位、整体架构 + 模块一 活动管理 | [part1.md](part1.md) | `backend/app/services/activity_service.py`、`api/activities.py`、`frontend/src/views/activity/**` |
| 部分二 | 模块二 报名与认证 | [part2.md](part2.md) | `backend/app/services/{auth_service,registration_service}.py`、`core/`、`frontend/src/api/request.js`、`stores/user.js`、Mock 底座 |
| 部分三 | 模块三 签到与数据统计 + 测试与部署 | [part3.md](part3.md) | `backend/app/services/{checkin_service,stats_service}.py`、`frontend/src/views/{checkin,stats}/**`、`e2e/` |

通用提示：

- 答辩演示必须用**真实后端**（`VITE_USE_MOCK=false`）并提前执行 `python -m app.db.seed`，同时可补充展示 Mock 模式离线可用。
- 演示前先走一遍自己的部分，确认页面可访问、账号可登录。
- 回答问题时先给结论，再说“依据是 PRD 第几条 / 代码在哪个文件 / 测试覆盖了哪条用例”。
- 评委可能要求现场打开代码解释，汇报人需要能说清每段关键代码的输入、输出与异常分支。
