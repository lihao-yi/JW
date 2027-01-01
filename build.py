#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
西游（JW） · 静态站点构建脚本（只用 Python 标准库，无需安装任何依赖）

用法：
    python3 build.py                  读取 data/sites.json → 生成 index.html / sitemap.xml / robots.txt
    python3 build.py --fetch-icons    额外把站点图标下载到 assets/icons 自托管（需要联网，可选）

平时维护只需要改 data/sites.json（或改 table/导航数据表.xlsx 后用工具转 JSON）：
    - 加站点：往某个分类的 items 里追加 {"name": ..., "url": ..., "desc": ...}
    - 加 "hot": true 会在卡片上显示一个 HOT 小标
    - 加分类：往 categories 里追加 {"id", "name", "emoji", "desc", "items": []}
改完保存，重新执行 python3 build.py 即可（GitHub Actions 也会自动执行）。
"""

import argparse
import concurrent.futures
import html
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "data" / "sites.json"
OUT_HTML = ROOT / "index.html"
OUT_SITEMAP = ROOT / "sitemap.xml"
OUT_ROBOTS = ROOT / "robots.txt"
TODAY = date.today().isoformat()
DATE_DOT = date.today().strftime("%Y.%m.%d")

# 每个分类一个点缀色（用于分类标记、编号与图标底色），颜色在 style.css 的 .c-<id> 里按暗/亮主题定义；
# 未匹配的分类按顺序循环取色（内联变量兜底）
KNOWN_CATS = {"llm", "cloud", "devapi", "apitools", "freeapi", "vpn", "proxy"}
FALLBACK_COLORS = ["#818cf8", "#22d3ee", "#a78bfa", "#fbbf24", "#f472b6", "#34d399", "#fb923c"]


def esc(text):
    return html.escape(str(text), quote=True)


def fill(tpl, **kw):
    out = tpl
    for k, v in kw.items():
        out = out.replace("{{" + k + "}}", str(v))
    return out


def host_of(url):
    try:
        return urlparse(url).netloc.lower()
    except Exception:
        return ""


def initials(name):
    for ch in name:
        if ch.isalnum():
            return ch.upper()
    return "★"


# ---------------------------------------------------------------- 图形片段
# 品牌标识：极光渐变圆角方 + 几何笔画「西」字标（矢量路径，跨系统渲染一致）
LOGO_SVG = (
    '<span class="logo-mark" aria-hidden="true"><svg viewBox="0 0 48 48" fill="none">'
    '<path d="M10 13h28" stroke="#fff" stroke-width="4.2" stroke-linecap="round"/>'
    '<path d="M12.5 20.5h23V35h-23z" stroke="#fff" stroke-width="3.6" stroke-linejoin="round"/>'
    '<path d="M18.8 20.5l-1.2 9.6" stroke="#fff" stroke-width="3" stroke-linecap="round"/>'
    '<path d="M28.6 20.5v8.2c0 1.7 1.3 2.6 2.8 2.6h1.2" stroke="#fff" stroke-width="3" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg></span>'
)

ICON_MOON = ('<svg class="ico-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
             '<path d="M20.5 14.2A8.6 8.6 0 1 1 9.8 3.5a7 7 0 0 0 10.7 10.7z"/></svg>')

ICON_SUN = ('<svg class="ico-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<circle cx="12" cy="12" r="4"/>'
            '<path d="M12 2.5v2.2M12 19.3v2.2M4.2 4.2l1.6 1.6M18.2 18.2l1.6 1.6M2.5 12h2.2M19.3 12h2.2'
            'M4.2 19.8l1.6-1.6M18.2 5.8l1.6-1.6"/></svg>')

ICON_GITHUB = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
               'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
               '<path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.87a3.37 3.37 0 0 0-.94-2.61c3.14-.35 6.44-1.54 '
               '6.44-7A5.44 5.44 0 0 0 20 4.77 5.07 5.07 0 0 0 19.91 1S18.73.65 16 2.48a13.38 13.38 0 0 0-7 0'
               'C6.27.65 5.09 1 5.09 1A5.07 5.07 0 0 0 5 4.77a5.44 5.44 0 0 0-1.5 3.78c0 5.42 3.3 6.61 '
               '6.44 7A3.37 3.37 0 0 0 9 18.13V22"/></svg>')

ICON_SEARCH = ('<svg class="search-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
               'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
               '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.8-3.8"/></svg>')

ICON_X = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
          'stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>')

ICON_UP = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
           'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
           '<path d="M12 19V5"/><path d="M5.5 11.5L12 5l6.5 6.5"/></svg>')

ICON_ARROW = ('<svg class="arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" '
              'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
              '<path d="M7 17L17 7"/><path d="M9 7h8v8"/></svg>')


# ---------------------------------------------------------------- 组件渲染
def render_card(item, cat_name, index, local_icons=None):
    name = item["name"]
    url = item["url"]
    desc = item.get("desc", "")
    host = host_of(url)
    search = "%s %s %s %s" % (name, desc, cat_name, host)
    fb = initials(name)
    remote_icon = "https://api.iowen.cn/favicon/%s.png" % host
    ddg_icon = "https://icons.duckduckgo.com/ip3/%s.ico" % host
    local_icon = (local_icons or {}).get(host)
    if local_icon:
        primary_icon, backup_icon = local_icon, remote_icon
    else:
        primary_icon, backup_icon = remote_icon, ddg_icon
    hot = '<span class="hot">HOT</span>' if item.get("hot") else ''
    delay = min(index, 10)
    return (
        '<a class="card" style="--i:%d" href="%s" target="_blank" rel="noreferrer noopener" data-s="%s">'
        '<span class="card-top">'
        '<span class="ico"><span class="ico-fb">%s</span>'
        '<img src="%s" data-alt="%s" alt="" width="22" height="22" loading="lazy" decoding="async" '
        'referrerpolicy="no-referrer" onerror="__navIcon(this)"></span>'
        '<span class="nm">%s</span>%s</span>'
        '<span class="ds">%s</span>'
        '<span class="card-foot"><span class="host">%s</span>%s</span>'
        '</a>'
    ) % (delay, esc(url), esc(search.lower()), esc(fb), esc(primary_icon), esc(backup_icon),
         esc(name), hot, esc(desc), esc(host), ICON_ARROW)


def render_section(cat, items, idx, local_icons=None):
    cid = cat["id"]
    cls = "cat c-%s" % cid if cid in KNOWN_CATS else "cat"
    style = "" if cid in KNOWN_CATS else ' style="--c:%s"' % FALLBACK_COLORS[(idx - 1) % len(FALLBACK_COLORS)]
    cards = "\n".join(render_card(it, cat["name"], i, local_icons) for i, it in enumerate(items))
    return (
        '<section class="%s" id="%s" data-cat="%s"%s>\n'
        '  <header class="cat-head">\n'
        '    <span class="cat-no" aria-hidden="true">%02d</span>\n'
        '    <div class="cat-titles">\n'
        '      <h2 class="cat-title"><i class="cat-mark" aria-hidden="true"></i>%s</h2>\n'
        '      <p class="cat-desc">%s</p>\n'
        '    </div>\n'
        '    <span class="cat-count"><b>%d</b> 个入口</span>\n'
        '  </header>\n'
        '  <div class="grid">\n%s\n  </div>\n'
        '</section>'
    ) % (esc(cls), esc(cid), esc(cid), style, idx, esc(cat["name"]), esc(cat.get("desc", "")),
         len(items), cards)


def render_tab(cat_id, label, count, active=False):
    cls = "tab is-active" if active else "tab"
    return ('<button class="%s" type="button" data-cat="%s">%s<span class="tab-n">%d</span></button>'
            % (cls, esc(cat_id), esc(label), count))


def render_toc(cat_id, label, count, idx):
    cls = "toc-item c-%s" % cat_id if cat_id in KNOWN_CATS else "toc-item"
    style = "" if cat_id in KNOWN_CATS else ' style="--c:%s"' % FALLBACK_COLORS[(idx - 1) % len(FALLBACK_COLORS)]
    return (
        '<a class="%s" href="#%s" data-cat="%s"%s><span class="toc-no">%02d</span>'
        '<span class="toc-name">%s</span><span class="toc-dots" aria-hidden="true"></span>'
        '<span class="toc-n">%d</span></a>'
    ) % (cls, esc(cat_id), esc(cat_id), style, idx, esc(label), count)


# ---------------------------------------------------------------- 可选：下载图标自托管
def fetch_icons(hosts, icons_dir, workers=16, timeout=5):
    """把站点图标下载到 assets/icons/，返回 {host: 相对路径}。失败则跳过，站点继续用在线接口。"""
    icons_dir.mkdir(parents=True, exist_ok=True)
    mapping = {}

    def one(host):
        for url in ("https://api.iowen.cn/favicon/%s.png" % host,
                    "https://icons.duckduckgo.com/ip3/%s.ico" % host):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 xiyou-jw-builder"})
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    if getattr(resp, "status", 200) != 200:
                        continue
                    data = resp.read(300000)
            except Exception:
                continue
            if data[:8] == b"\x89PNG\r\n\x1a\n":
                ext = ".png"
            elif data[:4] == b"\x00\x00\x01\x00":
                ext = ".ico"
            elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
                ext = ".webp"
            else:
                continue
            fname = host.replace(":", "_") + ext
            try:
                (icons_dir / fname).write_bytes(data)
            except Exception:
                continue
            return host, "assets/icons/" + fname
        return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for res in pool.map(one, sorted(hosts)):
            if res:
                mapping[res[0]] = res[1]
    if not mapping:
        try:
            icons_dir.rmdir()
        except OSError:
            pass
    return mapping


# ---------------------------------------------------------------- 页面模板
PAGE_TEMPLATE = """<!doctype html>
<html lang="zh-CN" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{{TITLE}}</title>
<meta name="description" content="{{DESC}}">
<meta name="keywords" content="{{KEYWORDS}}">
<meta name="author" content="{{NAME}}">
<meta name="robots" content="index,follow">
<meta name="theme-color" content="#060913">
<meta name="color-scheme" content="dark light">
<link rel="canonical" href="{{CANON}}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{{NAME}}">
<meta property="og:title" content="{{TITLE}}">
<meta property="og:description" content="{{DESC}}">
<meta property="og:url" content="{{CANON}}">
<meta property="og:locale" content="zh_CN">
<meta name="twitter:card" content="summary">
<link rel="icon" type="image/svg+xml" href="assets/favicon.svg">
<link rel="stylesheet" href="assets/css/style.css">
<script>/* 提前确定主题，避免闪烁（默认深色 · 极光玻璃；浅色为「极昼」备选） */(function(){try{var t=localStorage.getItem('xy-theme-v2');if(t!=='dark'&&t!=='light'){t='dark';}document.documentElement.dataset.theme=t;}catch(e){}})();</script>
<script>/* 站点图标加载失败时的降级：备用源 → 分类色首字母 */window.__navIcon=function(img){if(img.complete&&img.naturalWidth>0)return;var alt=img.getAttribute('data-alt');if(alt){img.removeAttribute('data-alt');img.src=alt;setTimeout(function(){window.__navIcon(img);},5000);return;}var box=img.parentNode;if(box){box.classList.add('no-img');if(img.parentNode)img.parentNode.removeChild(img);}};</script>
<script type="application/ld+json">{{LD}}</script>
</head>
<body>
<div class="bg" aria-hidden="true">
  <span class="orb orb-a"></span>
  <span class="orb orb-b"></span>
  <span class="orb orb-c"></span>
  <i class="bg-grid"></i>
  <i class="bg-noise"></i>
