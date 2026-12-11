# ShiShi 食拾数据库设计答辩讲解文档

## 系统背景与部署架构

食拾把收藏食谱、核对冰箱库存、制定饮食计划、生成采购清单和记录下厨串在一起。用户可以改进现行配方，同时回看上次下厨所用的版本。食光月历则回答两个不同的问题：这个月做了几餐，有几天开了火。

实验三使用 openGauss 7.0.0 LTS Lite。浏览器里的 Vue 通过 HTTP 调用 API，请求由 Caddy 转给应用容器内的 FastAPI，后端通过 SQLAlchemy 和 openGauss 7.0.0 官方 Python 驱动，经 Unix socket 连接同机宿主机上的 `shishi-opengauss.service`，数据库为 `shishi_lab`。Caddy 同时代理前端页面。Compose 覆盖配置选择 openGauss 应用镜像，挂载 socket、只读密码文件和原媒体目录。图片文件留在媒体目录，记录只保存路径或 URL。

本工作树 `codex/database-defense-prep` 基于 `main` 的 `6efe3c6`，采用 SQLite。openGauss 设计取自只读参考工作树 `E:/co/ShiShi-cooking-stats` 的实验三实现和部署记录。本文的线上部署描述来自该记录，现场以健康检查和系统目录为准。

## E-R 概念模型

图中的线表示应用能识别的归属、引用或映射。食谱引用和标签引用可能因删除而消失，历史下厨正文仍可独立读取。

```mermaid
erDiagram
    accTitle: 食拾核心业务关系
    accDescr: 展示账号归属、标签引用、下厨记录与评估的概念关系。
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
    cooking_recipe_instances |o..o{ cooking_dishes : "可共享 dish_key"
```

当前 DDL 没有声明外键。包括 `tags.group_id` 在内，多数跨表关系由应用查询和校验维护。图中的可空食谱和分组所有者兼容未认领的旧数据。数据库直接保证主键、唯一、非空、难度范围，以及下述删除触发器的清理行为。

## 13 张业务表与 56 列

列按 openGauss 参考 DDL 的声明顺序列出。主键外允许为空的字段为 `recipes.user_id`、`recipes.source`、`tag_groups.user_id`、`cooking_sessions.completed_at`、`quest_assessments.recipe_id`。正文、日期和时间列使用 `TEXT`。三个数值 ID 使用 `SERIAL`，两个排序列使用 `BIGSERIAL NOT NULL`。SQLite 有同样的 13 张表与 54 列，省去两个 `position`，目录按 `rowid` 读取。SQLite 的账号和餐次 ID 使用 `INTEGER PRIMARY KEY AUTOINCREMENT`，食谱用 `INTEGER PRIMARY KEY`。

| 分组 | 表（列数） | 全部列 | 主键与其他关键约束 | 用途 |
| --- | --- | --- | --- | --- |
| 账号与会话 | `users`（4） | `id, username, password_hash, created_at` | PK `id`，UNIQUE `username` | 网站账号与加盐密码哈希 |
| 账号与会话 | `sessions`（4） | `token_hash, user_id, created_at, expires_at` | PK `token_hash` | 记录登录令牌摘要和有效期 |
| 食谱与分类 | `recipes`（4） | `id, user_id, source, body` | PK `id`，UNIQUE `(user_id, source)` | 按账号收藏与编辑食谱 |
| 食谱与分类 | `tag_groups`（4） | `id, user_id, name, position` | PK `id`，UNIQUE `(user_id, name)` | 用户标签分组与显示顺序 |
| 食谱与分类 | `tags`（4） | `id, group_id, name, position` | PK `id`，UNIQUE `(group_id, name)` | 分组内的稳定标签目录 |
| 日常计划 | `settings`（2） | `key, body` | PK `key` | 冰箱及其他按键组织的文档 |
| 日常计划 | `shopping`（2） | `user_id, body` | PK `user_id` | 每账号一份采购清单 |
| 日常计划 | `meal_plan`（4） | `user_id, week, body, updated_at` | PK `(user_id, week)` | 每账号每周一份计划 |
| 下厨与评估 | `cooking_sessions`（11） | `id, user_id, number, client_id, version, state, cooked_on, started_at, completed_at, updated_at, body` | PK `id`，UNIQUE `(user_id, client_id)`、`(user_id, number)` | 一餐一行，记录版本、状态、日期和历史正文 |
| 下厨与评估 | `cooking_dishes`（3） | `user_id, dish_key, status` | PK `(user_id, dish_key)` | 用户对菜品的跨餐标记 |
| 下厨与评估 | `cooking_uploads`（2） | `user_id, url` | PK `(user_id, url)` | 校验下厨照片归属 |
| 下厨与评估 | `cooking_recipe_instances`（3） | `user_id, recipe_id, instance_key` | PK `(user_id, recipe_id)`，UNIQUE `instance_key` | 服务器分配的食谱实例身份 |
| 下厨与评估 | `quest_assessments`（9） | `id, user_id, stage_id, recipe_id, fingerprint, snapshot, difficulty, reason, created_at` | PK `id`，CHECK `difficulty BETWEEN 1 AND 3`，索引 `quest_assessments_user(user_id)` | 关卡评估绑定菜谱语义指纹和评估快照 |

