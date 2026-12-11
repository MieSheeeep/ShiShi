# ShiShi 数据库答辩现场演示准备与操作手册

## 服务器取文件与连接

保留线上实验三应用、镜像和 Compose 配置。在服务器的**独立资料目录**中，从已有仓库检出读取 `codex/database-defense-prep` 的这两份文件。下面假定 `SHISHI_REPO_DIR` 指向可执行 Git 的服务器仓库目录，`SHISHI_DEFENSE_DIR` 指向新建的独立资料目录。

```bash
(
  set -e
  git -C "$SHISHI_REPO_DIR" fetch origin codex/database-defense-prep
  mkdir -p "$SHISHI_DEFENSE_DIR/deploy" "$SHISHI_DEFENSE_DIR/docs"
  git -C "$SHISHI_REPO_DIR" show FETCH_HEAD:deploy/defense_demo_queries.sql \
    > "$SHISHI_DEFENSE_DIR/deploy/defense_demo_queries.sql"
  git -C "$SHISHI_REPO_DIR" show FETCH_HEAD:docs/database-defense-demo.md \
    > "$SHISHI_DEFENSE_DIR/docs/database-defense-demo.md"
)
```

- `deploy/defense_demo_queries.sql` 提供五段只读查询。
- `docs/database-defense-demo.md` 是彩排与现场操作手册。

进入资料目录，按部署填好 `GAUSS_SOCKET_DIR`、`GAUSS_PORT` 和 `GAUSS_APP_ROLE`，通过已有安全渠道或交互提示认证。先交互连接并执行 Step 0 的前两个查询，确认目标是 `shishi_lab` 和应用的业务 schema。

```bash
cd "$SHISHI_DEFENSE_DIR"
gsql -h "$GAUSS_SOCKET_DIR" -p "$GAUSS_PORT" -d shishi_lab -U "$GAUSS_APP_ROLE"
```

逐段演示时在 `gsql` 中先执行一次下面的变量设置，随后复制 SQL 文件中任意一个 Step 的查询。也可以直接在复制的 SQL 中把 `:demo_user` 替换成 `'shishi-defense-demo'`。换账号时保留 SQL 单引号。

```text
\set demo_user '\'shishi-defense-demo\''
```

整份彩排时从 shell 执行，`demo_user` 只填可信的演示账号 SQL 字面量。

```bash
gsql -h "$GAUSS_SOCKET_DIR" -p "$GAUSS_PORT" -d shishi_lab -U "$GAUSS_APP_ROLE" \
  -v demo_user="'shishi-defense-demo'" -f deploy/defense_demo_queries.sql
```

## 准备演示账号

统一用 `shishi-defense-demo`。本地 CLI 从 `SHISHI_DEMO_PASSWORD` 取密码，未设置时自动生成并在首次创建成功后显示。真实密码只通过环境变量或既有凭据渠道提供，禁止写入仓库。重复运行时会复用已初始化的演示账号及原密码。

### 本地 SQLite

在本地工作区根目录，激活已安装项目依赖的 Python 环境后运行。

```bash
python deploy/verify_defense_demo_sqlite.py
python -m backend.demo_account --username shishi-defense-demo
```

第一条使用临时 SQLite 库和媒体目录，本次实际跑通六项。

1. 实际业务表与 13 张表的迁移清单一致，SQLite 合计 54 列。
2. 演示账号首次创建成功，重复运行复用同一用户，数据没有重复增加。
3. 同一账号重复保存非空来源触发唯一约束，另一账号可以保存相同来源。
4. 修改现行食谱用量后，原始食谱快照和历史下厨快照仍保留旧值。
5. 同天完成两餐为 2 餐、1 天，撤回一餐后为 1 餐、1 天。
6. 删除食谱后，食谱实例映射和关联难度评估被清理，已完成餐次及快照仍可读。

第二条保留演示数据。运行前用 `SHISHI_DATABASE_URL` 指向专用 SQLite 文件，未设置时默认使用 `data/shishi.db`。如需隔离媒体目录，加上 `--media-dir` 并指定专用路径。

### 服务器 openGauss

优先在前端注册 `shishi-defense-demo`，按站点注册规则填写邀请码。关闭注册时请管理员预建专用账号。登录后用手工食谱和当天餐次准备下方样例。

`origin/main` 的 `backend/demo_account.py` 中，`main()` 第 210 行直接调用 `create_engine`，实验三参考工作树的同一调用位于第 212 行。两处都传入 SQLite 专用的 `connect_args={'check_same_thread': False}`。如果需要批量样例，应先修复并验证实验三版本的 CLI。该版本已有负责 openGauss 密码文件和连接配置的 `backend.database.connect(args.database_url)`，可以复用它。当前实现中连接函数名为 `connect`。直接套用主线 CLI 还会遇到样例写入的 SQLite 专用逻辑。