</div>

<header class="topbar">
  <div class="container topbar-inner">
    <a class="brand" href="#top" aria-label="{{NAME}}">
      {{LOGO}}
      <span class="brand-lockup">
        <span class="brand-line"><span class="brand-name">{{BRAND_MAIN}}</span>{{BRAND_CODE}}</span>
        <span class="brand-sub">JOURNEY WEST</span>
      </span>
    </a>
    <div class="topbar-actions">
      <a class="gh-link" href="{{GITHUB}}" target="_blank" rel="noreferrer noopener">{{GITHUB_ICON}}<span>GitHub</span></a>
      <button class="icon-btn" id="themeBtn" type="button" aria-label="切换深浅色" title="切换深浅色">{{MOON}}{{SUN}}</button>
    </div>
  </div>
</header>

<main id="top">
<section class="masthead container">
  <div class="mast-copy">
    <p class="eyebrow"><i class="eyebrow-mark" aria-hidden="true"></i><span>API · AI · VPN 导航图鉴</span><span class="eyebrow-vol">Vol. {{YEAR}}</span></p>
    <h1 class="mast-title">{{H1}}</h1>
    <p class="mast-sub">{{SUB}}</p>
    <div class="mast-foot">
      <div class="stats">
        <div class="stat"><b>{{TOTAL}}</b><span>个入口</span></div>
        <div class="stat"><b>{{CATCOUNT}}</b><span>个分类</span></div>
        <div class="stat"><b class="stat-date">{{DATE_DOT}}</b><span>最后更新</span></div>
      </div>
      <button class="rand-btn" id="randBtn" type="button">随机逛一个 <span aria-hidden="true">↗</span></button>
    </div>
  </div>
  <aside class="toc" aria-label="目录">
    <div class="toc-head"><span>目录</span><i>CONTENTS</i></div>
    <nav class="toc-list">
{{TOC}}
    </nav>
  </aside>
