# ShiShi 食拾数据库设计答辩讲解文档（个人备考完整版）

> **文档定位**：供答辩人彻底吃透项目底层逻辑的完整底稿。每节先给**技术事实**，再给**通俗理解与口述要点**。  
> **给老师看屏幕**请使用同目录的图文展示版：`docs/database-architecture-showcase.md`；**工位现场提词**请使用 `docs/database-defense-cheatsheet.md`。

---

## 一、系统背景与部署架构

食拾把收藏食谱、管理冰箱库存、制定每周饮食计划、生成采购清单和记录下厨串在一起。数据库要回答三个核心业务问题：
1. **这份食谱归谁？**（多账号隔离与来源去重）
2. **那一餐实际照着哪一版食谱做？**（食谱迭代与历史快照隔离）
3. **这个月做了几餐、开了几天火？**（按日期和状态实时聚合）

**线上部署链路（实验三 openGauss 7.0.0 LTS Lite）**：
- 浏览器（Vue 前端）→ Caddy 反向代理容器 → FastAPI 应用容器（SQLAlchemy + openGauss 7.0.0 官方 Python 驱动）→ 本机 Unix Domain Socket（`/run/shishi-opengauss`，端口 `15432`）→ 宿主机独立服务 `shishi-opengauss.service`（库 `shishi_lab`，角色与 Schema 均为 `shishi_lab_app`）。
- 图片文件存在宿主机挂载的媒体目录，数据库内只保存路径/URL 与归属记录。
- **版本差异诚实说明**：仓库 `main` 基线默认使用 SQLite（13 张表、54 列）；实验三线上环境已迁移至 openGauss 7.0.0（同样 13 张表、56 列，多出 `tag_groups.position` 与 `tags.position` 两个排序列，SQLite 端按 `rowid` 排序）。

---

## 二、E-R 概念模型与 13 张业务表全览

```mermaid
erDiagram
    users ||..o{ sessions : "登录会话"
    users |o..o{ recipes : "食谱归属"
    users |o..o{ tag_groups : "分组归属"
    tag_groups ||..o{ tags : "分组包含"
    recipes }o..o{ tags : "正文 tag_ids"
    users ||..o{ settings : "键前缀"
    users ||..o| shopping : "采购清单"
    users ||..o{ meal_plan : "每周计划"
    users ||..o{ cooking_sessions : "下厨餐次"
    users ||..o{ cooking_dishes : "菜品标记"
    users ||..o{ cooking_uploads : "上传归属"
    users ||..o{ cooking_recipe_instances : "实例映射"
    users ||..o{ quest_assessments : "难度评估"
    recipes |o..o{ quest_assessments : "可选食谱引用"
    recipes ||..o| cooking_recipe_instances : "食谱实例"
    recipes }o..o{ cooking_sessions : "正文菜品快照"
```

> **重要边界**：当前 DDL **没有声明物理外键**。跨表归属校验与 JSON 内部引用由应用层维护；数据库层直接强制保证主键、唯一约束、非空、CHECK 检查约束以及 5 个 `AFTER DELETE` 触发器的清理行为。

### 13 张业务表与 56 列明细（按 openGauss 实验三 DDL）

