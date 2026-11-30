# 掌勺计划响应式审计与重构计划

## 审计基线

- 2026-11-30，使用 Playwright 1.65.1 驱动 Chromium 158.0.8127.37。视口为 390×844、768×1024、1024×768、1440×900。前两组开启触摸仿真。截图用减少动效模式稳定画面。
- 对登录、首页、食谱库、冰箱、做饭、下厨记录、采购和账号等 29 个界面状态各截 4 张，共 116 张。UI 连接本机真实 FastAPI 和独立 SQLite，数据来自内置食谱和合成样例，包括长昵称、长菜名、长用量、多菜草稿及已有下厨记录。
- 截图以当前工作区为准，基线为 `codex/commercial-craft-elevation` 的 `305e971` 加已有的 4 处未提交修改。已获取最新 `origin/main`（`44871f7`），它比截图采用的已提交版本早两个提交。两者的首页和向导有差异。
- Playwright 测量页面滚动宽度、控件矩形、裁切和代表性位置的点击命中。29 个状态在 4 个宽度均未测到文档级水平溢出。390px 食谱筛选条内仍有内容越出可视区域，末端标签被裁在滚动区内。捕获中没有未处理的 JS 异常。Chromium 日志复核定位到 `/favicon.ico` 返回 404。
- 本轮覆盖 Chromium 固定视口。实体设备、安全区、软键盘和普通动效模式留到实现阶段补测。

## 逐页发现

| 区域 | 390px | 768px | 1024px 与 1440px |
| --- | --- | --- | --- |
| 公共外壳 | 昵称被限制在 88px 并显示省略号。底部导航和选菜条遮住当时视口里的食谱、闯关或采购控件。选菜后预留的页底空间达 220px。 | 仍采用手机底栏。选菜条铺到 744px 宽，五项内容挤在中间，拍照和步骤操作仍可能被遮。 | 1024px 即使用 200px 侧栏、76px 顶栏，长昵称被截断。1440px 的侧栏占 236px。1024px 下选菜条与回灶台胶囊相交，胶囊中心点被选菜条截获。 |
| 首页 | 主卡高 338px，有长菜名草稿时增到 452px。插图独占一行。节气精选文案显示省略号，往期入口仅 32×32px。长菜名还在固定回灶台提示中被截短。 | 主卡有插画列，但长菜名导致主卡从 243px 增到 347px，按钮零散换行。搜索输入框仅 150px 宽。 | 主卡占满内容宽度，小插图居于较大的独立绿底色块内。1024px 有草稿时三项主操作上下堆叠，1440px 时又全部同行。首页主卡和固定胶囊都提供继续做饭入口。 |
| 食谱库 | 两个 176px 卡列中，长食材被截断。选择圆钮 24×24px，开火高 40px。分类横向滚动条隐藏，筛选和管理按钮挤在同一行，「轻食」中心点落到管理操作上。详情弹层关闭按钮 34×34px。 | 两列各 365px，卡面变宽，选择圆钮仍仅 27×27px，开火高 32px。筛选和管理仍挤在一行，搜索输入只有 150px。 | 都用三列，列宽从 244px 增到约 357px。搜索与筛选分散成多行，管理动作在最右侧。1024px 的长食材仍被裁切。 |
| 冰箱与食材搜菜 | 快选、口味标签占多行，匹配结果约从 y=572 开始。快选高 30px，开始做、选入菜单高 37px，清空 26×26px。库存单列卡片纵向偏高，编辑、用完和保存低于 44px。 | 匹配结果仍是 740px 单列，库存却是双列。库存搜索输入被挤成 26×42px，位置筛选占去大部分横向空间。 | 两个桌面宽度的库存搜索输入也只有 26×42px，无法正常看见占位文案。1024px 匹配双列卡片动作高度随内容变化，1440px 卡片和位置筛选被拉得很宽。 |
| 做饭流程 | 已选两道菜时，「下一步」在初始画面 y≈1059，需要向上滚动页面才出现。卡片和全览切换仅 28px 高，拍照入口 35px，计时和出锅 37px。关卡列表中首张卡的回看和再练动作落在底栏下。 | 已选菜浮条遮到过程照入口及全览模式中的备料控件，底部导航也挡住了初始位置的下一步。 | 实际烹饪固定为 720px 单列，1440px 留出较宽两侧空间。1024px 和 1440px 的选菜浮条都能直接挡住「下一步」，还会盖住收尾选项。 |
| 下厨记录 | 月度主卡加插图占据大半屏，日历网格从 y≈864 开始。日期格约 42×42px，翻月 32×32px，海报入口高 28px，部分操作遇到底栏。 | 日历仍单列堆在每日记录上方，单个日期格约 96px 宽，日历网格高约 601px，当日列表很晚出现。 | 改成月历与记录双栏，但月度卡仍把日历推到 1024px 的 y≈661、1440px 的 y≈701。记录入口和关键按钮共用一套偏小的层级。 |
| 本次菜单与采购 | 选菜条遮住菜单的「确认菜单，生成采购清单」。采购复选框仅 18×18px 且没有可点的整行标签。来源摘要高 14px，「家里已备足」高 23px，用量框高 38px。取消与完成的按钮层级接近。 | 两个页签缩到左侧，采购行铺满 740px。复选框、来源及已有材料的恢复按钮依然很小，选菜条继续占据底部操作区。 | 台账拉到 764–1116px，数量在最右侧，勾选、菜名和操作在最左侧。1024px 的选菜条命中覆盖了来源摘要和「取消采购」。1440px 截图可见页脚按钮与选菜条重叠。 |
| 账号管理与设置 | 账号信息与设置使用通长底部弹层。关闭 34×34px，页签高 35px，昵称输入和保存挤在同一行。段位、密码、引导、退出和注销都需在弹层内往下滚。 | 切到 640px 居中弹层，个人信息和表单仍纵向堆叠。设置页的小红书保存操作几乎落在初始可视边缘。 | 都是 640px 居中长表单。1024×768 下账号页首屏只露出一点密码区域，设置页看不到小红书部分。1440px 增加的是弹层四周留白，表单未利用更宽视口。 |
| 登录、注册与向导 | 登录卡前留约 129px，登录按钮高 40px，「注册新账号」高 29px。第三步推荐菜为单列大图卡，滚动内容约 1367px 高，可视区约 605px。关闭为 40×40px。第四步的文字和伪开关在卡中纵向分离，开关外形变成近圆形。 | 登录卡固定 430px。向导用居中面板，相邻步骤面板高度从约 327px 到 760px，主按钮随面板中心跳动。第四步也出现开关外形问题。 | 登录和注册仍为同一张 430px 窄卡，1024×768 注册文档高约 799px。第三步在 1024px 的实际可滚动显示区域仅约 486px 高。桌面也会出现第四步的标签纵排和失真的开关。 |

