# 黄籽皓的博客（Hexo + Matery）

- **博客名称**：黄籽皓
- **线上地址**：https://95fzjgf4mh-byte.github.io
- **GitHub 仓库**：https://github.com/95fzjgf4mh-byte/95fzjgf4mh-byte.github.io
  - `main` 分支：Hexo 自动部署生成的静态站点（GitHub Pages 读取此分支根目录）。
  - `source` 分支：完整 Hexo 源码（文章 Markdown、主题 `themes/matery`、站点配置）。
- **本地目录**：`C:\Users\1\WorkBuddy\2026-12-25-22-46-06\huangzihao`
- **静态产物目录**：本目录下的 `public/`（`hexo deploy` 自动把该目录内容发布到 `main` 分支）。

## 环境与主题

- Hexo `8.1.2`，Node.js `v22.23.4`（要求 ≥12，指南离线包为 Hexo 8.1.2），Git `2.55`
- 主题：Matery `2.0.1`（本地 `themes/matery` 目录 + `node_modules` 内包，自包含）
- 包管理镜像：`https://registry.npmmirror.com`（配置在项目内 `.npmrc`）
- 部署方式：`hexo-deployer-git`（HTTPS + Windows 凭据管理器，无需 SSH 22 端口）

## 文章列表

1. 《奇迹·笨小孩》观后感：`source/_posts/miracle-little-boy-review.md`
2. 大学生创业励志片观后感（《中国合伙人》《一点就到家》）：`source/_posts/college-entrepreneurship-film-review.md`

另有关于页、分类页、标签页，以及两个博客之间的导航互链。

## 常用维护命令

在本目录打开终端执行（或先 `cd` 到本目录）：

```bash
npm install                 # 换电脑后首次安装依赖
npm run server              # 本地预览：http://localhost:4000
npx hexo new "新文章标题"   # 新建文章（生成在 source/_posts/ 下）
npm run clean               # 对应 hexo clean
npm run build               # 对应 hexo generate，输出到 public/
npm run deploy              # 对应 hexo deploy，推送到 GitHub Pages 分支
```

一键清理、生成并部署（指南推荐）：

```bash
npx hexo clean && npx hexo generate && npx hexo deploy
```

## 若以后修改 GitHub 用户名（例如改为 huangzihao）

1. 在 GitHub 仓库 Settings 把仓库名改为新的 `<用户名>.github.io`。
2. 修改 `_config.yml`：
   - `url: https://<新用户名>.github.io`
   - `deploy.repo: https://github.com/<新用户名>/<新用户名>.github.io.git`
3. 修改 `themes/matery/_config.yml` 中 `menu` 里指向餐饮数据博客的链接。
4. 本地执行 `git remote set-url origin https://github.com/<新用户名>/<新用户名>.github.io.git`（源码分支）后重新运行一键部署命令。
