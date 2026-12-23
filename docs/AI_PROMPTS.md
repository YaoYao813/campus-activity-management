# 给 A / B / C 的 Claude Code 开场提示与自检清单

每位成员在自己的电脑、自己的 `feature/*` 分支上开发。把 Claude Code 的工作目录设为**仓库根目录**（这样根目录 `CLAUDE.md` 会被自动加载）。每次只让 Claude Code 完成 `docs/TASKS.md` 中的**一个任务编号**，不要把整个模块一次性交给它。

## 1. 每次开工的通用流程

```bash
# ① 切到自己的分支并同步最新的 develop
git checkout feature/activity            # B: feature/registration；C: feature/checkin
git fetch origin
git merge origin/develop                 # 有冲突按 docs/GIT_WORKFLOW.md §7 处理

# ② 在仓库根目录启动 Claude Code，粘贴下方“通用开场提示”并填入本次任务编号
claude
```

1. 先让 Claude Code **只输出计划**（要改哪些文件、对应哪个任务、有无契约问题），你确认没有越界后再让它写代码。
2. 完工后按第 3 节自检清单逐项执行命令，通过后提交、push、发起 PR（`docs/GIT_WORKFLOW.md` §5）。
3. 遇到文档没写清楚、文档之间矛盾或需要改别人的文件：让它**停下并列出问题**，你去找对应负责人确认，不要自行发明。

## 2. 通用开场提示（复制后改两处：角色、任务编号）

```text
先读根目录 CLAUDE.md，再读 docs/TASKS.md 中我负责角色的任务清单与通用交付标准（DoD）。
我是【A / B / C】，当前分支是【feature/activity / feature/registration / feature/checkin】。
本次只做任务【任务编号，如 A-02】。

要求：
1. 先阅读该任务依赖的文档章节（docs/API.md、docs/DATABASE.md、docs/ARCHITECTURE.md 中对应部分）。
2. 先只输出实现计划：要新增/修改的文件清单、关键函数或组件、对应的接口编号与错误码、需要运行的验证命令。不要改代码，等我确认。
3. 只修改我负责的文件（见 docs/ARCHITECTURE.md §5 与 docs/TASKS.md 中我的文件边界）。不得修改公共文件、他人文件或契约文档；如确需修改，立即停下说明原因。
4. 严格使用 docs/API.md 定义的路径、字段名、错误码与文案，docs/DATABASE.md 定义的表结构、约束与加锁顺序，CLAUDE.md 的代码风格。文档没定义的不要自行发明。
5. 完成后运行相关 lint / format / 测试命令，并告诉我每个命令的结果。
```

## 3. 完工自检清单（提交前逐项确认）

- [ ] 改动范围只包含本任务、只涉及自己负责的文件（`git status`、`git diff --stat` 自查）
- [ ] 没有修改公共文件 / 他人文件；如已获同意，PR 描述中写明
- [ ] 接口字段、路径、错误码、业务规则与 `docs/API.md`、`docs/DATABASE.md` 一致；有变更时同一 PR 已更新文档
- [ ] 前端：`npm run lint`、`npm run format:check` 通过；`npm run test:unit` 通过；Mock 模式下手动走通功能
- [ ] 后端：`ruff check .`、`ruff format --check .` 通过；`pytest -q` 通过；Swagger 手动调通正常与错误场景
- [ ] 无 `.env`、密钥、真实密码；无 `console.log` / `print` 调试残留
- [ ] 提交信息符合 `<type>(<scope>): <中文简述>`（type ∈ feat / fix / docs / test / refactor）
- [ ] PR 标题带任务编号，已填写 PR 模板并指定审查人

## 4. 各角色补充提示

### A（活动管理 + 公共 UI 与全局布局；文档维护）

```text
我是 A，负责业务模块“活动管理”（activities 表、api/activities.py 及其 service/schema/model、前端活动页面与 api/activity.js、mock/activity.js），跨模块工程任务是公共布局、路由骨架、公共组件与项目文档。
相关文档：docs/TASKS.md §4、docs/API.md #4–#10 与 §1.2/§1.3、docs/DATABASE.md §3.2、docs/ARCHITECTURE.md §3.1–§3.5、§4.2、§5。
注意：docs/API.md 归 B 维护，我不能直接改；发现接口问题先列出并交给 B。
```

### B（报名管理 + 认证；Axios 请求层与 API 文档）

```text
我是 B，负责业务模块“报名管理”与认证（users、registrations 表，core/、db/、main.py、api/router.py，auth 与 registrations 的 api/service/schema/model），跨模块工程任务是 Axios 统一请求层、Pinia user store、Mock 底座（mock/index.js、mock/db.js）与 docs/API.md 维护。
相关文档：docs/TASKS.md §5、docs/API.md 全文、docs/DATABASE.md §3.1、§3.3、§5.1–§5.2、docs/ARCHITECTURE.md §2–§4、§5。
注意：mock/db.js 与 backend/app/db/seed.py 的种子数据必须与 docs/DATABASE.md §7 一致；改动接口前先改 docs/API.md。
```

### C（签到与数据统计；自动化测试与部署）

```text
我是 C，负责业务模块“签到与数据统计”（checkins 表，api/checkins.py、api/stats.py 及其 service/schema/model，前端名单签到页、统计页、api/checkin.js、api/stats.js、mock/checkin.js、mock/stats.js），跨模块工程任务是 ESLint/Prettier/Ruff/Vitest/Playwright 配置、backend/tests/conftest.py、e2e/ 与部署。
相关文档：docs/TASKS.md §6、docs/API.md #13、#16–#18 与 §1.2/§1.3、docs/DATABASE.md §3.4、§5.3、§6、docs/ARCHITECTURE.md §3.5、§4.2、§5。
注意：签到、统计只读 registrations/activities/users，不得修改这些表的数据；确认测试/检查输出会保存到 docs/evidence/ 或组内约定位置。
```

## 5. 常用补充提示

- 计划阶段发现越界时：`这个任务不需要改 <文件>，请只保留属于我模块内的改动。`
- 发现契约缺失或矛盾时：`停下列出：涉及哪个文档哪一节、缺什么字段/规则、你建议的三个选项；不要自行发明，等负责人确认。`
- 生成测试时：`按 CLAUDE.md 的测试要求，覆盖正常路径以及 docs/API.md 中与本任务相关的每个错误码，并说明每个断言对应的规则。`
- 提交前审查：`按 docs/GIT_WORKFLOW.md §5 的审查清单检查当前 git diff，列出不符合项；不要直接提交。`