## 样式归属与冲突

- `style.css` 同时定义全局控件、外壳、食谱卡和旧媒体查询。`mobile-navigation.css`、`theme.css` 又分别定义 768px 下的侧栏、底栏、内容边距。选菜相关的底部偏移、内容预留和返回灶台提示分别在多个文件计算。
- `craft-motion.css` 当前同时定义动效、弹层的位置、侧栏配色和首页结构。文件里已有两组桌面侧栏规则和两组首页卡片样式。`main.js` 把它放在最后加载，为重复声明提供了覆盖条件。
- `kitchen-journal.css` 同时覆盖闯关、实际做饭、下厨记录和部分搜菜通用样式，含多处锁死小控件尺寸的 `!important`。它由两个页面组件导入。后续统一在 `main.js` 显式导入一次。
- 布局与控件同时使用 560、600、650、768、960、1150px 等阈值。全局 `.modal label` 的纵排设定也作用于向导开关，组件只覆盖了部分属性。实施时按外壳、通用表单、页面组件三个层级移动互相重叠的规则。

## 实施计划

从最新 `origin/main` 创建独立的 `codex/responsive-layout` 工作树，纳入现有两个已提交的品牌与向导前置提交。原工作区的 4 处修改留在原工作区。现有截图记录当前工作区这套界面，实施前会另外记录干净前置版本里受这 4 处修改影响的对照，便于区分差异。公共入口 `frontend/src/App.vue` 只涉及页面结构钩子、首页与食谱区、浮条显示条件及采购布局标记。会沿用现有事件、API 和 V2 食谱结构。

