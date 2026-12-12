# 食拾（ShiShi）数据库答辩极简操作 + 口播小抄（工位逐检版）

> **使用方式**：这份是你自己看的提词小抄（**不要开全屏给老师看**；给老师看屏幕用 `docs/database-architecture-showcase.md`）。  
> 全程只有最简单的 1～3 行 SQL 和 2 字符命令，每一步都配了大白话解释，工位 2～3 分钟稳稳通关。

---

## 一、老师走过来之前：提前把屏幕摆好

1. **左半屏（浏览器）**：登录演示账号 **`shishi-defense-demo`**（`user_id = 21`），提前把下面第 2、3 步的测试数据做完，页面停在「食光月历」或「历史下厨详情」。
2. **右半屏（SSH 终端）**：粘贴下面这段命令连进服务器 openGauss（密码自动读服务器文件，**不会露在屏幕上**）：

```bash
GAUSSHOME=/opt/shishi-opengauss-runtime \
LD_LIBRARY_PATH=/opt/shishi-opengauss-runtime/lib \
/opt/shishi-opengauss-runtime/bin/gsql \
  -h /run/shishi-opengauss \
  -p 15432 \
  -d shishi_lab \
  -U shishi_lab_app \
  -W "$(tr -d '\r\n' < /opt/shishi-lab-opengauss/app.password)"
```

看到 `shishi_lab=>` 后，提前敲好这 3 行（关分页 + 亮出版本、角色和 13 张表）：

```sql
\pset pager off
SELECT current_user, current_database(), current_schema();
\dt
```

3. **后台备用窗口**：打开 `docs/database-architecture-showcase.md`（里面嵌好了 3 张黑白灰工程图），老师要看总体设计或 E-R 图时 1 秒切过去。

---

## 二、老师凑过来后：5 步极简演示（90 秒主动带节奏）

### 第 0 步：证明背后是真的 openGauss（15 秒）
- **指着右屏已打出的结果说**：
  > “老师，我们底层已经从 SQLite 迁到了宿主机上的 **openGauss 7.0.0 Lite**。这里可以看到用的是应用专用角色和同名 schema `shishi_lab_app`，一共 **13 张业务表**。”

---

### 第 1 步：账号归属与自增编号（20 秒）
- **左屏**：展示 `shishi-defense-demo` 建的「答辩测试菜」。
- **右屏 `gsql` 粘贴**：
  ```sql
  SELECT id, username FROM users WHERE username = 'shishi-defense-demo';
  SELECT id, user_id, body FROM recipes WHERE user_id = 21;
  ```
- **对老师说**：
  > “注册账号和保存食谱都会自动分配递增主键 `id`，并用 `user_id` 绑定归属。以后每次查、改、删都会同时卡死 `id` 和 `user_id`，不同用户的数据互相隔离。”

---

### 第 2 步：快照隔离——先做一餐，再改食谱（25 秒，最加分）
- **左屏**：先用「鸡蛋 `2个`」完成第 1 餐 → 回去把食谱改成「鸡蛋 `3个`」→ 打开历史下厨详情，里面仍是 `2个`。
- **右屏 `gsql` 粘贴**：
  ```sql
  SELECT id, body FROM recipes WHERE user_id = 21;
  SELECT id, state, cooked_on, body FROM cooking_sessions WHERE user_id = 21;
  ```
- **对老师说**：
  > “`recipes` 表里已经更新成 **`3个`**，但 `cooking_sessions` 里那一餐的正文还留着 **`2个`**。开始下厨时会给当时的食谱拍一份快照存进餐次里，以后改食谱甚至删食谱，都不会篡改历史做饭记录。”

---

### 第 3 步：月历统计——两道数数题（20 秒）
- **左屏**：今天完成 2 餐（显示 **2 餐 / 1 开火日**）→ 撤回第 2 餐（变成 **1 餐 / 1 开火日**）。
- **右屏 `gsql` 粘贴**：
  ```sql
  SELECT id, cooked_on, state FROM cooking_sessions WHERE user_id = 21;

  SELECT COUNT(*) AS meals, COUNT(DISTINCT cooked_on) AS cooked_days
  FROM cooking_sessions
  WHERE user_id = 21 AND state = 'completed';
  ```
- **对老师说**：
  > “`cooked_on` 专门存‘哪一天做的’。`COUNT(*)` 数一共完成几餐，`COUNT(DISTINCT cooked_on)` 按日期去重数开了几天火。撤回后那行状态变成 `withdrawn`，记录留着方便追溯，但因为 `WHERE state = 'completed'`，月历不再把它算进去。”

---

