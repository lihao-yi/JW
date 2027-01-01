# 西游（JW） · 静态网址导航站

一个**零依赖、零构建工具**的纯静态导航网站，为 GitHub Pages 量身定做：
把整个文件夹丢进 GitHub 仓库，开启 Pages，绑定自己的域名就能上线。

当前内置 **149 个入口 / 7 个分类**，只收两类东西：**API 相关网站** 和 **VPN / 代理工具**。

| 分类 | 数量 | 内容 |
| --- | --- | --- |
| 🤖 AI 大模型 API | 26 | OpenAI、Claude、Gemini、DeepSeek、通义、千帆、智谱、Kimi、硅基流动、OpenRouter… |
| ☁️ 云与开放平台 | 26 | 阿里云、腾讯云、华为云、高德、微信/支付宝/飞书/钉钉/抖音开放平台… |
| 🧩 开发者服务 API | 25 | Stripe、Twilio、SendGrid、Cloudflare、GitHub、Supabase、Auth0、OpenWeather… |
| 🛠️ API 工具与目录 | 18 | Postman、Apifox、Hoppscotch、Swagger、RapidAPI、Public APIs、MockAPI… |
| 🎁 免费 API 接口 | 14 | 韩小韩 API、夏柔 API、故梦 API、UomgAPI、AlAPI、聚合数据、极速数据… |
| 🛡️ VPN 服务 | 18 | NordVPN、ExpressVPN、Surfshark、Proton VPN、Mullvad、Astrill… |
| 🧭 代理客户端与自建 | 22 | Clash Verge Rev、v2rayN、sing-box、Mihomo、Hiddify、WireGuard、Tailscale… |

### 界面亮点

- **极光玻璃科技风**（默认暗夜极光，可一键切「极昼」浅色，记忆偏好）：深空底色 + 流动极光光晕 + 淡网格背景；磨砂玻璃面板与卡片、渐变光边、渐变高亮标题、霓虹光点分类标记
- **品牌标识**：极光渐变圆角方 + 矢量几何「西」字标（不依赖系统字体），字标为「西游」+ JW 徽章 + JOURNEY WEST 副标，同款图形同步 favicon 与 404 页
- **刊头 + 目录**：渐变标题 + 玻璃统计胶囊 + 右侧可点击玻璃目录（每个分类带专属光点颜色）
- **吸顶分类索引条**：全部 / 7 个分类文字标签（渐变下划线激活态 + 渐变光晕）+ 搜索框，支持 `#llm`、`#vpn` 这样的地址直接定位到某个分类
- **顶栏常驻搜索框**：按名称 / 描述 / 分类 / 域名即时过滤，`/` 或 `⌘K` 聚焦，`Esc` 清空；搜索时自动跨全部分类
- **卡片细节**：玻璃卡面 + 1px 光边 + 圆角，悬停上浮并跟随鼠标指针亮起聚光、渐变描边发光；HOT 渐变徽标、分类色发光图标兜底、滚动入场错峰动画
- 随机逛一个、回到顶部、同风格玻璃 404 页
- SEO：静态直出 HTML、`sitemap.xml`、`robots.txt`、canonical、Open Graph、JSON-LD

---

## 一、目录结构

```
xiyou-jw/
├── 转换表格为JSON.bat       # ★ Windows 双击：表格 → data/sites.json（没装 Python 会自动打开浏览器版）
├── index.html              # 构建产物（已预生成，可直接双击打开预览）
├── 404.html                # GitHub Pages 自定义 404 页
├── sitemap.xml / robots.txt# 构建产物（SEO 用）
├── data/
│   └── sites.json          # 网站实际读取的数据（由表格转出；以后更新只上传这一个文件）
├── table/
│   └── 导航数据表.xlsx      # ★ 可视化数据管理表：站点 / 分类 / 站点设置（Excel、WPS 里改）
├── tools/
│   ├── table_to_json.py    # 表格 → data/sites.json（命令行，带校验，纯标准库）
│   └── table-to-json.html  # 表格 → data/sites.json（浏览器拖拽版，零安装，纯本地运行）
├── assets/
│   ├── css/style.css       # 全部样式（改主题色看最上面 :root 变量）
│   ├── js/app.js           # 交互脚本（Tab 切换 / 搜索 / 主题 / 动画）
│   └── favicon.svg         # 站点图标（可换成自己的）
├── build.py                # 构建脚本：data/sites.json → index.html / sitemap.xml / robots.txt
├── .github/workflows/pages.yml  # GitHub Pages 自动构建 + 部署
├── .nojekyll               # 告诉 GitHub Pages 不要用 Jekyll 处理（必须保留）
└── README.md
```

