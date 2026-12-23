# CampusHub 数据库设计（MySQL 8.0+）

数据库名：开发/测试/线上统一 `campus_hub`（单元测试用 `campus_hub_test`）。字符集 `utf8mb4`，排序规则 `utf8mb4_unicode_ci`，引擎 InnoDB。

## 1. 设计约定

- 表名、字段名：小写 `snake_case`；表名复数。
- 主键：`id BIGINT UNSIGNED AUTO_INCREMENT`；所有外键列类型必须与主键完全一致（`BIGINT UNSIGNED`）。
- 外键：全部 `ON DELETE RESTRICT ON UPDATE RESTRICT`（由业务显式处理删除；不物理删除有引用的数据）。
- 时间：全部 `DATETIME`（无时区），语义为北京时间；**由应用写入**（`app.core.time.now()`，SQLAlchemy `default`/`onupdate`），不使用 `NOW()`、`CURRENT_TIMESTAMP` 或 `ON UPDATE`，避免数据库服务器时区影响。
- 状态/角色：`VARCHAR(20)` 存英文枚举值，并用 `CHECK` 约束（MySQL ≥ 8.0.16 生效）。
- 不使用物理外键级联删除；不使用软删除；不设冗余计数字段。
- 建表来源：`backend/app/models/*.py` 经 `Base.metadata.create_all(engine)` 创建；本文件 DDL 为等价参考，任何表结构变更必须在同一 PR 中同步修改本文件与模型。

## 2. ER 关系

```
users (1) ──────────< activities       activities.created_by      = users.id        （管理员创建活动）
users (1) ──────────< registrations    registrations.user_id      = users.id        （学生报名）
activities (1) ─────< registrations    registrations.activity_id  = activities.id   （活动的报名记录）
registrations (1) ── 0..1 checkins     checkins.registration_id   = registrations.id（一条报名至多一次签到）
users (1, admin) ───< checkins         checkins.operator_id       = users.id        （执行签到的管理员）
```

## 3. 表定义

### 3.1 `users` 用户表（负责人 B）

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| id | BIGINT UNSIGNED | 否 | 自增 | 主键 |
| username | VARCHAR(50) | 否 | — | 登录名，3–20 位字母/数字/下划线，唯一 |
| password_hash | VARCHAR(255) | 否 | — | `pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>` |
| real_name | VARCHAR(50) | 否 | — | 姓名/显示名 |
| role | VARCHAR(20) | 否 | `'student'` | `student` / `admin` |
| created_at | DATETIME | 否 | — | 创建时间（应用写入） |
| updated_at | DATETIME | 否 | — | 更新时间（应用写入） |

约束与索引：`PRIMARY KEY (id)`；`UNIQUE KEY uk_users_username (username)`；`CHECK (role IN ('student','admin'))`。

```sql
CREATE TABLE users (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '用户ID',
  username      VARCHAR(50)     NOT NULL COMMENT '登录名（唯一）',
  password_hash VARCHAR(255)    NOT NULL COMMENT 'PBKDF2-SHA256 哈希',
  real_name     VARCHAR(50)     NOT NULL COMMENT '姓名/显示名',
  role          VARCHAR(20)     NOT NULL DEFAULT 'student' COMMENT 'student | admin',
  created_at    DATETIME        NOT NULL COMMENT '创建时间（北京时间）',
  updated_at    DATETIME        NOT NULL COMMENT '更新时间（北京时间）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_users_username (username),
  CONSTRAINT chk_users_role CHECK (role IN ('student','admin'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户表';
```

### 3.2 `activities` 活动表（负责人 A）

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| id | BIGINT UNSIGNED | 否 | 自增 | 主键 |
| title | VARCHAR(100) | 否 | — | 活动标题 |
| description | TEXT | 是 | NULL | 活动详情（≤ 5000 字） |
| location | VARCHAR(200) | 否 | — | 活动地点 |
| start_time | DATETIME | 否 | — | 开始时间 |
| end_time | DATETIME | 否 | — | 结束时间，必须晚于 start_time |
| capacity | INT UNSIGNED | 否 | — | 人数上限，1–100000 |
| status | VARCHAR(20) | 否 | `'draft'` | `draft` / `published` / `cancelled` |
| created_by | BIGINT UNSIGNED | 否 | — | 创建的管理员，FK → users.id |
| created_at | DATETIME | 否 | — | 创建时间 |
| updated_at | DATETIME | 否 | — | 更新时间 |

