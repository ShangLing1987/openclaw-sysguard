# OpenClaw SysGuard Toolkit — 发布指南

## 方式一：GitHub Desktop（推荐，桌面就有快捷方式）

1. 双击桌面上的「GitHub Desktop.lnk」
2. 如果还没登录，点 Sign in 用浏览器登录你的 GitHub 账号
3. 登录后：File → Add Local Repository
4. 选择路径：C:\Users\1\.openclaw\workspace\opensource\
5. 点「Publish repository」
6. 仓库名填：openclaw-sysguard
7. 勾选「Keep this code private」或取消（想公开就不勾）
8. 点 Publish Repository ✅

发布后会自动推送到 GitHub，你就能拿到链接了。

## 方式二：gh CLI（需先登录）

打开终端运行：
gh auth login
（按提示用浏览器登录）
gh repo create openclaw-sysguard --public --source=C:\Users\1\.openclaw\workspace\opensource\ --remote=origin --push

## opensource/ 目录内容

文件名              大小    用途
sysguard.py         11.9KB  系统健康巡检（Python版）
sysguard.ps1        9.8KB   系统健康巡检（PowerShell版）
README.md           2.3KB   项目说明
openclaw_optimization_guide.md  5.4KB  OpenClaw配置优化指南
gateway_stability_setup.md     7.2KB  网关稳定性三层保障方案

## 安全确认
✅ 所有文件已脱敏 — 不含 API Key、IP、用户名、机器名
✅ 不含交易数据库
✅ 不含山猫/山灵的个人信息
✅ 示例代码用 YOUR_API_KEY / YOUR_USERNAME 占位