### 第 4 步：对着 `\d` 屏幕指读 5 处（20 秒，满分收尾）
- **右屏 `gsql` 敲这两行**（注意一条一条回车）：
  ```sql
  \d recipes
  \d quest_assessments
  ```
- **对着 `\d recipes` 屏幕从上往下指**：
  1. `Table "shishi_lab_app.recipes"` → “建在应用专用 schema 下，和管理员隔离。”
  2. `id ... nextval('recipes_id_seq')` → “自增序列，迁移旧数据后已经对齐到最大 ID。”
  3. `recipes_pkey`（`PRIMARY KEY (id)`）→ “主键，自动建了 B-Tree 索引。”
  4. `recipes_user_id_source_key`（`UNIQUE (user_id, source)`）→ “复合唯一约束：同一个人不能重复收藏同一链接，别人可以各自收藏。”
  5. 最下面 `Triggers:` 两条 `AFTER DELETE` → “行级触发器：删食谱后自动清掉失效的映射表和评估表，但故意留着历史下厨快照。”
- **对着 `\d quest_assessments` 最下面指 1 行**：
  - `CHECK (difficulty >= 1 AND difficulty <= 3)` → “CHECK 约束，数据库直接拒收 1～3 之外的非法难度。”

---

## 三、大脑记忆速查卡（全大白话，问到就能顺嘴答）

### 1. 一句顺口溜记住 4 个数据库机制
> **主键管编号，UNIQUE 防重复，CHECK 防乱填，触发器管删后清垃圾。**

### 2. 事务（Transaction）& 版本号（`version`）
- **像银行转账**：完成或撤回一餐时，独立列 `state`、`version` 和 JSON 正文 `body` 放进**同一个事务**里一起改——**要么全成功，要么全回滚，不会只改一半**。
- **版本号防覆盖**：两个设备同时打开同一餐（都是 `version = 1`），手机先改完变成 `2`，电脑再拿旧版 `1` 提交时会被拦下（返回 409），防止旧页面覆盖新数据。

### 3. 两层权限管理
- **第一层：网站用户层（管「人」之间不越权）**
  - **密码**：不存明文，搅成不可逆乱码存进 `users.password_hash`，格式是 `算法 $ 盐 $ 乱码`。把“盐”一起存下来，下次登录时拿用户输入的密码 + 同一撮盐再搅一遍，对比乱码一样就放行（盐不是密钥，只为了让相同密码搅出不同乱码、防撞库）。
  - **会话（`sessions` 表）**：像游乐园手环。登录发随机令牌给浏览器，表里记“令牌摘要 = 哪个 `user_id` + 过期时间”。以后每次请求凭手环认出 `user_id`；没带或过期返 **401**；查改删 SQL 强制带 `user_id`，猜别人 ID 返 **404**。
- **第二层：数据库层（管「程序」权限最小化）**
  - 分清两个账号：`users` 表里是给**人**用的，`shishi_lab_app` 是给**后端程序**连库用的。
  - 不用数据库总管账号，专门建小权限角色 `shishi_lab_app` 和同名文件夹（Schema），只管这 13 张表；经本机 Unix Socket 连接，不对公网开放端口。

### 4. openGauss 迁移踩过的 4 个真实坑
1. **驱动认证**：标准 `psycopg2` 认不了 openGauss 的 SHA-256 认证 → 换官方 7.0.0 驱动，保留原安全策略。
2. **隔离旧 OpenSSL**：官方驱动自带旧版 OpenSSL 会冲坏 Python `ssl` → 只单独暴露连库必需的 `libpq` 和 `_gauss` 库。
3. **重置自增序列（拨正叫号机）**：搬老数据带着旧 ID 插进去，没按过叫号机 → 迁完手动把 `users`/`recipes`/`cooking_sessions` 的序列拨到最大 ID，防止新插数据撞车。
4. **`RETURNING id`**：SQLite 靠 `lastrowid` 拿新主键，openGauss 改为 `INSERT ... RETURNING id` 一步拿回。

### 5. 两条绝对不能说错的红线（实话实说最加分）
- **问“建物理外键了吗？”** → **不要说建了！** 直接答：“业务概念有关联，但当前 DDL 没声明物理外键；归属由应用层校验，删食谱/删账号的关联清理由 `AFTER DELETE` 触发器兜底。”
- **问“为什么只有 13 张表，食材怎么没拆表？”** → 直接答：“采用关系列 + JSON 混合存储。查归属、去重、统计用的字段单独建列；食材、步骤和快照整份读写放 `body` JSON。代价是跨全库按食材统计要解析正文，这是为了读写简洁和快照完整做的权衡。”

---

## 四、演完退出
在 `gsql` 里敲 `\q` 回车即可退出。所有演示命令均为只读，不会破坏数据。