约束与索引：`PRIMARY KEY (id)`；无唯一键；`KEY idx_activities_status_start_time (status, start_time)`（列表按状态筛选并排序）；`KEY idx_activities_created_by (created_by)`（外键）；`FK created_by → users(id)`；`CHECK (end_time > start_time)`；`CHECK (capacity > 0)`；`CHECK (status IN ('draft','published','cancelled'))`。

不存储 `registered_count`、`is_ended`：前者由 `registrations` 实时计数，后者由 `status` 与 `end_time` 推导。

```sql
CREATE TABLE activities (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '活动ID',
  title       VARCHAR(100)    NOT NULL COMMENT '活动标题',
  description TEXT            NULL     COMMENT '活动详情',
  location    VARCHAR(200)    NOT NULL COMMENT '活动地点',
  start_time  DATETIME        NOT NULL COMMENT '开始时间（北京时间）',
  end_time    DATETIME        NOT NULL COMMENT '结束时间（北京时间）',
  capacity    INT UNSIGNED    NOT NULL COMMENT '人数上限',
  status      VARCHAR(20)     NOT NULL DEFAULT 'draft' COMMENT 'draft | published | cancelled',
  created_by  BIGINT UNSIGNED NOT NULL COMMENT '创建人 users.id',
  created_at  DATETIME        NOT NULL COMMENT '创建时间',
  updated_at  DATETIME        NOT NULL COMMENT '更新时间',
  PRIMARY KEY (id),
  KEY idx_activities_status_start_time (status, start_time),
  KEY idx_activities_created_by (created_by),
  CONSTRAINT fk_activities_created_by FOREIGN KEY (created_by) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT chk_activities_time CHECK (end_time > start_time),
  CONSTRAINT chk_activities_capacity CHECK (capacity > 0),
  CONSTRAINT chk_activities_status CHECK (status IN ('draft','published','cancelled'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='活动表';
```

### 3.3 `registrations` 报名表（负责人 B）

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| id | BIGINT UNSIGNED | 否 | 自增 | 主键 |
| activity_id | BIGINT UNSIGNED | 否 | — | FK → activities.id |
| user_id | BIGINT UNSIGNED | 否 | — | 报名学生，FK → users.id |
| status | VARCHAR(20) | 否 | `'registered'` | `registered` / `cancelled` |
| registered_at | DATETIME | 否 | — | 最近一次报名时间（重新报名时更新） |
| cancelled_at | DATETIME | 是 | NULL | 取消时间；有效报名时为 NULL |
| created_at | DATETIME | 否 | — | 记录首次创建时间 |
| updated_at | DATETIME | 否 | — | 更新时间 |

约束与索引：`PRIMARY KEY (id)`；`UNIQUE KEY uk_registrations_activity_user (activity_id, user_id)`（一个学生在一个活动下只有一行：同时是“重复报名”的最终防线与“取消后重新报名”的依据）；`KEY idx_registrations_user_status (user_id, status)`（我的报名）；`KEY idx_registrations_activity_status (activity_id, status)`（活动名额计数、名单）；两个外键 `RESTRICT`；`CHECK (status IN ('registered','cancelled'))`；业务层保证 `status='registered'` 时 `cancelled_at IS NULL`，`status='cancelled'` 时 `cancelled_at` 非空（不加 CHECK 以减少复杂度）。

```sql
CREATE TABLE registrations (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '报名ID',
  activity_id   BIGINT UNSIGNED NOT NULL COMMENT '活动ID',
  user_id       BIGINT UNSIGNED NOT NULL COMMENT '报名用户ID',
  status        VARCHAR(20)     NOT NULL DEFAULT 'registered' COMMENT 'registered | cancelled',
  registered_at DATETIME        NOT NULL COMMENT '最近一次报名时间',
  cancelled_at  DATETIME        NULL     COMMENT '取消时间',
  created_at    DATETIME        NOT NULL COMMENT '创建时间',
  updated_at    DATETIME        NOT NULL COMMENT '更新时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_registrations_activity_user (activity_id, user_id),
  KEY idx_registrations_user_status (user_id, status),
  KEY idx_registrations_activity_status (activity_id, status),
  CONSTRAINT fk_registrations_activity FOREIGN KEY (activity_id) REFERENCES activities (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_registrations_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT chk_registrations_status CHECK (status IN ('registered','cancelled'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='报名表';
```

### 3.4 `checkins` 签到表（负责人 C）

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| id | BIGINT UNSIGNED | 否 | 自增 | 主键 |
| registration_id | BIGINT UNSIGNED | 否 | — | 对应的报名记录，FK → registrations.id，**唯一** |
| operator_id | BIGINT UNSIGNED | 否 | — | 执行签到的管理员，FK → users.id |
| checkin_time | DATETIME | 否 | — | 签到时间 |
| created_at | DATETIME | 否 | — | 创建时间 |

