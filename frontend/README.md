# Frontend（Vue 3 + Vite + TypeScript）

本目录用于存放前端工程代码，待 Phase 0 硬件可行性测试与功能范围确定后，使用 Vite 初始化：

```powershell
npm create vite@latest . -- --template vue-ts
```

计划核心模块：
- 用户登录 / 注册 / 个人作品集管理
- 商稿工作台（文生图、线稿上色与配色选择、多画风改造、角色三视图生成）
- 局部重绘涂抹画布（基于 Konva / Fabric.js 导出 Mask 蒙版）
- 画作版本树与前后对比视图
- AI 审核报告 + 管理员人工复审后台