---

## 二、三步上线

### 第 1 步：传到 GitHub

1. 在 GitHub 新建一个仓库，例如 `xiyou-jw`（公开仓库才能用免费 GitHub Pages），**不要**勾选 "Add a README"。
2. 把本文件夹里的**所有内容**（注意包含隐藏文件 `.nojekyll`、`.github`、`.gitignore`）上传到仓库根目录。
   - 网页端：进入仓库 → `Add file` → `Upload files` → 全选拖进去 → Commit。
   - 或命令行：

     ```bash
     cd xiyou-jw
     git init -b main
     git add .
     git commit -m "init: 西游（JW）"
     git remote add origin https://github.com/你的用户名/xiyou-jw.git
     git push -u origin main
     ```

### 第 2 步：开启 GitHub Pages（推荐 GitHub Actions 方式）

1. 仓库 **Settings → Pages → Source** 选 **GitHub Actions**。
2. 去 **Actions** 页等 `Build & Deploy to GitHub Pages` 跑完（约 1 分钟）。
3. 访问 `https://你的用户名.github.io/xiyou-jw/`。

> 备用方式：**Source 选 Deploy from a branch → `main` → `/ (root)`**，仓库里已有构建好的 `index.html` 可直接用；
> 但这种方式**不会自动重建**——改了 `data/sites.json` 后还要本地跑 `python3 build.py` 再把 `index.html` 一起提交。
> 想做到「以后只上传 JSON 就生效」，Source 请选 **GitHub Actions**。

### 第 3 步：绑定自己的域名

1. 域名服务商（阿里云 / 腾讯云 / Cloudflare 等）买域名，DNS 可托管到 Cloudflare（可选）。
2. 仓库 **Settings → Pages → Custom domain** 填 `你的域名.com`，Save。
3. 到域名后台加解析记录（GitHub 官方地址）：

   | 类型 | 主机记录 | 记录值 |
   | --- | --- | --- |
   | A | `@` | `185.199.108.153` |
   | A | `@` | `185.199.109.153` |
   | A | `@` | `185.199.110.153` |
   | A | `@` | `185.199.111.153` |
   | AAAA | `@` | `2606:50c0:8000::153` |
   | AAAA | `@` | `2606:50c0:8001::153` |
   | AAAA | `@` | `2606:50c0:8002::153` |
   | AAAA | `@` | `2606:50c0:8003::153` |
   | CNAME | `www` | `你的用户名.github.io` |

4. 等生效（10 分钟～几小时），勾选 **Enforce HTTPS**。
5. 把 `data/sites.json` 里 `"url": "https://www.example.com"` 改成你的真实网址（用于 sitemap / canonical）。

> ⚠️ 不要给根域名配别的 A 记录；不要用 `*` 泛解析。GitHub Pages / Cloudflare 等境外托管无需 ICP 备案。

---

## 三、日常更新：改表格 → 转 JSON → 只上传 sites.json

数据只有一条流向：**`table/导航数据表.xlsx`（可视化表格） → `data/sites.json`（网站数据） → `index.html`（自动构建发布）**。
以后加网站、改网址、换文案，只需要动表格和 `sites.json`。

### 1. 管理表格长什么样

