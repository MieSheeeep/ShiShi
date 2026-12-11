# 食拾（ShiShi）数据库答辩极简操作 + 防露馅小抄

> **写给没怎么听过数据库课的你**：这份文档删掉了所有复杂 SQL，现场每一步最多 2～4 行，每一句都配了**直接能念出口的大白话**。只要按这份演、不瞎吹没做的功能，老师问什么都能稳稳接住。
>
> 如果想看更完整的理论细节，可以看同目录的 `docs/database-defense-design.md`（已写好）。

---

## 一、上台前 1 分钟：把窗口摆好

- **左半屏**：自己电脑的浏览器，打开线上「食拾」网页，登录演示账号 **`shishi-defense-demo`**（`user_id = 21`）。
- **右半屏**：SSH 连到服务器终端，直接粘贴下面这段连进 openGauss（密码自动从服务器文件读，**不会显示在屏幕上**）：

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

看到 `shishi_lab=>` 后，敲一行关掉分页器（防止输出太长卡住）：

```sql
\pset pager off
```

---

## 二、现场 5 步极简演示（照着点 + 照着粘 + 照着念）

### 第 0 步：证明背后是真的 openGauss（30 秒）

- **右屏 `gsql` 敲这两行**：
  ```sql
  SELECT version();
  \dt
  ```
- **直接对老师说**：
  > “我们线上跑的是宿主机上的 **openGauss 7.0.0 Lite**，应用容器通过 Unix socket 连进来。`\dt` 可以看到当前业务 schema 下有 **13 张表**，覆盖用户、食谱、标签、计划、采购和下厨记录。”

---

### 第 1 步：账号归属与自增 ID（1 分钟）

- **左屏浏览器**：用 `shishi-defense-demo` 登录，新建一道手工食谱，菜名填 **`答辩测试菜`**，第 1 个食材填 `鸡蛋`、用量 **`2个`**，随便写 1 个步骤，保存。
- **右屏 `gsql` 粘这两行**：
  ```sql
  SELECT id, username FROM users WHERE username = 'shishi-defense-demo';
  SELECT id, user_id, body FROM recipes WHERE user_id = 21;
  ```
  > （如果换了新注册的演示账号，把上面 `21` 换成第一句查出来的 `id` 就行。）
- **直接对老师说**：
  > “网页保存后，openGauss 的 `recipes` 表立刻多了一行，自动分配了递增主键 `id`，并且用 `user_id` 绑定到当前登录账号。以后修改和查询都会同时核对 `id` 和 `user_id`，不同用户的数据互相隔离。”

---

### 第 2 步：快照隔离——先做一餐，再改食谱（1 分钟，最加分！）

- **左屏浏览器**：
  1. 用「答辩测试菜」点**开始下厨 → 完成这一餐**。
  2. 回到食谱页，把「答辩测试菜」的鸡蛋用量从 **`2个`** 改成 **`3个`** 并保存。
  3. 点开历史下厨记录里的刚才那一餐，页面上看到的还是 **`2个`**。
- **右屏 `gsql` 粘这两行**：
  ```sql
  SELECT id, body FROM recipes WHERE user_id = 21;
  SELECT id, state, cooked_on, body FROM cooking_sessions WHERE user_id = 21;
  ```
- **直接对老师说**：
  > “这里能清楚看到两张表的区别：`recipes` 表里已经更新成 **`3个`**，但 `cooking_sessions` 表里刚才那一餐的正文还保留着 **`2个`**。因为开始下厨时会把当时的食谱拍一份快照存进餐次里，避免以后改配方把历史做饭记录也改乱。”

---

### 第 3 步：月历统计——为什么同一天 2 餐只算 1 个开火日（1 分钟）

- **左屏浏览器**：
  1. 今天再完成第二餐 → 打开食光月历，看到当月变成 **2 餐、1 个开火日**。
  2. 把第二餐**撤回** → 刷新月历，变成 **1 餐、1 个开火日**。