按组计数为 8、12、8、28 列，合计 56。食谱来源为空可重复保存，手写食谱通常走这条路径。标签改名改目录行，食谱通过正文 `tag_ids` 仍能解析。

## 数据结构与两层快照

把经常参与筛选、去重或归属校验的字段放到关系列，例如 `user_id`、`source`、`state` 和 `cooked_on`。食材数组、步骤配图、来源原文、整餐的多道菜等嵌套数据存在 JSON 文本里，可成组写回，也便于在两个数据库间搬运。应用承担结构校验、引用维护和版本迁移，数据库无法直接约束 JSON 内部关系。对内部字段做横向分析时，需要解析正文或将稳定的查询字段提升为列。

V2 的食材、步骤和标签使用稳定 ID。步骤自己的图片和正文一起保存，下厨进度使用步骤 ID，调整顺序时这些引用可以保留。食谱行的整数 ID 和这些文档内 ID 处在不同层次。

- **原版快照**放在 `recipes.body.original_snapshot.recipe`。导入形成原始稿，手写或旧版迁移也可生成各自类型的基线。外层记录 `kind`、`captured_at`，正常编辑沿用旧快照。它回答「刚导入或第一次保存时是什么样」。
- **餐次快照**于开始下厨时载入当时有效的食谱，保存到 `cooking_sessions.body.dishes[].snapshot`。完成时沿用这份内容并记录结果和心得。之后编辑或删除食谱，历史页仍读餐次正文。它回答「这一餐实际照哪一版做」。
- **菜品标记** `cooking_dishes` 以 `(user_id, dish_key)` 单独保存用户标记。餐次正文的 `dishes[]` 保存这一餐的每道菜、结果、心得、照片与完成步骤，成就汇总以有效完成记录派生。
- **冰箱**使用 `settings.key = '<user_id>:fridge'`。正文包含 `categories` 和 `items` 等数据，条目通过 `category_id` 归类，记录名称、数量、单位、存放位置和状态。应用按账号构造键，按文档读写。

## 完整性、并发与权限

- 联合主键把「每用户每周」「每用户每菜」「每用户每个上传 URL」变成数据库可执行的规则。下厨创建用 `(user_id, client_id)` 识别重试，用 `(user_id, number)` 保证账号内餐次编号唯一。状态、菜品标记、版本正整数、日期有效性由应用校验，物理 `CHECK` 是评估难度 1 至 3。
- 编辑、完成、撤回在写事务里先序列化，再读归属和当前版本、校验请求版本、递增 `version`，并一并回写关系列与正文。SQLite 用 `BEGIN IMMEDIATE`，实验三用 `LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE` 协调采用同一写锁的路径。版本冲突返回 409，状态切换已达目标时可直接返回当前记录。完成需要确认各菜结果且有至少一道实际尝试。进行中可完成或撤回，已完成可撤回，撤回后不能重新完成。
- 食谱删除后，`purge_cooking_recipe_instance` 与 `purge_quest_assessments_recipe` 按旧行的账号和食谱 ID 清映射及评估。账号删除后，`purge_cooking_user_instances`、`purge_cooking`、`purge_quest_assessments_user` 清下厨和评估关联。其他账号数据由 `recipe_store.purge_user` 显式删除。实验三用 PL/pgSQL 函数实现逐行 `AFTER DELETE` 清理，SQLite 使用触发器正文执行同样的清理 SQL。
- 应用层以 Bearer 会话解析用户，并在业务读写中匹配 `user_id`，越权资源按 404 处理。密码用加盐 scrypt，令牌存 SHA-256 摘要。数据库层以应用专用登录角色和同名 schema 隔离业务对象，普通账号通过 API 使用各自的数据。用户间隔离依赖应用条件，DDL 未设置数据库行级策略。

### 食光月历

```sql
SELECT COUNT(*) AS meals, COUNT(DISTINCT cooked_on) AS cooked_days
FROM cooking_sessions
WHERE user_id = :user_id AND state = 'completed'
  AND cooked_on BETWEEN :first_day AND :last_day;
```

实验三的 `GET /api/cooking-stats?month=YYYY-MM` 校验月份后算出首末日，调用 `cooking_store.monthly_counts`。先用账号、完成状态和含首末日的日期区间筛选，再计行数和不同的日期数。对于应用校验的 ISO 日期文本，字典序和日期序一致。同一天两餐是 2 餐、1 天，撤回其中一餐是 1 餐、1 天。SQLite main 未包含该统计端点，本地验证在 SQLite 上执行相同的聚合 SQL。

## 迁移和部署排错

