# 引导、导入与弹窗交互

首页「导入食谱」打开弹窗，保留首页作为背景；设置中可开启独立「导入食谱」栏目。两种入口共用导入实现，正文多菜草稿取消核对后返回原来的入口。切换链接、搜索、AI、正文四种方式时保留已输入内容与卡片尺寸，非当前表单不可聚焦。

记录补记、选菜、详情与编辑、撤回确认、首末对比、食光卡片预览，以及首页导入、食谱详情、编辑和图片预览共用 `AppDialog`。统一遮罩、圆角、留白、关闭按钮与手机边距；长内容在弹窗内滚动。嵌套弹窗按层关闭，外层保持滚动锁定，关闭后恢复触发控件焦点；正在提交时禁止关闭。食谱编辑关闭仍要求确认未保存的修改。活动弹窗内不响应打开账户设置的快捷键。

灶台备料和逐步烹饪使用相同宽度与视口相关高度，长步骤在卡片正文内滚动；全览列表也限制高度，出锅表单按内容展开，避免压缩输入区域。

验证：前端构建、75 项 Node 测试、226 项 Python 测试通过；使用临时演示数据库在 1440、390、360 像素宽度检查导入四方式尺寸、页面溢出、重播引导、补记保存、嵌套选菜、图片预览焦点恢复和 PNG 导出。灶台使用模拟接口检查备料、短步骤、长步骤、全览与出锅。

截图：

- [首页导入（电脑）](screenshots/onboarding-import-layout/import-modal-desktop.png)
- [重播引导（电脑）](screenshots/onboarding-import-layout/onboarding-replay-desktop.png)
- [记录补记（手机）](screenshots/onboarding-import-layout/record-manual-390.png)
- [独立导入（手机）](screenshots/onboarding-import-layout/imports-390.png)
- [灶台步骤（电脑）](screenshots/onboarding-import-layout/stove-desktop.png)
- [灶台步骤（手机）](screenshots/onboarding-import-layout/stove-mobile.png)
