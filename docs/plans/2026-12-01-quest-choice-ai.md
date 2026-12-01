# 闯关候选菜与 AI 替代方案

用户已确认：保留九关和旧进度，每关三道内置菜任选；自有及其他食谱需配置 AI 且难度达到本关才可替代计分；无接口或失败时仅用内置菜。主动放弃已开始闯关每餐扣一分、仅一次、最低零、允许降段；关闭说明不扣分。导入独立成页，常驻导航默认关闭，首页仍能进入。

实现分工：候选菜数据、独立 AI 评估模块与导入组件分别开发；主任务维护后端计分、接口接线、选菜界面与导航。旧 stage ID、稳定食材步骤 ID、原记录快照保留。新增评估表自动增量建表，旧普通记录保分，新自由菜需服务端凭证。

验证：后端全量与专门 API 回归；Node 全量与前端构建；临时数据库浏览器检查桌面、平板、手机选菜、无接口禁用、自选菜模拟 AI、放弃、独立导入页及原编辑器衔接。AI 测试使用模拟响应，不调用真实计费接口。截图在 docs/screenshots/quest-choice-ai。

## 本次验证记录

- `E:/co/ShiShi/.venv/Scripts/python.exe -m pytest tests -q -p no:cacheprovider`：220 passed，1 条已有 Starlette/httpx 弃用警告。
- `node --test` 对 `tests/*.test.mjs`：75 passed。
- `npm --prefix frontend run build`、`git diff --check`：通过。
- 临时数据库 Chromium：1440×1100、768×1024、390×844，验证三候选共享进度、无 AI 禁用自由菜、模拟 AI 通过后自有菜开火、放弃提示、导入四种方式入口、生成草稿衔接原编辑器、导入期间禁止离页、两道正文草稿逐道保存。页面无横向溢出，相关流程无浏览器运行错误。
- 后端 API 回归覆盖跨账号/跨关卡凭证、失效或修改的食谱、移除 Key、低难度/失败、畸形输入、旧进度、原菜稳定身份、记录页再练、重复处罚、降段及零分后再得分。
- 两轮独立代码复核，已修复逐次归零、非法输入 422、导入忙碌保护及闯关再练兼容问题。远端部署未执行。

截图：

![手机选菜](../screenshots/quest-choice-ai/choices-mobile.png)
![桌面自选菜评估](../screenshots/quest-choice-ai/ai-assessed-desktop.png)
![手机导入](../screenshots/quest-choice-ai/import-mobile.png)
![桌面导入](../screenshots/quest-choice-ai/import-1440.png)
