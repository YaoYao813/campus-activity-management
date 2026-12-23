# CampusHub Git 协作流程

仓库：`https://github.com/YaoYao813/campus-activity-management`。适用于 A、B、C 三人，所有操作命令在 Git Bash 或 PowerShell 中均可执行。

## 1. 分支模型（固定，不新增分支）

| 分支 | 用途 | 谁能写 |
|---|---|---|
| `main` | 最终稳定版本，始终可演示/可部署 | 仅通过 PR（`develop → main`，发布时） |
| `develop` | 日常集成分支，功能以 PR 形式汇入 | 仅通过 PR |
| `feature/activity` | A 的开发分支（全周期使用） | A（只通过 PR 合入 develop） |
| `feature/registration` | B 的开发分支 | B |
| `feature/checkin` | C 的开发分支 | C |

## 2. 一次性初始化（D1，由 A 执行）

1. 在 GitHub 创建仓库 `YaoYao813/campus-activity-management`（若不存在），Settings → Collaborators 邀请 B、C 为 Write 权限。
2. 本地：推荐把仓库克隆到一个**新的空目录**（不要把课程 PPT/docx 所在的文件夹初始化成仓库）：

```bash
cd ~/Desktop
git clone https://github.com/YaoYao813/campus-activity-management.git
cd campus-activity-management
```

3. 首次提交（引导阶段例外，可直接推 `main`）：放置 `.gitignore`、`.gitattributes`、`README.md`、`CLAUDE.md`、`docs/*.md`、`.github/pull_request_template.md`。

```bash
git config user.name "你的名字"; git config user.email "你的GitHub邮箱"   # 每台电脑各自设置
git config --global core.autocrlf true                                    # Windows 推荐
git checkout -b main 2>/dev/null || true
git add . && git commit -m "docs: 初始化项目文档与开发规范"
git push -u origin main
```

4. 创建 `develop` 并推送：

```bash
git checkout -b develop
git push -u origin develop
```

5. 分支保护：Settings → Branches（或 Rulesets）对 `main` 和 `develop` 设置：Require a pull request before merging、Require approvals = 1、Dismiss stale approvals、Block force pushes。若私有仓库受套餐限制无法开启，则以本文件约定为准（绝不直接 push 到 `main`/`develop`）。
6. 各自克隆并切换分支：

```bash
git clone https://github.com/YaoYao813/campus-activity-management.git
cd campus-activity-management
git checkout -b feature/activity origin/develop        # A；B 用 feature/registration，C 用 feature/checkin
```

7. 仓库 Settings → Merge button 保持 “Allow merge commits” 开启，关闭 “Allow squash merging” 与 “Allow rebase merging”，统一使用 **Create a merge commit**。

`.gitignore` 至少包含：`node_modules/`、`dist/`、`.env`、`.env.*.local`、`.venv/`、`venv/`、`__pycache__/`、`*.pyc`、`.pytest_cache/`、`.ruff_cache/`、`playwright-report/`、`test-results/`、`coverage/`、`*.log`、`.DS_Store`、`.idea/`、`.vscode/`。

## 3. 每日开发循环

```bash
# ① 开工前：把 develop 最新代码合进自己的分支
git checkout feature/activity
git fetch origin
git merge origin/develop            # 有冲突按第 7 节处理

# ② 编码；小步提交
git status
git add <只添加本次相关文件>
git commit -m "feat(activity): 新增活动发布接口"

# ③ 完成一个小功能就推送
git push                            # 首次需 git push -u origin feature/activity

# ④ 在 GitHub 上从 feature/activity 向 develop 发起 Pull Request
```

规则：

- 每天至少合并一次 `origin/develop`；自己的分支只由自己推送。
- 一个功能一个 PR；**PR 改动控制在约 400 行以内**，超过就拆分。
- 合并进 `develop` 后，本地同步：

```bash
git checkout develop && git pull
git checkout feature/activity && git merge develop     # 本项目保持同一功能分支，不删除重建
```

## 4. 提交信息规范

格式：`<type>(<scope>): <中文简述>`，不超过 50 字；body 可选，说明“为什么”。

| type | 含义 | 示例 |
|---|---|---|
| `feat` | 新增功能（含工程骨架、配置、依赖） | `feat(activity): 新增活动列表分页接口` |
| `fix` | 修复问题 | `fix(registration): 修复取消后重新报名未更新 registered_at` |
| `docs` | 文档修改 | `docs(api): 补充签到接口 40906 错误码` |
| `test` | 测试相关 | `test(checkin): 增加重复签到用例` |
| `refactor` | 代码重构（不改变行为） | `refactor(common): 抽取分页参数校验` |

`scope` 取值：`activity`、`registration`、`checkin`、`common`、`auth`、`docs`、`e2e`、`deploy`（可省略）。一次提交只做一件事，不提交 `node_modules`、锁文件以外的生成物、`.env`、临时文件。

## 5. Pull Request

每个 PR 必须填写模板（`.github/pull_request_template.md`，A 维护）：

```markdown
## 变更内容
- 

## 关联任务
- 任务编号（TASKS.md）：如 A-06
- 关联 Issue（如有）：

## 自测情况
- [ ] 前端 Mock 模式自测通过 / 后端本地自测通过
- [ ] 已运行 `npm run lint`、`npm run format:check`、`npm run test:unit`（前端改动）
- [ ] 已运行 `ruff check .`、`ruff format --check .`、`pytest`（后端改动）
- [ ] 涉及接口/表结构变更：已同步更新 docs/API.md 或 docs/DATABASE.md

## 影响范围
- 修改的公共文件及原因：
- 需要其他成员知悉的事项：

## 截图 / 证据
```

