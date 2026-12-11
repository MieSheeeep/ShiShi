# 食拾（ShiShi）数据库系统设计与实现

> **课程实验**：数据库应用实践（openGauss 7.0.0 LTS Lite）  
> **系统定位**：面向个人与家庭的多用户食谱管理、备菜采购与下厨记录系统  
> **数据规模**：13 张业务表 · 56 个字段 · 21 项物理约束 · 5 个 `AFTER DELETE` 清理触发器

---

## 一、系统总体架构

系统采用前后端分离的 B/S 架构，部署于单台云服务器。前端由 Vue 构建，通过 Caddy 反向代理访问 FastAPI 后端；后端经由 SQLAlchemy 与 openGauss 7.0.0 官方 Python 驱动，通过 Unix Domain Socket 连接宿主机独立运行的 `openGauss 7.0.0 LTS Lite` 数据库服务。图片等二进制媒体文件存储于挂载目录，数据库内保存规范化路径引用。

```mermaid
flowchart LR
    U["浏览器 · Vue 前端"] -->|"HTTPS"| C["Caddy 反向代理"]
    C -->|"HTTP API"| F["FastAPI 应用容器"]
    F -->|"SQLAlchemy + openGauss 7.0.0 驱动<br/>Unix Socket"| DB[("openGauss 7.0.0 LTS Lite<br/>库: shishi_lab · Schema: shishi_lab_app")]
    F -->|"图片读写"| M[("媒体文件存储目录")]
```

---

## 二、业务概念模型（E-R 模型）

数据模型围绕 **账号（`users`）— 食谱（`recipes`）— 下厨餐次（`cooking_sessions`）** 三条主干展开，支撑多用户隔离、标签分类、周饮食计划、采购清单与下厨统计。

```mermaid
erDiagram
    users ||--o{ sessions : "持有登录会话"
    users ||--o{ recipes : "收藏与编辑"
    users ||--o{ tag_groups : "管理标签分组"
    tag_groups ||--o{ tags : "包含标签"
    recipes }o--o{ tags : "按 tag_ids 关联"
    users ||--o{ settings : "账号配置与冰箱"
    users ||--o| shopping : "当前采购清单"
    users ||--o{ meal_plan : "按周饮食计划"
    users ||--o{ cooking_sessions : "记录下厨餐次"
    users ||--o{ cooking_dishes : "菜品状态标记"
    users ||--o{ cooking_uploads : "照片归属"
    users ||--o{ cooking_recipe_instances : "菜品实例映射"
    users ||--o{ quest_assessments : "难度评估"
    recipes ||--o| cooking_recipe_instances : "食谱实例"
    recipes ||--o{ quest_assessments : "食谱评估"
    recipes }o--o{ cooking_sessions : "餐次菜品快照"
```

> **模型说明**：主键、唯一约束、非空约束与检查约束由 openGauss 直接强制执行；跨表归属校验与 JSON 内部引用（如食谱正文中的 `tag_ids`、餐次正文中的 `dishes`）由应用层维护，部分级联清理由数据库 `AFTER DELETE` 触发器完成。

---

## 三、13 张业务表结构总览

| 业务域 | 表名 | 列数 | 主键与核心约束 | 核心职责 |
| :--- | :--- | :---: | :--- | :--- |
| **账号与会话** | `users` | 4 | PK `id` (`SERIAL`)，`UNIQUE(username)` | 存储账号、加盐 scrypt 密码哈希与创建时间 |
| | `sessions` | 4 | PK `token_hash` | 存储登录令牌 SHA-256 摘要、归属账号与过期时间 |
| **食谱与分类** | `recipes` | 4 | PK `id` (`SERIAL`)，`UNIQUE(user_id, source)` | 存储食谱归属、来源链接去重键与 V2 结构化正文 |
| | `tag_groups` | 4 | PK `id`，`UNIQUE(user_id, name)` | 用户自定义标签分组与排序位（`position`） |
| | `tags` | 4 | PK `id`，`UNIQUE(group_id, name)` | 分组内稳定标签目录，支持重命名而不失效引用 |
| **日常与备菜** | `settings` | 2 | PK `key` | 以 `<user_id>:fridge` 等键存储冰箱分类、库存与个人设置 |
| | `shopping` | 2 | PK `user_id` | 按账号保存当前采购清单及勾选状态 |
| | `meal_plan` | 4 | 联合主键 `(user_id, week)` | 约束每个账号在同一周仅维护一份当前饮食计划 |
| **下厨与评估** | `cooking_sessions` | 11 | PK `id` (`SERIAL`)，`UNIQUE(user_id, client_id)`、`UNIQUE(user_id, number)` | 一餐一行，独立存储状态、下厨日期、版本号及餐次正文 |
| | `cooking_dishes` | 3 | 联合主键 `(user_id, dish_key)` | 记录用户对特定菜品的跨餐次状态标记 |
| | `cooking_uploads` | 2 | 联合主键 `(user_id, url)` | 校验下厨配图资源的账号归属 |
| | `cooking_recipe_instances` | 3 | 联合主键 `(user_id, recipe_id)`，`UNIQUE(instance_key)` | 维护食谱与下厨系统菜品实例的稳定映射 |
| | `quest_assessments` | 9 | PK `id`，`CHECK(difficulty BETWEEN 1 AND 3)`，索引 `quest_assessments_user(user_id)` | 记录食谱难度评估、语义指纹与评估快照 |

---

## 四、四大核心数据库设计

### 1. 关系列 + JSON 混合存储

针对食谱与下厨记录“**检索维度固定、正文内容高度嵌套且整份读写**”的特征，采用混合建模策略：

