# 分工与汇报安排（实际执行版）

## 1. 三个业务模块

| 模块 | 业务内容 | 代码范围 | 数据表 |
|---|---|---|---|
| 模块一：活动管理 | 活动列表/详情、草稿、编辑、删除、发布、取消 | 后端 `models/activity.py`、`schemas/activity.py`、`services/activity_service.py`、`api/activities.py`；前端 `views/activity/**`、`api/activity.js`、`mock/activity.js` | `activities` |
| 模块二：报名与认证 | 注册/登录/当前用户；报名、取消、重新报名、我的报名 | 后端 `core/*`、`db/*`、`main.py`、`models/{user,registration}.py`、`services/{auth,registration}_service.py`、`api/{auth,registrations}.py`；前端 `views/auth/**`、`views/registration/**`、`components/registration/**`、`api/{request,auth,registration}.js`、`stores/user.js`、`mock/index.js`、`mock/db.js`、`mock/{auth,registration}.js` | `users`、`registrations` |
| 模块三：签到与数据统计 | 报名名单、签到、单活动统计、总览统计与图表 | 后端 `models/checkin.py`、`schemas/{checkin,stats}.py`、`services/{checkin,stats}_service.py`、`api/{checkins,stats}.py`；前端 `views/checkin/**`、`views/stats/**`、`api/{checkin,stats}.js`、`mock/{checkin,stats}.js` | `checkins` |

跨模块契约：统一响应与错误码（`docs/API.md`）、活动详情返回 `registered_count / remaining_slots / is_ended`、`RegistrationButton` 组件契约（`docs/ARCHITECTURE.md §3.4`）、公共组件 `StatusTag / PageHeader / EmptyState`。

## 2. 开发与汇报分工

| 成员 | 开发实现（书面材料如实填写） | 答辩汇报 |
|---|---|---|
| 甲 | 模块一 + 模块二（报名部分）、后端公共骨架、前端公共布局/路由/公共组件、项目文档 | 部分一：产品定位 + 整体架构 + 模块一 活动管理 |
| 乙 | 模块二（认证、请求层、Mock 底座）、模块三、工程化与测试、部署 | 部分二：模块二 报名与认证 |
| 丙 | 不参与代码实现 | 部分三：模块三 签到与数据统计 + 测试与部署 |

- 答辩按三个部分分别由三人汇报，每部分配套材料见 `docs/presentation/part1.md`、`part2.md`、`part3.md`。
- 书面材料中“开发实现”与“答辩汇报分工”分开列出，各自如实填写，不混写。
- 个人报告按本人实际承担的工作、提交与判断撰写。