`table/导航数据表.xlsx` 共 4 张子表（Excel / WPS 直接打开）：

| 子表 | 用途 | 列 |
| --- | --- | --- |
| 使用说明 | 填表规则与步骤一览 | — |
| 站点 | 日常主要改这里：149 条网站入口 | 分类ID / 站点名称 / 网址 / 描述 / HOT |
| 分类 | 分类顺序 = 网站顶部 Tab 顺序 | 分类ID / 分类名称 / Emoji / 分类描述 / 站点数（公式自动统计） |
| 站点设置 | 站点名称、SEO 标题描述、首屏文案、域名、GitHub 链接 | 字段 / 值 / 说明 |

- 「站点」表的**分类ID 是下拉选择**（来自「分类」表），先加分类再填站点
- **HOT** 填 `是` 显示 HOT 小标，留空不显示
- 网址必须带 `https://` 或 `http://`；同一网址别收两次（会提醒）
- **不要改子表名称和表头文字**，转换程序靠它们识别列

### 2. 把表格转成 JSON（三选一，结果字节级一致）

**方式 A · Windows 双击 `转换表格为JSON.bat`（最省事）**

在项目根目录双击 `转换表格为JSON.bat`：自动调用 Python 读取 `table/导航数据表.xlsx` → 生成 `data/sites.json`，并顺手刷新本地 `index.html`。电脑上没有 Python 时会自动打开下方的浏览器版转换器。

**方式 B · 浏览器（零安装）**

双击打开 `tools/table-to-json.html`（部署后也可访问 `https://你的域名/tools/table-to-json.html`），把 `导航数据表.xlsx` 拖进页面 → 自动校验并显示「x 个站点 / y 个分类」→ 点 **下载 sites.json**。全程在浏览器本地运行，文件不会上传，Mac / Windows 通用。

**方式 C · 命令行**

```bash
python3 tools/table_to_json.py                       # 读 table/导航数据表.xlsx → 覆盖 data/sites.json
python3 tools/table_to_json.py 表格.xlsx 输出.json   # 也可以指定其它路径
```

纯 Python 标准库，不需要 `pip install`；校验不通过会列出**具体行号**并且不覆盖旧文件。

### 3. 只上传 sites.json，网站自动更新

> 前提：仓库 **Settings → Pages → Source = GitHub Actions**（只需要设置一次，之后每次提交都会自动重建 + 发布）。

1. 打开 GitHub 仓库的 `data/sites.json` → 右上角铅笔图标 → 全选删掉 → 粘贴新 JSON → **Commit changes**；
2. 或者 `Add file → Upload files`，把下载的 `sites.json` 拖进去覆盖同名文件 → Commit；
3. 等约 1 分钟 Actions 跑完，刷新网站即可看到更新——**不用改 `index.html`，也不用重新上传压缩包**。

> 本地想先看效果：转完 JSON 后执行 `python3 build.py`，再双击 `index.html`（或 `python3 -m http.server 8000`）。

### 4. 也可以直接改 `data/sites.json`（与表格等价）

```jsonc
{
  "site": {
    "name": "西游（JW）",
    "title": "西游（JW） · ……",          // <title> 与分享标题
    "url": "https://www.example.com",     // 你的正式网址（sitemap / canonical 用）
    "github": "https://github.com/…",     // 顶栏与页脚的 GitHub 链接
    "heroTitle": "所有 API 入口，一站直达",
    "heroHighlight": "一站直达",           // 大标题里变渐变色的那一段
    "heroSub": "……", "footer": "……"
  },
  "categories": [
    {
      "id": "llm", "name": "AI 大模型 API", "emoji": "🤖", "desc": "……",
      "items": [
        { "name": "OpenAI Platform", "url": "https://platform.openai.com", "desc": "……", "hot": true },
        { "name": "Kimi 开放平台", "url": "https://platform.kimi.com", "desc": "……" }
      ]
    }
  ]
}
```

