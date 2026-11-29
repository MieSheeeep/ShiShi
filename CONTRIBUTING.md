# 食拾协作与开发约定

大家基于现有项目做增量开发，沿用当前接口和 V2 食谱格式。模块内部改进可以直接并行；公共接口、字段和数据库结构变更，需要提前与受影响成员沟通。

功能状态以最新远端 `main` 为准；已有 AI 食谱助手、账号管理和每周饮食计划等实现，认领任务时先检查代码，避免重复开发。尚未合入的功能分支不作为所有成员的共同基线。

使用 AI 编程助手时，先让它阅读根目录的 [AGENTS.md](AGENTS.md)及本文。支持 AGENTS.md 的工具可自动加载；其他工具在任务提示中明确写“先阅读 AGENTS.md 和 CONTRIBUTING.md，再开始修改”。这些规则合入 main 并拉取到本地后，才会成为所有成员的共同约定。

## 1. 分工与代码边界

| 负责人 | 主要方向 | 优先修改范围 |
| --- | --- | --- |
| 黄炜杰 | 后端、数据可靠性与集成 | `backend/recipe_schema.py`、`recipe_store.py`、`auth.py`，后端公共入口协调 |
| 金若曦 | 网页采集、原文与图片完整度 | `backend/crawler.py`、`xiaohongshu.py`、`source_urls.py`、豆果页面解析 |
| 陈睿涛 | 智能提取与清洗 | `backend/ai_recipe.py`及独立提取模块、正文样例、输出校验与效果评估 |
| 陈韦融 | 前端页面、编辑与移动端交互 | `frontend/src/components/`、编辑逻辑和对应样式，前端公共入口协调 |
| 王智洋 | 食材匹配、采购规则与部署 | 食材归一、用量解析与合并、匹配模块、部署备份说明 |

- 负责人负责协调和复核，不代表其他成员不能修改该模块。
- `backend/core.py` 当前包含多类逻辑：金若曦负责 `parse_douguo`；王智洋负责 `normalize`、`quantity`、`merge_ingredients`。拆分时保留原入口兼容，并通知调用方。
- 陈睿涛先检查已有 AI 模块，用固定正文样例开发和验证提取能力，复用已有模型配置及食材与用量规则，不另建重复规则。
- `backend/main.py`、`frontend/src/App.vue` 是公共入口，改动前在群里说明位置和目的。优先把实现放进独立模块或组件，减少同时修改入口的范围。
- 用现有接口、固定网页或正文样例独立验证，不把其他模块的新功能作为开工条件。

## 2. 认领任务与分支

开工时在 Issue 或群里写清：负责人、要解决的问题、修改范围、验收方式。任务变化时更新同一条记录；有 Issue 时在 PR 中关联。

每个任务从最新远端 `main` 创建分支，不直接在 `main` 开发：

```powershell
git switch main
git pull --ff-only origin main
git switch -c codex/recipe-editor-mobile
```

分支使用 `codex/<简短任务名>`，例如 `codex/import-images`、`codex/extraction-prototype`。不要几个人共同写同一个任务分支。

- 一次 PR 解决一个明确问题；重构、功能扩展和全局格式化尽量分开。
- 提交前检查 `git status` 和 `git diff`，只提交与任务有关的文件。
- 提交标题简要说明结果，推荐 `feat:`、`fix:`、`docs:`、`refactor:`、`test:`。
- 不提交数据库、个人食谱、媒体缓存、依赖、构建产物、Cookie、令牌、API 密钥和个人环境配置。样例使用可公开、去敏的数据。
- 同步主分支时可执行 `git fetch origin` 后 `git merge origin/main`。解决冲突后重新验证；不覆盖不理解的他人改动，不对 `main` 强制推送。

## 3. PR 提交与合并

推送自己的分支，在 GitHub 创建目标为 `main` 的 PR。使用仓库模板说明：

1. 具体问题与修改后的行为；必要时附操作步骤。
2. 修改范围，接口、字段、数据库及依赖是否变化。
3. 实际执行的验证命令与结果；没执行的明确写原因。
4. 页面调整附截图，移动端调整附手机尺寸截图。
5. 已知限制和后续事项，以及同步更新的文档。

未完成的 PR 标为 Draft，便于提前讨论。准备合并后请求至少一位其他成员审阅；跨模块改动邀请受影响模块负责人。新增后端集成由黄炜杰协调，前端公共入口由陈韦融协调。

合并条件：范围清楚、必要验证通过、相关文档已更新、审阅问题已处理且无未解决冲突。由项目维护者合并；默认使用 GitHub 的 Squash and merge，保留有意义的 PR 标题与说明。

合并后其他成员更新各自分支。确认代码已进入 `main` 后再删除任务分支。紧急修复同样保留 PR 和验证记录。

### 并行 PR 与冲突处理