</section>

<div class="indexbar" id="tabs">
  <div class="container indexbar-inner">
    <nav class="tabs" aria-label="分类切换">
{{TABS}}
    </nav>
    <form class="search" role="search" onsubmit="return false">
      {{SEARCH_ICON}}
      <input id="q" type="search" placeholder="搜索平台 / 接口 / 域名" aria-label="搜索站点" autocomplete="off" spellcheck="false" enterkeyhint="search">
      <button class="clear" id="clearBtn" type="button" aria-label="清空搜索" hidden>{{X_ICON}}</button>
    </form>
  </div>
</div>

<div class="container shell" id="dir">
  <div class="result-bar" id="resultBar" hidden>
    <span>关键词「<b id="resultWord"></b>」· 找到 <b id="resultNum">0</b> 个入口</span>
    <button id="resetBtn" type="button">清除搜索</button>
  </div>
{{SECTIONS}}
  <div class="empty" id="empty" hidden>
    <div class="empty-mark" aria-hidden="true">∅</div>
    <p class="empty-title">没有找到与「<span id="emptyWord"></span>」相关的入口</p>
    <p class="empty-sub">换个关键词试试，或者 <button id="resetBtn2" type="button">查看全部入口</button></p>
  </div>
  <noscript><p class="noscript-tip">当前浏览器未启用 JavaScript，搜索与分类筛选不可用，其余内容正常显示。</p></noscript>