| 提交 | 改动与阶段验收 | 截图 |
| --- | --- | --- |
| 1. 底层 | 用 768 / 1024 / 1280px 固定页面宽度分段。390px 用底部导航，768px 起用平板布局，1024px 起用侧栏，1280px 起放宽内容轨道。间距用 4 / 8 / 12 / 16 / 24 / 32 / 48px，移动页边 16px、平板 24px、桌面 32px，内容上限 1200px，阅读和表单上限约 720px。主容器用 16px 圆角和弱阴影，次级卡用 12px 圆角与边框，行项目用 1px 分隔线，浮层单独使用较深阴影。统一 44px 触控面积、焦点、安全区和底部占位。把颜色、布局和动效归回各自文件，保留品牌的深松绿、印泥红、铜金及减弱动效支持。 | `before/` → `01-foundation/after/`，覆盖外壳、浮条与弹层。 |
| 2. 首页与食谱库 | 手机把问候、常用操作和内容入口放进紧凑首屏，精选与食谱库可直接到达。食谱用带缩略图和独立操作区的单列布局，筛选进入专用面板。平板用双列，桌面用三列及一体化的搜索、筛选和管理区。长菜名、食材、精选标题按行换行。把继续掌勺合到首页主操作区。 | `before/{home,home-resume,library,library-selection,recipe-detail}-*.jpg` → `02-home/after/`。 |
| 3. 做饭流程 | 手机让步骤正文和当前动作优先，备料可展开，全览仍可访问，步骤与收尾的关键操作驻留在底部安全区上方。桌面把备料、目标和计时放在辅栏，正文、照片和前后步骤留在主栏。只显示当前流程的操作区，消除选菜条和下一步的冲突。补测跨菜切换、倒计时、拍照、返回和封存。 | `before/cooking-*.jpg` → `03-cooking/after/`。 |
| 4. 其余页面 | 冰箱手机用库存列表和全宽可用的搜索，桌面用对齐的筛选栏和卡片网格。下厨记录手机缩短月度卡，让日历与选中日记录先出现。宽屏并排展示日历和记录。采购手机提供可整行勾选的清单和固定完成动作，桌面将食材、来源、用量对齐，并明确取消采购层级。账号在手机用全高可滚动面板，桌面用分组双栏。登录手机优先露出表单，桌面把品牌介绍与表单分区。向导稳定进度和页脚，统一开关行及推荐卡布局。 | `before/` → `after/`。最终对全部 29 个状态重拍 4 个宽度。 |

每次提交都在本目录索引前后图路径。最终重跑同一套示例数据，同时检查正常动效和减少动效、带安全区的窄视口、短屏和虚拟键盘场景。Playwright 验证文档和关键组件的水平边界、长文本完整性、最小命中面积及遮挡、控制台错误和资源失败。也会操作食谱筛选与选菜、冰箱录入、做饭到收尾、查看记录、采购核对、账号设置切换及注册向导。

## 本轮实际运行

| 检查 | 基线结果 |
| --- | --- |
| Playwright Chromium | 29 个状态 × 4 种宽度，116 张截图 |
| `npm --prefix frontend run build -- --outDir ../_runtime/responsive-audit/build` | 通过 |
| `node --test 'tests/*.test.mjs'` | 66 通过 |
| `.\.venv\Scripts\python.exe -m pytest tests -q -p no:cacheprovider --basetemp=_runtime/responsive-audit/pytest` | 185 通过，1 条 Starlette `httpx` 弃用警告 |

本轮新增审计文档与截图，尚未修改前端实现，也未提交、推送、创建 PR 或合并。

## 改前截图索引

