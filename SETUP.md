# 上线指南：「纯黑白原画线稿 × 苍蓝焰光」GitHub 主页（`@Yuxiximyxx`）

## 第 1 步：本地预览 & 核对链接

- 用浏览器直接打开 [`preview.html`](./preview.html)，可一键切换 **Light / Dark 模式** 预览头像与全部原画分镜卡片效果。
- 如需调整 `MagicCube` 仓库地址或任何文案，修改 [`profile.config.json`](./profile.config.json) 后执行：

```bash
python3 scripts/generate.py
```

（纯 Python 3 标准库，零第三方依赖。）

## 第 2 步：创建同名 GitHub 仓库并推送

1. 在 GitHub 新建一个 **Public** 仓库，仓库名必须与用户名完全一致：`Yuxiximyxx/Yuxiximyxx`。
2. 在本目录推送到 `main` 分支：

```bash
git init
git add .
git commit -m "feat: init monochrome genga cobalt-flame github profile"
git branch -M main
git remote add origin https://github.com/Yuxiximyxx/Yuxiximyxx.git
git push -u origin main
```

## 第 3 步：开启 GitHub Actions 自动更新

1. 进入仓库 **Settings → Actions → General → Workflow permissions**，选择 **Read and write permissions** 并保存。
2. 切到 **Actions** 标签页，选中 **Update Genga Profile**，点击 **Run workflow** 手动触发一次。
3. 跑完后，真实 **GitHub 数据统计** 和 **冷黑白 + 苍蓝焰光 Contribution 贪吃蛇** 就会自动提交上线，之后每天北京时间 `08:00` 自动刷新！