</div>
</main>

<footer class="footer">
  <div class="container footer-inner">
    <div class="footer-top">
      <a class="footer-brand" href="#top" aria-label="{{NAME}}">
        {{LOGO}}
        <span class="brand-lockup">
          <span class="brand-line"><span class="brand-name">{{BRAND_MAIN}}</span>{{BRAND_CODE}}</span>
          <span class="brand-sub">JOURNEY WEST</span>
        </span>
      </a>
      <div class="footer-links">
        <a href="{{GITHUB}}" target="_blank" rel="noreferrer noopener">GitHub ↗</a>
        <a href="#top">回到顶部 ↑</a>
      </div>
    </div>
    <p class="footer-note">{{FOOTER}}</p>
    <p class="footer-copy">© {{YEAR}} {{NAME}} · 各站点内容与商标归其所有者所有，本站仅作导航收录 · 最后更新 {{DATE}}</p>
  </div>
</footer>

<button class="to-top" id="toTop" type="button" aria-label="回到顶部" title="回到顶部">{{UP_ICON}}</button>

<script src="assets/js/app.js"></script>
</body>
</html>
"""


# ---------------------------------------------------------------- 主流程
def load_data():
    """读取 data/sites.json，出错时给出人话提示（Actions 日志里也能一眼看懂）。"""
    if not DATA_FILE.exists():
        sys.exit("找不到 %s —— 请确认 data/sites.json 还在仓库里（没有被改名或删除）。" % DATA_FILE)
    raw = DATA_FILE.read_text(encoding="utf-8-sig")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        sys.exit(
            "data/sites.json 不是合法的 JSON：第 %d 行第 %d 列附近（%s）。\n"
            "常见原因：上传/粘贴时被截断、漏了逗号或引号、用了中文标点。\n"
            "建议：重新用 table/导航数据表.xlsx 转一次 JSON 再上传。" % (e.lineno, e.colno, e.msg)
        )
    if not isinstance(data, dict) or "site" not in data or "categories" not in data:
        sys.exit("data/sites.json 结构不对：需要包含 site 和 categories 两个字段，请重新从表格导出。")
    return data


def build(fetch_icon_files=False):
    data = load_data()
    site = data["site"]
    categories = data.get("categories", [])

    if not categories:
        sys.exit("data/sites.json 里没有任何分类，已中止构建。")

    # 可选：下载图标自托管
    local_icons = {}
    if fetch_icon_files:
        hosts = set()
        for cat in categories:
            for it in cat.get("items", []):
                h = host_of(it.get("url", ""))
                if h:
                    hosts.add(h)
        local_icons = fetch_icons(hosts, ROOT / "assets" / "icons")
        print("已下载图标 %d / %d 个到 assets/icons/（其余继续使用在线图标接口）" % (len(local_icons), len(hosts)))

    # 组装区块、分类标签与目录
    section_html = []
    tab_html = []
    toc_html = []
    total = 0
    seq = 0

    for i, cat in enumerate(categories, 1):
        items = cat.get("items", [])
        if not items:
            continue
        seq += 1
        section_html.append(render_section(cat, items, seq, local_icons))
        tab_html.append(render_tab(cat["id"], cat["name"], len(items)))
        toc_html.append(render_toc(cat["id"], cat["name"], len(items), seq))
        total += len(items)

    cat_count = seq
    tab_html.insert(0, render_tab("all", "全部", total, active=True))

    # 品牌名拆分：如「西游（JW）」→ 主名「西游」+ 字母徽标「JW」
    full_name = site.get("name", "导航")
    m_brand = re.match(r"^\s*([^（(]+?)\s*[（(]([^）)]+)[）)]\s*$", full_name)
    if m_brand:
        brand_main, brand_code = m_brand.group(1), m_brand.group(2)
        brand_code_html = '<span class="brand-code">%s</span>' % esc(brand_code)
    else:
        brand_main, brand_code_html = full_name, ""

    # 标题高亮
    h1_source = site.get("heroTitle", site["name"])
    highlight = site.get("heroHighlight", "")
    if highlight and highlight in h1_source:
        h1_html = esc(h1_source).replace(esc(highlight), '<span class="hl">%s</span>' % esc(highlight), 1)
    else:
        h1_html = '<span class="hl">%s</span>' % esc(h1_source)

    base_url = site.get("url", "https://www.example.com").rstrip("/")
    canon = base_url + "/"
    ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": site["name"],
        "alternateName": site.get("title", site["name"]),
        "url": canon,
        "description": site.get("description", ""),
        "inLanguage": "zh-CN",
    }, ensure_ascii=False)

    page = fill(
        PAGE_TEMPLATE,
        TITLE=esc(site.get("title", site["name"])),
        DESC=esc(site.get("description", "")),
        KEYWORDS=esc(site.get("keywords", "")),
        NAME=esc(site.get("name", "导航")),
        BRAND_MAIN=esc(brand_main),
        BRAND_CODE=brand_code_html,
        CANON=esc(canon),
        LD=ld.replace("</", "<\\/"),
        LOGO=LOGO_SVG,
        MOON=ICON_MOON,
        SUN=ICON_SUN,
        GITHUB=esc(site.get("github", "https://github.com")),
        GITHUB_ICON=ICON_GITHUB,
        TOTAL=total,
        CATCOUNT=cat_count,
        H1=h1_html,
        SUB=esc(site.get("heroSub", "")),
        SEARCH_ICON=ICON_SEARCH,
        X_ICON=ICON_X,
        TOC="\n".join("      " + t for t in toc_html),
        TABS="\n".join("      " + t for t in tab_html),
        SECTIONS="\n".join(section_html),
        FOOTER=esc(site.get("footer", "")),
        UP_ICON=ICON_UP,
        YEAR=date.today().year,
        DATE=TODAY,
        DATE_DOT=DATE_DOT,
    )
    OUT_HTML.write_text(page, encoding="utf-8")

    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        '  <url>\n'
        '    <loc>%s</loc>\n'
        '    <lastmod>%s</lastmod>\n'
        '    <changefreq>daily</changefreq>\n'
        '    <priority>1.0</priority>\n'
        '  </url>\n'
        '</urlset>\n'
    ) % (esc(canon), TODAY)
    OUT_SITEMAP.write_text(sitemap, encoding="utf-8")

    OUT_ROBOTS.write_text("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % base_url, encoding="utf-8")

    print("构建完成：%d 个站点 / %d 个分类 → %s" % (total, cat_count, OUT_HTML.name))
    print("同时更新：%s、%s" % (OUT_SITEMAP.name, OUT_ROBOTS.name))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="西游（JW） · 静态站点构建脚本")
    parser.add_argument("--fetch-icons", action="store_true",
                        help="把站点图标下载到 assets/icons 自托管（需要联网，可选项）")
    args = parser.parse_args()
    build(fetch_icon_files=args.fetch_icons)