| 状态 | 390 | 768 | 1024 | 1440 |
| --- | --- | --- | --- | --- |
| 登录 | [390](before/login-390.jpg) | [768](before/login-768.jpg) | [1024](before/login-1024.jpg) | [1440](before/login-1440.jpg) |
| 注册 | [390](before/register-390.jpg) | [768](before/register-768.jpg) | [1024](before/register-1024.jpg) | [1440](before/register-1440.jpg) |
| 首页 | [390](before/home-390.jpg) | [768](before/home-768.jpg) | [1024](before/home-1024.jpg) | [1440](before/home-1440.jpg) |
| 首页·继续掌勺 | [390](before/home-resume-390.jpg) | [768](before/home-resume-768.jpg) | [1024](before/home-resume-1024.jpg) | [1440](before/home-resume-1440.jpg) |
| 食谱库 | [390](before/library-390.jpg) | [768](before/library-768.jpg) | [1024](before/library-1024.jpg) | [1440](before/library-1440.jpg) |
| 食谱库·已选菜单 | [390](before/library-selection-390.jpg) | [768](before/library-selection-768.jpg) | [1024](before/library-selection-1024.jpg) | [1440](before/library-selection-1440.jpg) |
| 食谱详情 | [390](before/recipe-detail-390.jpg) | [768](before/recipe-detail-768.jpg) | [1024](before/recipe-detail-1024.jpg) | [1440](before/recipe-detail-1440.jpg) |
| 按食材搜菜 | [390](before/fridge-search-390.jpg) | [768](before/fridge-search-768.jpg) | [1024](before/fridge-search-1024.jpg) | [1440](before/fridge-search-1440.jpg) |
| 冰箱库存 | [390](before/fridge-inventory-390.jpg) | [768](before/fridge-inventory-768.jpg) | [1024](before/fridge-inventory-1024.jpg) | [1440](before/fridge-inventory-1440.jpg) |
| 添加食材 | [390](before/fridge-add-390.jpg) | [768](before/fridge-add-768.jpg) | [1024](before/fridge-add-1024.jpg) | [1440](before/fridge-add-1440.jpg) |
| 厨房闯关 | [390](before/cooking-quest-390.jpg) | [768](before/cooking-quest-768.jpg) | [1024](before/cooking-quest-1024.jpg) | [1440](before/cooking-quest-1440.jpg) |
| 闯关说明 | [390](before/cooking-briefing-390.jpg) | [768](before/cooking-briefing-768.jpg) | [1024](before/cooking-briefing-1024.jpg) | [1440](before/cooking-briefing-1440.jpg) |
| 做饭·备料 | [390](before/cooking-prep-390.jpg) | [768](before/cooking-prep-768.jpg) | [1024](before/cooking-prep-1024.jpg) | [1440](before/cooking-prep-1440.jpg) |
| 做饭·步骤卡 | [390](before/cooking-step-390.jpg) | [768](before/cooking-step-768.jpg) | [1024](before/cooking-step-1024.jpg) | [1440](before/cooking-step-1440.jpg) |
| 做饭·全览 | [390](before/cooking-list-390.jpg) | [768](before/cooking-list-768.jpg) | [1024](before/cooking-list-1024.jpg) | [1440](before/cooking-list-1440.jpg) |
| 做饭·收尾 | [390](before/cooking-finish-390.jpg) | [768](before/cooking-finish-768.jpg) | [1024](before/cooking-finish-1024.jpg) | [1440](before/cooking-finish-1440.jpg) |
| 下厨记录 | [390](before/records-390.jpg) | [768](before/records-768.jpg) | [1024](before/records-1024.jpg) | [1440](before/records-1440.jpg) |
| 下厨记录·月历 | [390](before/records-calendar-390.jpg) | [768](before/records-calendar-768.jpg) | [1024](before/records-calendar-1024.jpg) | [1440](before/records-calendar-1440.jpg) |
| 下厨记录·拿手菜进化史 | [390](before/records-repertoire-390.jpg) | [768](before/records-repertoire-768.jpg) | [1024](before/records-repertoire-1024.jpg) | [1440](before/records-repertoire-1440.jpg) |
| 本次菜单 | [390](before/menu-390.jpg) | [768](before/menu-768.jpg) | [1024](before/menu-1024.jpg) | [1440](before/menu-1440.jpg) |
| 采购清单 | [390](before/shopping-390.jpg) | [768](before/shopping-768.jpg) | [1024](before/shopping-1024.jpg) | [1440](before/shopping-1440.jpg) |
| 采购清单·底部操作 | [390](before/shopping-actions-390.jpg) | [768](before/shopping-actions-768.jpg) | [1024](before/shopping-actions-1024.jpg) | [1440](before/shopping-actions-1440.jpg) |
| 账号管理 | [390](before/account-390.jpg) | [768](before/account-768.jpg) | [1024](before/account-1024.jpg) | [1440](before/account-1440.jpg) |
| 账号设置 | [390](before/account-settings-390.jpg) | [768](before/account-settings-768.jpg) | [1024](before/account-settings-1024.jpg) | [1440](before/account-settings-1440.jpg) |
| 向导·厨房昵称 | [390](before/wizard-1-390.jpg) | [768](before/wizard-1-768.jpg) | [1024](before/wizard-1-1024.jpg) | [1440](before/wizard-1-1440.jpg) |
| 向导·风味兴趣 | [390](before/wizard-2-390.jpg) | [768](before/wizard-2-768.jpg) | [1024](before/wizard-2-1024.jpg) | [1440](before/wizard-2-1440.jpg) |
| 向导·起步食谱 | [390](before/wizard-3-390.jpg) | [768](before/wizard-3-768.jpg) | [1024](before/wizard-3-1024.jpg) | [1440](before/wizard-3-1440.jpg) |
| 向导·初始偏好 | [390](before/wizard-4-390.jpg) | [768](before/wizard-4-768.jpg) | [1024](before/wizard-4-1024.jpg) | [1440](before/wizard-4-1440.jpg) |
| 首页·高亮引导 | [390](before/spotlight-390.jpg) | [768](before/spotlight-768.jpg) | [1024](before/spotlight-1024.jpg) | [1440](before/spotlight-1440.jpg) |