流程：

1. 作者：从自己的 feature 分支向 `develop` 发起 PR，标题与主要提交一致（如 `feat(activity): 活动列表与详情页（A-06）`），右侧 Assignees 选自己，Reviewers 选另外两人中的至少一人。
2. 审查人：**当天内完成审查（目标 2 小时内）**。审查清单：
   - 字段名、路径、错误码与 `docs/API.md` 一致；状态值与 `docs/DATABASE.md`、`constants.py`、`enums.js` 一致；
   - 权限校验在后端（不能只靠前端隐藏按钮）；业务规则在 service 层；事务与加锁符合 DATABASE.md §5；
   - 没有修改不属于作者的模块文件（或已在描述中说明并获得同意）；公共文件改动由负责人审核；
   - 无硬编码密码/密钥/连接串；无明显 SQL 拼接；无 `console.log`/`print` 调试残留；
   - 有对应测试或说明为何不需要；
   - 边界场景：空列表、无权限、重复操作、已结束活动、名额为 0。
3. 审查结论：Approve，或在 GitHub 上 “Request changes” 并写清要改什么（指出文件与行）。作者在同一分支继续提交并 push，PR 自动更新，再请审查人查看。
4. 合并：至少 1 个 Approve 后，由**作者本人**点击 **Create a merge commit** 合并到 `develop`（条件：审查通过、无冲突、自测勾选完整）。
5. 不合并的情况：有未解决的 Request changes；PR 含敏感信息；作者明确标注 WIP（标题加 `WIP:`）。
6. 不及时响应：超过 4 小时无人审查，在群里直接提醒；超过 8 小时可直接请第三人审查。

## 6. 代码审查分工与轮换

| PR 作者 | 首选审查人 | 备选审查人 | 必须 @ 确认的人 |
|---|---|---|---|
| A | B | C | 涉及公共布局/路由时 B、C 知悉 |
| B | C | A | 涉及 `request.js`/`mock` 时 A、C 知悉；接口变更 @ A、C |
| C | A | B | 涉及 `package.json`/`ruff`/`conftest` 时全员知悉 |

公共文件（ARCHITECTURE.md §5）的修改必须由该文件负责人 Approve。

## 7. 冲突解决

先判断冲突来源：

- **自己的分支与 develop 冲突**（最常见）：在功能 PR 合并前解决。

```bash
git checkout feature/activity
git fetch origin
git merge origin/develop
# 终端会列出冲突文件
git status                                   # 红色 = both modified
# 在 VS Code 中打开冲突文件，协商后手工保留正确内容，删除 <<<<<<< ======= >>>>>>> 标记
git add <已解决的文件>
git commit                                   # 使用默认合并提交信息即可（或 git commit -m "merge: 合并 develop 到 feature/activity"）
git push
```

- 不确定怎么改：立即 `git merge --abort` 回到合并前状态，在群里找该文件负责人一起看。**不要猜着改别人的业务文件。**
- 冲突发生在公共文件（`router/index.js`、`api/router.py`、`request.js`、`enums.js`、`constants.py`、`mock/db.js`）或契约文件（API.md/DATABASE.md）：必须由该文件负责人确认最终内容。
- PR 页面显示冲突：作者在本地按上面步骤解决并 push，PR 会自动变为可合并。
- 禁止的操作：`git push --force` / `--force-with-lease`、`git reset --hard` 后强推、`git rebase` 改写已推送的历史、直接在 GitHub 网页上解决复杂冲突。
- 发现本地分支状态混乱（如误提交到 develop）：先不要 push；在群里说明，由当事人用 `git checkout feature/activity` 切回；若已推送到受保护分支被拒绝，改为把提交 cherry-pick 到功能分支。

## 8. 敏感信息

- `.env`、`.env.development.local`、`.env.production.local` 已在 `.gitignore` 中，**永不提交**；只提交 `.env.example`（占位值）。
- 提交前 `git status` 自查；若误提交：立即在群里通知，修改密码/更换 `JWT_SECRET`，并按 `docs/DEVELOPMENT.md §8` 处理历史记录。

## 9. 发布与冻结

- **D5 功能冻结**：此后 `develop` 只接受 `fix`、`test`、`docs` 类 PR。
- **D7 发布**：
  1. A 发起 PR `develop → main`，标题 `release: v1.0.0`；B、C 均 Approve。
  2. 合并后打标签并推送：`git tag -a v1.0.0 -m "CampusHub v1.0.0 课程提交版本" && git push origin v1.0.0`。
  3. 在线上环境按 PRD §8 逐项验收；`main` 始终与线上版本一致。
- `main` 上发现问题：修复仍从各自的 feature 分支提交 → PR 到 `develop` → 验证 → 再发 `develop → main` PR。不设 hotfix 分支。

## 10. 常见问题速查

| 现象 | 处理 |
|---|---|
| `git push` 提示 rejected (fetch first) | `git pull origin <当前分支>` 合并后再 push |
| 提示无权限 / 要求登录 | 确认已被加入仓库 Collaborators；配置 PAT 或 SSH（见 DEVELOPMENT.md §8） |
| 误在 `develop` 上提交了 | `git branch feature/xxx`（把提交挪到新分支）→ `git checkout develop && git reset --hard origin/develop` → 切回功能分支 push（未 push 到远端前的唯一安全场景） |
| 提交信息写错（尚未 push） | `git commit --amend -m "正确信息"` |
| 需要撤销最近一次未 push 的提交 | `git reset --soft HEAD~1`，修改后重新提交 |
