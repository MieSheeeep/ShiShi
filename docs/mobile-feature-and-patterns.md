# 页面底纹与手机每日精选

2026-12-01 按反馈微调现有视觉。页面继续使用统一的植物与蒸汽 SVG 底纹，桌面透明度从 3% 调为 4.5%、平铺尺寸从 280×220 调为 260×204；手机为 4%、240×188。装饰层不接收点击，不修改业务页面入口。

手机（宽度不超过 600px）精选卡改成 94px 图片与紧凑信息区，保留菜名、节气、用时、份数、查看和往期入口。推荐副标题在手机卡片收起，完整内容可打开查看。桌面卡片布局保留。

验证：`npm --prefix frontend run build`、`git diff --check` 通过。临时数据库 Chromium 检查 360、390、430px 手机宽度，卡片高度从约 371px 降到 184px；1440px 桌面卡片高度保持 262px。精选详情与往期入口均可操作。逐页检查首页、搜菜、灶台、闯关、记录、菜单、采购、饮食计划和导入页的底纹与横向溢出，均通过。纯样式修改未运行后端测试。

![手机调整前](screenshots/subtle-patterns-mobile-feature/before-390.png)
![手机调整后](screenshots/subtle-patterns-mobile-feature/after-390.png)
![桌面调整后](screenshots/subtle-patterns-mobile-feature/after-1440.png)

后续按反馈改为手机左图右文：左侧用 `object-fit:contain` 保留整张图片，右侧展示菜名、节气、用时与查看入口，360/390/430px 高度均约 186px，桌面仍为 262px。构建和浏览器详情/往期操作验证通过。

![手机左图右文](screenshots/mobile-feature-side-by-side/after-390.png)

再次压紧卡片：照片按自然比例完整展示，使用内嵌圆角图，取消固定高度的照片色块；文字与底部入口使用紧凑行距。360/390/430px 卡片高度约 152px，桌面保持 262px，详情与往期操作通过浏览器验证。

![紧凑横向精选](screenshots/mobile-feature-balanced/after-390.png)