| 分组 | 表名（列数） | 全部列 | 主键与其他物理约束 | 职责说明 |
| :--- | :--- | :--- | :--- | :--- |
| **账号与会话** | `users`（4） | `id, username, password_hash, created_at` | PK `id` (`SERIAL`)，`UNIQUE(username)` | 账号与加盐 scrypt 密码哈希 |
| | `sessions`（4） | `token_hash, user_id, created_at, expires_at` | PK `token_hash` | 登录令牌 SHA-256 摘要、归属与有效期 |
| **食谱与分类** | `recipes`（4） | `id, user_id, source, body` | PK `id` (`SERIAL`)，`UNIQUE(user_id, source)` | 账号收藏的食谱、来源去重键与 V2 正文 |
| | `tag_groups`（4） | `id, user_id, name, position` | PK `id`，`UNIQUE(user_id, name)` | 标签分组与排序位（`BIGSERIAL`） |
| | `tags`（4） | `id, group_id, name, position` | PK `id`，`UNIQUE(group_id, name)` | 稳定标签目录，支持改名不失效 |
| **日常计划** | `settings`（2） | `key, body` | PK `key` | 以 `<user_id>:fridge` 等键存储冰箱文档与个人设置 |
| | `shopping`（2） | `user_id, body` | PK `user_id` | 每个账号一份当前采购清单 |
| | `meal_plan`（4） | `user_id, week, body, updated_at` | 联合主键 `(user_id, week)` | 每个账号同一周只有一份饮食计划 |
| **下厨与评估** | `cooking_sessions`（11） | `id, user_id, number, client_id, version, state, cooked_on, started_at, completed_at, updated_at, body` | PK `id` (`SERIAL`)，`UNIQUE(user_id, client_id)`、`UNIQUE(user_id, number)` | 一餐一行，独立列存状态/日期/版本，正文存多菜快照 |
| | `cooking_dishes`（3） | `user_id, dish_key, status` | 联合主键 `(user_id, dish_key)` | 用户对某道菜的跨餐状态标记 |
| | `cooking_uploads`（2） | `user_id, url` | 联合主键 `(user_id, url)` | 校验下厨照片归属 |
| | `cooking_recipe_instances`（3） | `user_id, recipe_id, instance_key` | 联合主键 `(user_id, recipe_id)`，`UNIQUE(instance_key)` | 食谱与下厨系统菜品实例的稳定映射 |
| | `quest_assessments`（9） | `id, user_id, stage_id, recipe_id, fingerprint, snapshot, difficulty, reason, created_at` | PK `id`，`CHECK(difficulty BETWEEN 1 AND 3)`，索引 `quest_assessments_user(user_id)` | 难度评估、语义指纹与评估快照 |

---

## 三、核心数据结构与两层快照（怎么理解、怎么讲）

### 1. 为什么用「关系列 + JSON 混合存储」？
- **独立关系列**放经常用于**定位、归属、去重、并发和统计**的字段：`id`、`user_id`、`source`、`state`、`cooked_on`、`version`。
- **JSON 正文（`TEXT` 列）**放每次**整份读写**的嵌套内容：食材数组、步骤与步骤配图、多菜餐次快照、冰箱分类与库存（存在 `settings` 表 `<user_id>:fridge` 中）。
- **优缺点权衡**：整份食谱与快照读写直接、调整步骤顺序不丢配图；代价是数据库无法直接约束 JSON 内部字段，跨全库按食材做聚合分析时需解析正文。

### 2. V2 食谱稳定 ID
- 食材、步骤、标签都有各自稳定的内部 ID。
- **位置决定显示顺序，ID 决定身份归属**：拖动步骤顺序时，步骤配图和下厨打卡进度跟着步骤 ID 走不会错位；标签重命名时改 `tags.name`，食谱正文引用的 `tag_ids` 自动显示新名称。

### 3. 两层快照隔离（答辩核心亮点）
- **原版快照（`recipes.body.original_snapshot`）**：回答**「刚导入或首次保存时是什么样」**，后续正常编辑食谱不会覆盖它。
- **餐次快照（`cooking_sessions.body.dishes[].snapshot`）**：回答**「那一餐实际照着哪一版做」**。开始下厨时深拷贝当时的食谱写入餐次正文；哪怕之后把食谱里的「鸡蛋 2 个」改成「3 个」甚至删掉食谱，历史下厨记录依然完整保留当时用的「2 个」。
- **`cooking_dishes` vs `cooking_sessions.body.dishes`**：前者只存账号对某道菜的跨餐状态标记；每餐实际做了哪些菜、心得、照片、步骤进度都在后者的 `body` 里。

---

## 四、完整性约束、事务并发、触发器、两层权限与月历统计