1. **认证**。标准 PostgreSQL psycopg2 实测无法与该服务完成 SASL SHA-256 认证，Unix peer 映射尝试也未完成握手。更换校验过 SHA-256 文件摘要的 openGauss 7.0.0 官方 Python 驱动并保留服务认证策略，SQLAlchemy 自定义方言读取协议版本，`extras` 需要 NumPy。
2. **隔离动态库**。官方驱动目录整套加入 `LD_LIBRARY_PATH` 会让其旧 OpenSSL 抢先被加载，Python `ssl` 因而失败。只暴露 openGauss `libpq` 与其 `_gauss` 依赖，OpenSSL 仍由容器提供。应用还需要同名 schema，因为数据库所有者在现场配置下对 `public` 无建表权限。
3. **静态快照和事务**。通过 SQLite 在线 backup API 取得一致快照，迁移脚本用 `mode=ro&immutable=1` 读取。这样能避开直接读只读挂载上活跃 WAL 库的旁路文件问题。先检查 `PRAGMA integrity_check`、未映射表和空目标，再按清单显式列名分批复制、逐表比对行数，所有行写入在同一目标事务内。脚本允许旧源缺表时跳过，因此完整迁移还要核对 13 张源表和目标表。原媒体目录单独保留。
4. **对齐序列**。显式插入 ID 后，脚本为 `users`、`recipes`、`cooking_sessions` 对齐序列，非空设为最大 ID 且标为已调用，空表设为 1 且标为未调用。两张标签表的 `position` 由目标默认生成。日常插入通过 `RETURNING id` 拿到本次生成的 ID，SQLite 用 `lastrowid`。
5. **备份与回滚**。用 `gs_dump -Fc -f` 生成归档，`gs_restore -l` 核对 13 项表数据目录。真正恢复应先进入独立空库，校验表数、行数和业务数据。切换时保留原 SQLite 快照、原镜像标签 `shishi-sqlite:before-opengauss` 和媒体。回滚前停止写入并备份 openGauss，再用基础 Compose 和原镜像回到切换基线，切换后的新增数据单独对账回迁。现有 SQLite 备份脚本仍针对旧库，openGauss 定期备份需要单独接入。

## 常见追问

1. **为什么食材和步骤没拆成子表？** 主要读写路径按食谱整份操作，文档能保持排序、配图和快照。需要跨食谱统计时，独立关系表或可索引字段会更合适。
2. **同一链接别人可以收藏吗？** 可以。唯一范围是 `(user_id, source)`。同一用户的相同非空来源冲突，另一个用户的账号键不同。
3. **应用知道用户 ID，数据库就自动防越权了吗？** 数据库角色保护 schema。站内用户之间的隔离由 API 查询的账号条件执行。
4. **删了食谱为什么还能回看历史？** 餐次正文已保存独立快照。触发器只清除随食谱失效的实例映射和评估。
5. **并发提交如何避免覆盖？** 写事务先拿约定的锁，再读版本和校验。旧版本请求得到 409，成功请求更新版本和正文。
6. **两种快照会不会总是一样？** 可能一样。导入后先改配方再开始下厨时，原版仍是导入稿，餐次保留开始时的已编辑稿。
7. **月历为什么给两个数字？** 餐数按完成记录计数，开火天数按完成记录日期去重。撤回最后一餐时，该日才退出开火日期集合。
8. **数据库能拒绝非法状态和难度吗？** 难度有 1 至 3 的 `CHECK`，合法状态和状态转换由 API 校验。
9. **为什么迁移后还要设序列？** 保留原 ID 插入通常绕过默认序列。对齐后新增才从安全位置生成，`RETURNING` 直接取得插入 ID。
10. **看到目录清单就证明能恢复吗？** 它证明归档目录可读取、预期条目存在。恢复能力要在独立库实际还原并核对业务记录。

## 目前的不足与演进

账号前缀与 JSON 引用主要由应用维护。高频引用可逐步提升为关系列，并只对生命周期确实耦合的对象考虑外键。历史快照继续保留独立语义。并发量上来以后，可以评估把全局写入协调缩小到账号级或记录级，并使用条件版本更新。月历数据变大时先看执行计划，再评估 `(user_id, state, cooked_on)` 复合索引。现有日期用规范化文本保存，若需要更丰富的时区和日期运算，可逐步引入原生日期类型。备份方面应补齐 openGauss 定期备份、媒体同步备份和恢复演练。

## 核对来源

- 当前基线的表和业务逻辑见 [auth.py](../backend/auth.py)、[recipe_store.py](../backend/recipe_store.py)、[cooking_store.py](../backend/cooking_store.py)、[quest_assessments.py](../backend/quest_assessments.py) 与 [食谱格式](recipe-format.md)。
- 实验三参考工作树中的 `backend/database.py`、`backend/recipe_store.py`、`backend/cooking_store.py`、`backend/quest_assessments.py`、`deploy/migrate_sqlite_to_opengauss.py`、`docs/opengauss-deployment-notes.md`、`docs/shishi-experiment3-defense.md` 和 `docs/shishi-experiment3-defense-plan.md` 对应实现、迁移和部署历史。