- 大家并行开发，PR 逐个审阅合入，不需要排队开发。任务尽量小，完成一项可验证的改进即可提交。
- 公共文件改动前在群里说明位置和目的，AI 助手先向操作者说明，由操作者协调；不要把整个任务都暂停等待。
- 重点留意 `backend/main.py`、`frontend/src/App.vue`、`backend/core.py`、`README.md`和 `docs/api.md`，只改必要函数或小节，避免整体重写或格式化。
- 合并前同步最新 `origin/main`。有冲突时由 PR 作者先处理，并请相关负责人确认；不一律保留自己版本。处理后重新执行受影响的验证。
- 没有文本冲突也需检查功能兼容，特别是字段、组件事件和返回含义改变时，验证调用方及完整流程。

## 4. 按改动选择验证

| 改动 | 最低验证要求 |
| --- | --- |
| 文档、PR 模板 | 核对路径、链接、命令和示例与现有实现一致，运行 `git diff --check` |
| 后端规则或接口 | 运行相关 pytest；修复问题时补充能复现问题的回归测试 |
| 采集或智能提取 | 固定样例测试；注明真实链接验证时间、成功或失败原因，区分网络失败与解析失败 |
| 前端逻辑 | 运行相关 Node 测试和前端构建；验证实际操作流程 |
| 界面与样式 | 前端构建；检查桌面和手机尺寸，附截图；无需为纯样式编写重复测试 |
| 数据结构、公共入口或跨模块流程 | 后端全量测试、前端逻辑测试和构建；手动验证受影响的完整流程 |
| 部署、迁移或备份 | 按文档实际执行；使用临时数据验证，不对真实数据做破坏性实验 |

在项目根目录执行常用检查：

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q -p no:cacheprovider
node --test tests/recipe-editing.test.mjs tests/daily-content.test.mjs tests/solar-terms.test.mjs tests/fridge-state.test.mjs tests/menu-selection.test.mjs tests/shopping-state.test.mjs tests/cooking-journal.test.mjs tests/kitchen-quest.test.mjs tests/monthly-poster.test.mjs tests/onboarding.test.mjs tests/keepsake-narrative.test.mjs tests/keepsake-narrative.test.mjs
npm --prefix frontend run build
git diff --check
```

新增前端测试文件时，同步更新测试命令所在文档。验证结果填写本次实际结果，不沿用旧测试数量；本地通过不等于 GitHub 已配置自动检查。

## 5. 文档随改动一起维护

文档由修改该功能的人在同一个 PR 更新，负责人复核。说明当前已实现的行为；计划功能标为计划，不写成已经完成。

| 修改内容 | 同步检查的文档 |
| --- | --- |
| 用户能看到的功能、启动与依赖 | `README.md` |
| 接口路径、请求、响应、鉴权与错误 | `docs/api.md`及对应功能说明 |
| 食谱字段、稳定 ID、快照和迁移 | `docs/recipe-format.md` |
| 小红书导入能力和限制 | `docs/xiaohongshu.md` |
| 图片下载、存储与限制 | `docs/images.md` |
| 冰箱管理 | `docs/fridge-management.md` |
| 选菜、菜单和采购流程 | `docs/menu-shopping-flow.md` |
| AI 助手、模型配置、每周饮食计划 | `README.md`、`docs/api.md`及对应功能说明；缺少专项说明时随功能补充 |
| 首页精选、节气内容 | `docs/daily-content.md`、`docs/home-daily-selection.md`及相关说明 |
| 阶段验收结果 | `docs/verification.md`，注明日期、范围和结果 |

- PR 里记录本次验证；阶段验收或基线发生变化时再更新 `docs/verification.md`。
- 字段与示例以代码为准，发现旧文档不准确时一并修正。接口发生变化时同步检查调用方。
- 更改数据库结构必须说明旧数据如何升级、失败如何处理、如何备份恢复；不通过删库来解决升级问题。
- 截图放在 `docs/screenshots/`，使用有含义的文件名，避免展示个人账号、Cookie 或密钥。
- 试用第三方代码或模型时，记录来源、许可证、配置方法和限制，必要时更新 `THIRD_PARTY_NOTICES.md`。密钥通过环境变量配置。

## 6. 公共约定的变更

现有约定见 [接口文档](docs/api.md)和[食谱格式](docs/recipe-format.md)。内部实现不需要逐项审批；以下变更先与受影响成员对齐，并在 PR 写清兼容方案：

- 删除、重命名接口或字段，改变字段类型或原有含义。
- 改变食谱 V2 格式、稳定 ID、步骤顺序、图片关系或原始快照行为。
- 调整数据库结构、登录鉴权、图片访问方式或公共依赖。

优先采用保持旧调用可用的增量方式；若必须破坏兼容，明确调用方、迁移步骤和合并顺序。需要等待集成时，先以样例完成模块开发与测试，避免整个任务停住。