## 左右分屏剧本

左屏打开线上应用，右屏打开服务器 `gsql`。Step 0 用于连线检查，Step 1 至 Step 4 是正式演示。

| 步骤 | 左屏操作 | 右屏粘贴 | 对老师说 |
| --- | --- | --- | --- |
| Step 0 验明数据库 | 打开站点的 `/api/health`，核对数据库字段。 | 粘贴 Step 0，核对版本、当前库、角色和业务 schema，再看 13 行表计数。 | “网页健康检查和服务器查询对应同一套 openGauss 环境，这 13 张表覆盖从账号到下厨记录的业务数据。” |
| Step 1 账号归属与自增 ID | 登录演示账号。手工新建「答辩单菜」，第一项用量填「2 个」。准备好可用来源时，可追加演示同账号重复收藏。 | 粘贴 Step 1，核对用户 ID、按账号汇总的记录数、新食谱及三个序列绑定。 | “通过用户 ID 能追到这本食谱的所有者，序列负责生成新 ID，表内最大 ID 用来核对现有数据。” |
| Step 2 历史快照 | 用「答辩单菜」完成当天的单菜餐次，再把现行食谱用量改成「3 个」。回历史详情查看同一餐。 | 粘贴 Step 2，用 `recipe_id` 和 `session_id` 对照，查看历史用量「2 个」、现行用量「3 个」。现场最后保存这本食谱。 | “改了收藏里的食谱，已经完成的这餐仍然保留当时记录的「2 个」。” |
| Step 3 食光月历 | 同一天再完成一餐，打开当前月月历。随后在历史详情撤回第二餐，回月历刷新。 | 完成后和撤回后各粘贴一次 Step 3，核对第二餐状态和聚合结果。 | “同一天两餐只算一个开火日。撤回的餐次仍可追溯，月历只统计完成状态。” |
| Step 4 约束、索引与触发器 | 保持历史详情打开，指出餐次与现行食谱是两个对象。 | 粘贴 Step 4，展示主键、唯一约束、难度 CHECK、业务索引，以及 `users` 和 `recipes` 上的 `AFTER DELETE` 清理触发器。 | “数据库约束挡住重复数据和越界难度，清理触发器负责处理关联记录，完成餐次中的菜品快照仍可保留。” |

Step 3 按上海当前月计算，浏览器也选同一月。空白账号应看到 2 餐、1 天变为 1 餐、1 天。有历史时在 Step 2 前先记下基线，撤回第二餐后应刚好少一餐，开火天数保持不变。Step 4 可点名 `UNIQUE(user_id, source)`、难度 1–3 的 CHECK、`quest_assessments_user` 索引，以及清理食谱实例和难度评估的触发器。

## 备份验真

以下是部署记录（实验三分支 `docs/opengauss-deployment-notes.md`）中的首份归档路径。也可将变量改成彩排已确认可读的实际归档。在服务器 shell 用有权限的身份执行，预期输出 13 项 `TABLE DATA`，逐项与 Step 0 的表名核对。此操作读取归档目录，实际恢复演练使用独立空库。

```bash
(
  set -o pipefail
  GAUSS_DUMP_FILE=/opt/shishi-lab-opengauss/backups/shishi-lab-20261205-142029.dump
  gs_restore -l "$GAUSS_DUMP_FILE" |
    awk '/TABLE DATA/ {print; count++} END {print "TABLE DATA:", count+0; exit(count!=13)}'
)
```

## 演前检查与演后清理

- [ ] 打开线上健康检查，确认是实验三的 openGauss 环境。检查 `gsql --version`、`SELECT version()` 和业务 schema。
- [ ] 在目标服务器完整跑一次 SQL，再试逐段粘贴。核对账号 ID、快照、当月区间、撤回结果和归档清单。右屏可执行 `\pset pager off` 以免进入分页器。
- [ ] 提前试登演示账号，彩排单菜用量和同一天的两餐。来源链接不稳定时用手工食谱走主流程。共享屏幕时收起包含令牌、密码或私人数据的窗口。
- [ ] 现场连接出问题时，使用本地六项校验输出讲解，并标明该输出来自 SQLite。
- 演示结束后退出账号和 `gsql`。按需从前端撤回本次测试餐次、移除临时食谱。如果要清除整套试验数据，核对用户名后通过站点账号设置或请管理员按现有流程清理专用账号。共享媒体由维护者按引用情况处理。
- 本地验证脚本默认清理临时目录。用保留库命令或 `--keep-dir` 创建的库和媒体由操作者按需清理。

命令参考见 [openGauss 7.0.0 Lite gsql](https://docs.opengauss.org/en/docs/7.0.0-lite/tool_and_commandreference/gsql.html) 和 [openGauss 7.0.0 触发器函数](https://docs.opengauss.org/en/docs/7.0.0/sql_reference/trigger_functions.html)。