- **右屏 `gsql` 粘这两段**（撤回前跑一次、撤回后再跑一次）：
  ```sql
  SELECT id, cooked_on, state FROM cooking_sessions WHERE user_id = 21;

  SELECT COUNT(*) AS meals, COUNT(DISTINCT cooked_on) AS cooked_days
  FROM cooking_sessions
  WHERE user_id = 21
    AND state = 'completed'
    AND cooked_on BETWEEN '2026-12-01' AND '2026-12-31';
  ```
- **直接对老师说**：
  > “因为月历经常按日期和状态做聚合统计，所以我们把 `state` 和 `cooked_on` 从 JSON 里单独抽成了关系列。`COUNT(*)` 算完成了几餐，`COUNT(DISTINCT cooked_on)` 按日期去重算开了几天火。撤回后状态变成 `withdrawn`，记录还在方便追溯，但月历不再把它算进去。”

---

### 第 4 步：亮出数据库硬约束和触发器（30 秒，收尾）

- **右屏 `gsql` 敲这两行**（`\d 表名` 是 `gsql` 自带的“看表体检单”命令，不用背复杂 SQL）：
  ```sql
  \d recipes
  \d quest_assessments
  ```
- **直接对老师说**：
  > “`\d` 可以直接看到数据库的约束和触发器：`recipes` 上有主键 `id`、唯一约束 `UNIQUE(user_id, source)`（同一人不能重复收藏同一链接，但别人可以收藏），以及两条 `AFTER DELETE` 触发器，删食谱时自动清理关联映射和评估；`quest_assessments` 上有 `CHECK (difficulty >= 1 AND difficulty <= 3)` 限制难度范围。”

---

## 三、防露馅大白话速成卡（6 个名词 + 2 条绝对红线）

### 6 个课本名词 → 1 句人话翻译

| 老师提到的词 | 你脑子里对应成 | 怎么结合食拾答 |
| :--- | :--- | :--- |
| **主键（PK）** | 每行数据的身份证号 | `users.id`、`recipes.id`、`cooking_sessions.id` |
| **联合主键** | 两个字段合起来唯一 | `meal_plan(user_id, week)`：一个账号同一周只能有一份计划 |
| **唯一约束（UNIQUE）** | 不允许重复录入 | `recipes(user_id, source)`：同账号不重复收藏同一来源；`cooking_sessions(user_id, number)`：餐次编号不重复 |
| **CHECK 约束** | 取值范围门槛 | `quest_assessments.difficulty` 只能在 1 到 3 之间 |
| **事务（Transaction）** | 要么全成功、要么全回滚 | 完成或撤回一餐时，独立列和 JSON 正文在同一事务里更新，并校验 `version` 版本号防并发覆盖 |
| **触发器（Trigger）** | 删数据时自动扫尾 | 删食谱后，`AFTER DELETE` 触发器自动清掉失效的实例映射和难度评估，但历史下厨快照仍保留 |

### 2 条绝对不能说错的红线（实话实说最加分）

1. **老师问：“你们建物理外键了吗？”**
   - ❌ **千万别说“建了”**（老师让你 `\d` 一看就穿帮）。
   - ✅ **直接说**：“业务模型上有关联，但当前建表语句没有声明物理外键。账号归属和引用关系由后端代码校验，删除时的关联清理由 `AFTER DELETE` 触发器完成；后续演进可以对生命周期强耦合的表补上外键。”

2. **老师问：“怎么只有 13 张表？食材和步骤为什么不单独建表？”**
   - ❌ **千万别硬拗说拆了**。
   - ✅ **直接说**：“我们用了**关系列 + JSON 混合存储**。需要查归属、去重、统计的字段（比如 `user_id`、`source`、`state`、`cooked_on`）单独建列；食材、步骤、配图、下厨快照每次都是整份读写，所以以 JSON 存在 `body` 列里。这样保存快照和调整步骤顺序都很直接；代价是如果想跨全库食谱统计‘用了多少次番茄’，就需要解析 JSON，这也是我们文档里写明的后续改进方向。”

---

## 四、演后退出

在 `gsql` 里敲 `\q` 回车，就安全退回 Linux 终端了。本次所有 SQL 都是**只读查询**，不会改坏任何数据。