### 1. 四类核心机制（大白话记忆：编号、防重复、防乱填、清垃圾）
- **主键 / 联合主键（编号）**：`id` 定位单行；`meal_plan(user_id, week)` 约束一人一周一份计划；`cooking_uploads(user_id, url)` 绑定照片归属。
- **唯一约束（防重复）**：`recipes(user_id, source)` 让同一用户不重复收藏同一来源链接，但不同用户可以各自收藏；`cooking_sessions(user_id, client_id)` 防重复提交；`(user_id, number)` 保证账号内餐次编号唯一。
- **CHECK 约束（防乱填）**：`quest_assessments.difficulty` 限定在 `1..3`，非法值由 openGauss 直接拒收。
- **触发器（删后清垃圾）**：在 `recipes` 和 `users` 上配置了 5 个行级 `AFTER DELETE` 触发器（openGauss 用 PL/pgSQL 实现）。例如删食谱后，`purge_cooking_recipe_instance` 和 `purge_quest_assessments_recipe` 自动清掉失效映射和难度评估，但**刻意不删 `cooking_sessions`**，保护历史快照。

### 2. 事务与版本号并发控制（像「银行转账」）
- 编辑、完成、撤回下厨记录时，后端在**同一个写事务**内先加锁序列化、核对归属和请求 `version`，然后递增版本号并**同步回写独立列（`state`、`cooked_on`、`version`）与 JSON 正文（`body`）**——保证要么全部成功、要么全部回滚，不会只改一半。
- 若两个页面同时打开同一餐（都是 `version = 1`），先提交的把版本升为 `2`，后提交的仍带 `1` 时会被直接拦截返回 **`409 Conflict`**，防止旧页面覆盖新数据。

### 3. 两层权限管理（讲透原理，不怕深挖）
- **第一层：网站用户层（普通用户之间的数据隔离）**
  - **密码加盐哈希与核对原理**：注册时不存明文，而是把 `用户密码 + 随机盐` 经单向 `scrypt` 算法搅成不可逆乱码，按 **`算法 $ 盐 $ 乱码`** 拼接存入 `users.password_hash`。下次登录时，取出该字段拆出“盐”，把刚输入的密码加上同一撮盐再搅一次，对比乱码一致即放行。盐不是密钥，用于保证相同密码产生不同乱码、抵御彩虹表撞库。
  - **会话（`sessions` 表，像「游乐园手环」）**：登录成功后发随机令牌（Bearer Token）给浏览器，`sessions` 表只存令牌的 SHA-256 摘要、`user_id` 和过期时间 `expires_at`。未带有效令牌访问个人接口返回 **`401`**。
  - **防越权**：所有查、改、删 SQL 强制绑定 `user_id = 当前会话用户`，猜到别人的食谱 ID 也查不到、改不了，统一返回 **`404`**。
- **第二层：数据库层（openGauss 角色与 Schema 隔离）**
  - 区分**人的账号**（`users` 表）和**程序的账号**（`shishi_lab_app`）。
  - 网站后端不用数据库超级管理员，而是通过专用小权限角色 `shishi_lab_app` 和同名专用 Schema `shishi_lab_app`（不碰 `public`）访问这 13 张表，经宿主机 Unix Socket + 只读密码文件连接，数据库不对公网开放端口。

### 4. 食光月历聚合查询（两道数数题）
```sql
SELECT COUNT(*) AS meals,
       COUNT(DISTINCT cooked_on) AS cooked_days
FROM cooking_sessions
WHERE user_id = :user_id
  AND state = 'completed'
  AND cooked_on BETWEEN :first_day AND :last_day;
```
- `cooked_on` 专门存“哪一天做的”（如 `2026-12-11`），便于按天去重。
- `COUNT(*)` 数完成餐次，`COUNT(DISTINCT cooked_on)` 对日期去重数开火天数。
- 同一天完成 2 餐 → **2 餐、1 天**；撤回其中 1 餐后该行状态变为 `withdrawn`（记录留存方便追溯），重新查询 → **1 餐、1 天**。

---

## 五、SQLite → openGauss 7.0.0 迁移与排错亮点