| 存储位置 | 字段示例 | 设计原因 |
| :--- | :--- | :--- |
| **独立关系列** | `user_id`、`source`、`state`、`cooked_on`、`version` | 承担账号隔离、唯一去重、条件筛选、并发控制与月历聚合统计 |
| **JSON 正文列（`TEXT`）** | `recipes.body`、`cooking_sessions.body`、`settings.body` | 整份读写食材数组、步骤配图、菜品快照与冰箱库存，保持步骤顺序与配图绑定 |

同时，V2 食谱格式为食材、步骤和标签分配**稳定内部 ID**：调整步骤顺序时配图随步骤保留，重命名标签时引用该标签 ID 的食谱自动展示新名称。

---

### 2. 双层快照隔离：食谱可迭代，历史不篡改

系统明确区分**导入原版快照**与**下厨餐次快照**，避免修改食谱破坏历史做饭账本：

```mermaid
flowchart LR
    A["导入 / 创建食谱"] --> B["recipes.body<br/>现行编辑版 + original_snapshot（初始原版）"]
    B -->|"开始下厨：深拷贝当时配方"| C["cooking_sessions.body.dishes<br/>餐次快照（保留做饭当时用量与步骤）"]
    B -->|"后续修改配方：鸡蛋 2个 → 3个"| D["recipes.body 更新为 3个"]
    C -.->|"不受后续修改或删除影响"| E["历史详情仍完整展示 2个"]
```

---

### 3. 完整性约束、事务并发与触发器清理

- **约束防线**：通过联合主键（如 `meal_plan(user_id, week)`）、复合唯一约束（如 `recipes(user_id, source)` 实现“同账号来源去重、跨账号互不干扰”，`cooking_sessions(user_id, client_id)` 防重试重复写入）以及 `CHECK(difficulty BETWEEN 1 AND 3)` 在数据库层拦截非法数据。
- **事务与乐观锁**：下厨记录的编辑、完成与撤回均在同一写事务内执行——校验归属与请求 `version`，递增版本号并同步回写状态列与 JSON 正文；若并发提交旧版本，返回 `409 Conflict` 防止覆盖丢失。
- **触发器自动清理**：在 `recipes` 与 `users` 表上配置 5 个行级 `AFTER DELETE` 触发器（PL/pgSQL 实现）。例如删除食谱时，自动清理 `cooking_recipe_instances` 与 `quest_assessments` 中的失效关联，同时保留已完成餐次中的历史快照。
- **双层访问隔离**：应用层基于 Bearer 会话令牌解析 `user_id` 并在所有读写 SQL 中绑定归属条件；数据库层为应用分配专用登录角色 `shishi_lab_app` 与同名独立 Schema，隔离业务对象。

---

### 4. 食光月历统计查询

`cooking_sessions` 将 `user_id`、`state`、`cooked_on` 抽为独立关系列，月历统计由 openGauss 直接完成筛选与去重聚合：

```sql
SELECT COUNT(*) AS meals,
       COUNT(DISTINCT cooked_on) AS cooked_days
FROM cooking_sessions
WHERE user_id = :user_id
  AND state = 'completed'
  AND cooked_on BETWEEN :first_day AND :last_day;
```

| 业务场景 | 数据库内记录状态 | `meals`（完成餐次） | `cooked_days`（开火天数） |
| :--- | :--- | :---: | :---: |
| 同一天完成午餐和晚餐 | 2 条 `completed`（同日期） | **2** | **1** |
| 撤回其中晚餐 | 1 条 `completed` + 1 条 `withdrawn` | **1** | **1** |

---

## 五、openGauss 7.0.0 迁移与工程落地

系统从早期本地 SQLite 完整迁移至宿主机 openGauss 7.0.0 LTS Lite，重点解决了以下 4 项工程问题：

1. **认证与官方驱动适配**：针对标准 `psycopg2` 无法完成 openGauss SHA-256 SASL 认证的问题，切换为 openGauss 7.0.0 官方 Python 驱动，保留数据库原有安全认证策略；同时仅暴露连接必需的 `libpq` 与 `_gauss` 动态库，避免驱动自带的旧版 OpenSSL 干扰容器内 Python `ssl` 模块。
2. **一致快照与单事务迁移**：通过 SQLite 在线 backup API 生成静态只读快照（规避 WAL 只读挂载冲突），校验完整性后在单个目标事务内迁移全部 13 张业务表，并逐表核对源/目标行数一致。
3. **保留历史 ID 与序列对齐**：显式导入历史主键以保持原有引用不变，随后重置 `users`、`recipes`、`cooking_sessions` 的自增序列（`SERIAL`）至当前最大 ID，并将日常写入的主键获取改为 `INSERT ... RETURNING id`。
4. **权限隔离与备份校验**：为应用角色建立同名专用 Schema；采用 `gs_dump -Fc` 生成自定义格式归档，并通过 `gs_restore -l` 核验全部 13 项表数据条目，同时保留原 SQLite 快照与镜像作为回滚基线。

---

## 六、设计反思与演进方向

1. **查询维度扩展与约束强化**：当前食材与步骤保存在 JSON 正文中，适合整份读写与快照隔离；若后续引入“跨全库食谱按食材频次统计”等分析场景，可将高频检索字段拆分为独立明细表，并对生命周期强耦合的表补充物理外键。
2. **索引与运维自动化**：随着历史下厨记录增长，可结合执行计划为 `cooking_sessions` 评估增加 `(user_id, state, cooked_on)` 复合索引；运维层面将现有定时备份脚本统一切换至 openGauss，并定期在独立空库执行 `gs_restore` 恢复演练。