约束与索引：`PRIMARY KEY (id)`；`UNIQUE KEY uk_checkins_registration (registration_id)`（禁止重复签到的数据库防线）；`KEY idx_checkins_operator (operator_id)`（外键）；两个外键 `RESTRICT`。

不存 `activity_id`、`user_id`：均可由 `registration_id` 连接得到，避免冗余不一致；统计通过 `checkins JOIN registrations` 完成。签到记录不可修改、不可删除（无 `updated_at`）。

```sql
CREATE TABLE checkins (
  id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '签到ID',
  registration_id BIGINT UNSIGNED NOT NULL COMMENT '报名记录ID（唯一）',
  operator_id     BIGINT UNSIGNED NOT NULL COMMENT '签到操作管理员ID',
  checkin_time    DATETIME        NOT NULL COMMENT '签到时间',
  created_at      DATETIME        NOT NULL COMMENT '创建时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_checkins_registration (registration_id),
  KEY idx_checkins_operator (operator_id),
  CONSTRAINT fk_checkins_registration FOREIGN KEY (registration_id) REFERENCES registrations (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_checkins_operator FOREIGN KEY (operator_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='签到表';
```

## 4. 表关联与数据可见性

| 关联 | 基数 | 业务含义 | 删除行为 |
|---|---|---|---|
| users → activities (created_by) | 1 : N | 管理员创建活动 | 用户不可删除，RESTRICT |
| users → registrations (user_id) | 1 : N | 学生报名 | RESTRICT |
| activities → registrations (activity_id) | 1 : N | 活动的报名（含已取消） | 有报名的活动不可删除；业务只允许删草稿 |
| registrations → checkins (registration_id) | 1 : 0..1 | 一次有效报名至多一次签到 | RESTRICT；有签到的报名不可物理删除（业务为软取消且已签到不可取消） |
| users → checkins (operator_id) | 1 : N | 管理员操作签到 | RESTRICT |

模块写入边界：A 只写 `activities`；B 写 `users`、`registrations`；C 只写 `checkins`；三者可只读其他表用于校验/计数/统计。

## 5. 关键事务与一致性规则

全局加锁顺序：**activities → registrations（→ 插入 checkins）**。三个写事务都遵守此顺序，不存在环，因此不会死锁。

### 5.1 报名 `registration_service.register(db, activity_id, user_id)`

```
BEGIN
  activity = SELECT * FROM activities WHERE id=:aid FOR UPDATE        -- 无 → 40401
  if activity.status != 'published'            → 40907
  if now() >= activity.end_time                → 40904
  reg = SELECT * FROM registrations WHERE activity_id=:aid AND user_id=:uid FOR UPDATE
  if reg exists and reg.status == 'registered' → 40902
  cnt = SELECT COUNT(*) FROM registrations WHERE activity_id=:aid AND status='registered'
  if cnt >= activity.capacity                  → 40903
  if reg exists: UPDATE reg SET status='registered', registered_at=now(), cancelled_at=NULL, updated_at=now()
  else:          INSERT reg (activity_id, user_id, 'registered', registered_at=now(), created_at=now(), updated_at=now())
COMMIT
-- 所有报名者都先锁同一条 activities 行，因此同一活动的报名串行化，cnt 不会读到过期值。
-- 兜底：若并发 INSERT 触发 uk_registrations_activity_user 的 IntegrityError，回滚后重新按上述流程判断并返回 40902。
```

### 5.2 取消报名 `registration_service.cancel(db, registration_id, user_id)`

```
BEGIN
  reg = SELECT * FROM registrations WHERE id=:rid FOR UPDATE           -- 无 → 40401
  if reg.user_id != user_id                     → 40301
  if reg.status != 'registered'                 → 40907（该报名已取消）
  activity = SELECT * FROM activities WHERE id=reg.activity_id
  if now() >= activity.end_time                 → 40904
  if EXISTS(SELECT 1 FROM checkins WHERE registration_id=:rid) → 40909
  UPDATE reg SET status='cancelled', cancelled_at=now(), updated_at=now()
COMMIT
-- 只锁报名行、不锁活动行（是全局顺序的子集，不产生环）。
```

### 5.3 签到 `checkin_service.create_checkin(db, registration_id, operator_id)`