1. **驱动与 SHA-256 认证适配**：标准 `psycopg2` 无法完成 openGauss 的 SHA-256 SASL 认证，切换为 openGauss 7.0.0 官方 Python 驱动，保留数据库原有安全认证策略。
2. **动态库隔离（解决 OpenSSL 冲突）**：官方驱动自带旧版 OpenSSL，直接把整套目录加入 `LD_LIBRARY_PATH` 会冲坏容器内 Python 的 `ssl` 模块；最终只单独暴露连接必需的 `libpq` 与 `_gauss` 依赖，让 Python 继续用容器自带 OpenSSL。
3. **只读一致快照 + 单事务 13 表迁移**：通过 SQLite 在线 backup API 生成静态快照（避免 WAL 模式下只读挂载失败），经 `PRAGMA integrity_check` 与空表检查后，在单个目标事务内逐表复制并核对全部 13 张表的行数一致。
4. **保留历史 ID、序列对齐与 `RETURNING id`**：迁移时带着历史主键插入（绕过了自增“叫号机”），迁完后把 `users`、`recipes`、`cooking_sessions` 的 `SERIAL` 序列拨到各表最大 ID 防止新数据主键冲突；日常新增主键获取从 SQLite 的 `lastrowid` 改为 openGauss 的 `INSERT ... RETURNING id`。
5. **备份校验与回滚预案**：使用 `gs_dump -Fc -f` 备份并通过 `gs_restore -l` 核验全部 13 项 `TABLE DATA`；保留切换前 SQLite 快照与原镜像作为回滚基线，恢复演练在独立空库验证后再切流量。

---

## 六、老师高频追问 Q&A（10 题速答）

1. **为什么只有 13 张表，食材和步骤没拆表？**
   主要路径按食谱整份读写，JSON 能自然保住步骤顺序、配图绑定和双层快照；代价是跨全库按食材统计要解析正文，这是针对当前业务场景做的权衡。
2. **为什么没建物理外键？**
   业务概念上有关联，当前实现用应用层校验维护归属、用 `AFTER DELETE` 触发器清理失效关联表；后续可对生命周期强耦合的对象渐进补齐外键，历史快照保持独立。
3. **别人能收藏和我一样的链接吗？**
   可以。唯一约束是复合的 `UNIQUE(user_id, source)`，只拦同一用户重复收藏同一非空来源，不同用户互不影响。
4. **删了食谱，历史下厨记录还能看吗？**
   能。开始下厨时已把当时食谱深拷贝进 `cooking_sessions.body` 快照，触发器只清失效的映射表和难度评估表，不删历史餐次。
5. **两个页面同时改同一顿饭怎么办？**
   写事务内校验请求 `version`，版本不匹配直接返回 `409 Conflict`，避免旧页面覆盖新提交。
6. **密码加盐后的“盐”明文存在旁边安全吗？**
   安全。盐不是秘密密钥，作用是让相同密码搅出不同乱码并防彩虹表批量撞库；算法单向不可逆，知道盐也推不出原密码。
7. **月历怎么区分“餐数”和“开火天数”？**
   `COUNT(*)` 统计 `state = 'completed'` 的总行数，`COUNT(DISTINCT cooked_on)` 对日期去重统计实际开火天数；撤回后状态变 `withdrawn` 即退出统计。
8. **你们做了哪些权限控制？**
   两层：应用层靠加盐哈希、会话令牌（401 拦截）和 SQL 绑定 `user_id`（404 防越权）；数据库层用专用小权限角色与同名 Schema `shishi_lab_app`，经本机 Unix Socket 连接，不暴露公网端口。
9. **迁到 openGauss 最具体的坑是什么？**
   标准 `psycopg2` 过不了 SHA-256 认证换了官方驱动，并隔离了驱动自带的旧 OpenSSL；迁移保留旧 ID 后重置了 3 张自增表的序列，插入改用 `RETURNING id`。
10. **当前还有哪些不足？**
    一是跨食谱食材分析目前需解析 JSON，未来高频统计维度可关系化并补强复合索引 `(user_id, state, cooked_on)`；二是已有首份 `gs_dump` 归档，但定时备份脚本仍沿用旧 SQLite，后续需统一切到 openGauss 定期备份并做独立库恢复演练。