- **加站点**：往对应分类 `items` 里追加 `{"name","url","desc"}`，可选 `"hot": true`
- **加分类**：往 `categories` 追加 `{"id","name","emoji","desc","items":[]}`（`id` 用英文小写，会变成 Tab 的 `#id` 锚点）
- 数组顺序就是页面与 Tab 的顺序；改完保存，`git push` / 网页提交即可触发自动构建

`build.py` 同样只用标准库。本地预览：直接双击 `index.html`，或 `python3 -m http.server 8000`。

---

## 四、可选配置

### 1. 换主题色

打开 `assets/css/style.css` 最上面，暗夜极光（默认）在 `:root`、极昼浅色在 `html[data-theme="light"]`，改这几个即可全站生效：

```css
--bg:    #060913;   /* 深空底色 */
--text:  #eaf0ff;   /* 正文 */
--accent: #7c9cff;  /* 强调色 */
--grad:  linear-gradient(100deg, #67e8f9 0%, #818cf8 48%, #c084fc 100%);   /* 渐变主色 */
```

每个分类的光点 / 图标点缀色在 `assets/css/style.css` 的 `.c-llm` / `.c-vpn` 等规则里改（暗色与浅色各一套）。
默认主题在 `index.html` 的 `<head>` 内联脚本里（`t='dark'` 改成 `'light'` 即默认浅色）。

### 2. 图标从哪来？

卡片图标按顺序尝试：`api.iowen.cn` → `icons.duckduckgo.com` → 分类色发光首字母（5 秒超时兜底，不会一直空着）。
想让图标跟仓库走：本地执行

```bash
python3 build.py --fetch-icons
```

下载到的图标存进 `assets/icons/` 并改用本地路径（工作流里已带该参数，每次部署自动下；失败的站点继续走在线接口，不影响构建）。

### 3. 想再加功能

- **访问统计**：接入 Umami Cloud 或 Cloudflare Web Analytics，在 `index.html` `</body>` 前贴一段脚本；
- **点击统计 / 用户投稿**：需要后端，推荐 Cloudflare Workers + D1（免费 10 万请求/天），代码放同仓库用 Wrangler 部署。

---

## 五、常见问题

| 问题 | 解决 |
| --- | --- |
| 打开是 404 | 确认仓库 Public、Settings → Pages 的 Source 已选对；Actions 跑完约 1 分钟生效 |
| 页面没有样式 | 检查 `assets/` 是否完整上传（不要只传 `index.html`）；`.nojekyll` 一起传 |
| 只上传了 `data/sites.json`，网站没变化 | ① Settings → Pages → Source 是否选了 **GitHub Actions**（选 branch 不会自动重建）；② 仓库 **Actions** 页看最新一次 `Build & Deploy` 是否成功（失败点进去有报错信息）；③ 等 1 分钟并强制刷新 |
| 改 json 没变化 | 分支部署要本地跑 `python3 build.py`；Actions 模式下看 Actions 是否构建成功 |
| 表格转 JSON 报错 | 按报错里的行号回表格改：分类ID 不存在/重复、网址没写 `https://`、站点名称为空等，改完重新拖入即可 |
| `.xls` / `.csv` 拖进去没反应 | 转换器只认 `.xlsx`：用 Excel / WPS 打开后「另存为 → Excel 工作簿 (*.xlsx)」 |
| 双击 bat 提示找不到 Python | 脚本会自动帮你打开浏览器版转换器（`tools/table-to-json.html`）；想用 bat 自动转换就安装 Python 3 并勾选 "Add to PATH" |
| 自定义域名验证不过 | DNS 未生效 / A 记录没加满 4 条 / `www` 的 CNAME 没指向 `用户名.github.io`（不带路径） |
| 国内访问慢 | GitHub Pages 常见情况，DNS 放 Cloudflare 会稳一些；或把同一套静态文件部署到 Cloudflare Pages |
| 想删示例站点 | 编辑 `data/sites.json` 删除条目后重新构建即可 |

---

MIT License · 随便改、随便用。