```
BEGIN
  reg0 = SELECT activity_id FROM registrations WHERE id=:rid            -- 普通查询；无 → 40401
  activity = SELECT * FROM activities WHERE id=reg0.activity_id FOR UPDATE
  reg = SELECT * FROM registrations WHERE id=:rid FOR UPDATE            -- 无 → 40401
  if reg.status != 'registered'                 → 40906
  if activity.status != 'published'             → 40907
  if now() >= activity.end_time                 → 40904
  if EXISTS(SELECT 1 FROM checkins WHERE registration_id=:rid) → 40905
  INSERT checkins (registration_id, operator_id, checkin_time=now(), created_at=now())
COMMIT
-- 先锁活动行再锁报名行，与报名事务顺序一致。
-- 兜底：IntegrityError on uk_checkins_registration → 回滚并返回 40905。
```

三者都在 `FOR UPDATE` 锁内完成“检查 + 写入”，保证：有效报名数永不超过 `capacity`；同一报名至多一条签到；已签到记录不会被取消。

## 6. 统计查询口径（`stats_service`）

```sql
-- 单活动
SELECT COUNT(*) FROM registrations WHERE activity_id=:aid AND status='registered';   -- registered_count
SELECT COUNT(*) FROM registrations WHERE activity_id=:aid AND status='cancelled';    -- cancelled_count
SELECT COUNT(*) FROM checkins c JOIN registrations r ON c.registration_id = r.id
 WHERE r.activity_id=:aid AND r.status='registered';                                 -- checked_in_count
-- not_checked_in_count = registered_count - checked_in_count
-- checkin_rate = round(checked_in_count * 100.0 / registered_count, 2) if registered_count else 0.0

-- 总览
-- activity_total / draft_count / published_count / cancelled_count：按 activities.status 分组计数
-- registration_total：registrations.status='registered' 总数；checkin_total：checkins 总数
-- overall_checkin_rate：checkin_total / registration_total * 100（分母 0 时为 0.0）
-- top_activities：取 status != 'draft' 按 created_at DESC, id DESC 的前 5 个活动，逐个计算上述指标，
--                 再按 registered_count DESC, activity_id ASC 排序
```

不变量：`checked_in_count ≤ registered_count`（因为已签到不可取消，且只有有效报名可签到）。单元测试须断言该不变量。

## 7. 种子数据（`backend/app/db/seed.py` 与 `frontend/src/mock/db.js` 对齐）

时间全部相对“当前时间”生成，保证任何时候执行都可演示（记 `now` 为执行时刻）：

| 表 | ID | 数据 |
|---|---|---|
| users | 1 | `admin` / `Admin@123456` / `系统管理员` / `admin` |
| users | 2 | `student1` / `Student@123456` / `张三` / `student` |
| users | 3 | `student2` / `Student@123456` / `李四` / `student` |
| users | 4 | `student3` / `Student@123456` / `王五` / `student` |
| activities | 1 | `社团招新宣讲会`，`draft`，开始 now+5 天，结束 now+5 天+2h，capacity 100，location `大学生活动中心 101`，created_by 1 |
| activities | 2 | `校园歌手大赛初赛`，`published`，开始 now+2 天，结束 now+2 天+3h，capacity 3（便于演示满员），location `大学生活动中心 201`，created_by 1 |
| activities | 3 | `秋季篮球联赛`，`published`，开始 now−3 天，结束 now−1 天（已结束），capacity 20，location `东区篮球场`，created_by 1 |
| activities | 4 | `电影放映夜`，`cancelled`，开始 now+1 天，结束 now+1 天+2h，capacity 50，location `图书馆报告厅`，created_by 1 |
| registrations | 1 | activity 2, user 2（student1）, `registered`, registered_at now−1 天 |
| registrations | 2 | activity 2, user 3（student2）, `registered`, registered_at now−1 天 |
| registrations | 3 | activity 2, user 4（student3）, `cancelled`, registered_at now−2 天, cancelled_at now−1 天（演示“重新报名”只剩 1 个名额） |
| registrations | 4 | activity 3, user 2, `registered`（已结束活动） |
| checkins | 1 | registration 1, operator 1, checkin_time now−2h（活动 2 已有 1 人签到：已报名 2 / 已签到 1 / 签到率 50.0） |
| checkins | 2 | registration 4, operator 1, checkin_time now−2 天 |

种子脚本会先清空四张表再写入（`SET FOREIGN_KEY_CHECKS=0; TRUNCATE ...`），仅用于开发/测试库；`APP_ENV=production` 时拒绝执行。

## 8. 结构变更流程（无 Alembic）

开发期修改表结构：① 同一 PR 中修改 `DATABASE.md` + 对应的 `models/*.py` + 受影响 service/schema；② PR 描述注明“需要重建表”；③ 合并后各人（及 B 在统一测试库）执行 `python -m app.db.seed` 重建并重灌种子数据；④ 同步 `mock/db.js`。D5 功能冻结后不再变更表结构。
