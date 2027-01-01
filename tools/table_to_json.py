#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
西游（JW） · 表格 → JSON 转换脚本

把 table/导航数据表.xlsx 转成网站使用的 data/sites.json。

用法（在项目根目录执行）：
    python3 tools/table_to_json.py
    python3 tools/table_to_json.py 表格.xlsx 输出.json

说明：
    - 有 openpyxl 就用 openpyxl 读；没有也能跑（内置纯标准库的 xlsx 读取器，无需 pip install）
    - 读取三张子表：「站点设置」「分类」「站点」，表头文字和子表名不要改
    - 校验不通过（分类ID 不存在、网址没写协议等）会列出具体行号，并且不会覆盖旧文件
    - 不依赖 build.py；转完 JSON 后，本地跑 python3 build.py 或直接上传 data/sites.json 到 GitHub 均可
"""

import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TABLE = ROOT / "table" / "导航数据表.xlsx"
DEFAULT_OUTPUT = ROOT / "data" / "sites.json"

SHEET_SETTINGS = "站点设置"
SHEET_CATS = "分类"
SHEET_SITES = "站点"

REQUIRED_SETTINGS = ["name", "title", "description", "keywords", "url", "github",
                     "heroTitle", "heroHighlight", "heroSub", "footer"]

HOT_TRUE = {"是", "有", "y", "yes", "true", "1", "✓", "√", "✔", "hot", "x"}
HOT_FALSE = {"", "否", "无", "n", "no", "false", "0", "-", "—", "–"}


# ============================================================ 读取 xlsx
def col_to_index(letters):
    """'A' -> 0, 'AB' -> 27"""
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def read_xlsx_stdlib(path):
    """纯标准库读取 xlsx：返回 (sheet 顺序, {sheet 名: {行号: {列序号(0起): 值}}})"""
    NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    RNS = "{http://schemas.openxmlformats.org/package/2006/relationships}"
    RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        shared = []
        if "xl/sharedStrings.xml" in names:
            sroot = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in sroot.findall(NS + "si"):
                shared.append("".join(t.text or "" for t in si.iter(NS + "t")))

        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        rel_map = {r.get("Id"): r.get("Target") for r in rels.findall(RNS + "Relationship")}

        order, sheets = [], {}
        for sh in wb.find(NS + "sheets").findall(NS + "sheet"):
            name = sh.get("name")
            target = rel_map[sh.get(RID)]
            target = target.lstrip("/")
            if not target.startswith("xl/"):
                target = "xl/" + target
            sroot = ET.fromstring(z.read(target))
            rows = {}
            row_seq = 0
            for row in sroot.iter(NS + "row"):
                row_seq = int(row.get("r")) if row.get("r") else row_seq + 1
                cells = {}
                col_seq = 0
                for c in row.findall(NS + "c"):
                    ref = c.get("r") or ""
                    m = re.match(r"([A-Z]+)", ref)
                    ci = col_to_index(m.group(1)) if m else col_seq
                    col_seq = ci + 1
                    t = c.get("t")
                    v = c.find(NS + "v")
                    val = ""
                    if t == "inlineStr":
                        node = c.find(NS + "is")
                        if node is not None:
                            val = "".join(x.text or "" for x in node.iter(NS + "t"))
                    elif t == "s" and v is not None and v.text is not None:
                        idx = int(v.text)
                        val = shared[idx] if idx < len(shared) else ""
                    elif t == "b" and v is not None:
                        val = "TRUE" if v.text == "1" else "FALSE"
                    elif v is not None and v.text is not None:
                        val = v.text
                    if val != "":
                        cells[ci] = val
                rows[row_seq] = cells
            order.append(name)
            sheets[name] = rows
        return order, sheets


def read_xlsx(path):
    try:
        import openpyxl  # type: ignore
    except Exception:
        return read_xlsx_stdlib(path)
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        order = list(wb.sheetnames)
        sheets = {}
        for name in order:
            ws = wb[name]
            rows = {}
            for ri, row in enumerate(ws.iter_rows(values_only=True), 1):
                cells = {}
                for ci, v in enumerate(row):
                    if v is not None and str(v) != "":
                        cells[ci] = v
                if cells:
                    rows[ri] = cells
            sheets[name] = rows
        return order, sheets
    finally:
        wb.close()


def as_text(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def header_map(rows, expect):
    """按第一行表头定位列号；expect: {语义名: 表头文字}；返回 {语义名: 列序号}"""
    head = rows.get(1, {})
    found = {}
    for key, label in expect.items():
        for ci, raw in head.items():
            if as_text(raw) == label:
                found[key] = ci
                break
    missing = [label for key, label in expect.items() if key not in found]
    return found, missing


# ============================================================ 转换逻辑
def convert(order, sheets):
    errors, warnings = [], []

    for name in (SHEET_SETTINGS, SHEET_CATS, SHEET_SITES):
        if name not in sheets:
            errors.append("找不到子表「%s」（当前有：%s）。不要改子表名称。" % (name, "、".join(order)))
    if errors:
        return None, errors, warnings

    # ---------- 站点设置 ----------
    hs, miss = header_map(sheets[SHEET_SETTINGS], {"key": "字段", "val": "值"})
    if miss:
        return None, ["「站点设置」表头缺少：%s（第一行应为 字段 | 值 | 说明）" % "、".join(miss)], warnings
    site = {}
    for rn in sorted(sheets[SHEET_SETTINGS]):
        if rn == 1:
            continue
        row = sheets[SHEET_SETTINGS][rn]
        key = as_text(row.get(hs["key"]))
        if not key:
            continue
        site[key] = as_text(row.get(hs["val"]))
    for k in REQUIRED_SETTINGS:
        if k not in site:
            warnings.append("「站点设置」缺少字段「%s」，将按空值写入" % k)
            site[k] = ""
    if not site.get("name"):
        errors.append("「站点设置」的 name（站点名称）不能为空")
    if site.get("url") and not re.match(r"^https?://", site["url"]):
        errors.append("「站点设置」的 url 需以 http:// 或 https:// 开头（现在是：%s）" % site["url"])
    if not site.get("heroHighlight"):
        site["heroHighlight"] = ""
    elif site.get("heroTitle") and site["heroHighlight"] not in site["heroTitle"]:
        warnings.append("heroHighlight「%s」不在 heroTitle 原文里，页面会把整句大标题变成渐变色" % site["heroHighlight"])

    # ---------- 分类 ----------
    hc, miss = header_map(sheets[SHEET_CATS], {"id": "分类ID", "name": "分类名称", "emoji": "Emoji", "desc": "分类描述"})
    if miss:
        return None, ["「分类」表头缺少：%s（第一行应为 分类ID | 分类名称 | Emoji | 分类描述 | 站点数（自动））" % "、".join(miss)], warnings
    cats, cat_index = [], {}
    for rn in sorted(sheets[SHEET_CATS]):
        if rn == 1:
            continue
        row = sheets[SHEET_CATS][rn]
        cid = as_text(row.get(hc["id"]))
        if not cid:
            # 只要这一行其余列也是空的就当空行跳过，否则提示
            if any(as_text(row.get(ci)) for ci in row):
                errors.append("「分类」第 %d 行缺少分类ID" % rn)
            continue
        if not re.match(r"^[a-z0-9][a-z0-9_-]*$", cid):
            warnings.append("「分类」第 %d 行：分类ID「%s」建议只用小写英文、数字、- 或 _（它会成为网址里的 #锚点）" % (rn, cid))
        if cid in cat_index:
            errors.append("「分类」第 %d 行：分类ID「%s」重复了（第一次出现在第 %d 行）" % (rn, cid, cat_index[cid]))
            continue
        cname = as_text(row.get(hc["name"]))
        if not cname:
            errors.append("「分类」第 %d 行：分类名称为空" % rn)
            continue
        cat_index[cid] = rn
        cats.append({"id": cid, "name": cname, "emoji": as_text(row.get(hc["emoji"])),
                     "desc": as_text(row.get(hc["desc"])), "items": []})
    if not cats:
        errors.append("「分类」表里没有任何分类，至少保留 1 个")
    cats_by_id = {c["id"]: c for c in cats}

    # ---------- 站点 ----------
    hs2, miss = header_map(sheets[SHEET_SITES], {"cat": "分类ID", "name": "站点名称", "url": "网址", "desc": "描述", "hot": "HOT"})
    if miss:
        return None, ["「站点」表头缺少：%s（第一行应为 分类ID | 站点名称 | 网址 | 描述 | HOT）" % "、".join(miss)], warnings
    seen_url, dup = {}, []
    total = 0
    for rn in sorted(sheets[SHEET_SITES]):
        if rn == 1:
            continue
        row = sheets[SHEET_SITES][rn]
        vals = [as_text(row.get(hs2[k])) for k in ("cat", "name", "url", "desc", "hot")]
        if not any(vals):
            continue
        catid, name, url, desc, hot_raw = vals
        bad = False
        if not catid:
            errors.append("「站点」第 %d 行：分类ID 为空" % rn)
            bad = True
        elif catid not in cats_by_id:
            errors.append("「站点」第 %d 行（%s）：分类ID「%s」在「分类」表里不存在" % (rn, name or "未命名", catid))
            bad = True
        if not name:
            errors.append("「站点」第 %d 行：站点名称为空" % rn)
            bad = True
        if not url:
            errors.append("「站点」第 %d 行（%s）：网址为空" % (rn, name or "未命名"))
            bad = True
        elif not re.match(r"^https?://\S+$", url):
            errors.append("「站点」第 %d 行（%s）：网址「%s」需以 http:// 或 https:// 开头（不能带空格）" % (rn, name or "未命名", url))
            bad = True
        hot = False
        hk = hot_raw.lower()
        if hk in HOT_TRUE:
            hot = True
        elif hk not in HOT_FALSE:
            warnings.append("「站点」第 %d 行（%s）：HOT 列的值「%s」看不懂，按「否」处理（请填 是 / 否 / 留空）" % (rn, name or "未命名", hot_raw))
        if bad:
            continue
        norm = url.lower().rstrip("/")
        if norm in seen_url:
            dup.append((rn, name, seen_url[norm]))
        else:
            seen_url[norm] = name
        item = {"name": name, "url": url, "desc": desc}
        if hot:
            item["hot"] = True
        cats_by_id[catid]["items"].append(item)
        total += 1

    for rn, name, first in dup:
        warnings.append("「站点」第 %d 行（%s）：网址与「%s」重复，已保留两条，确认是否删掉一条" % (rn, name, first))
    for c in cats:
        if not c["items"]:
            warnings.append("分类「%s」(%s) 下没有站点，页面不会显示这个分类" % (c["name"], c["id"]))

    if errors:
        return None, errors, warnings

    # 站点字段顺序：固定顺序在前，额外字段（如果用户自己加了）按字母序放后面
    ordered_site = {}
    for k in REQUIRED_SETTINGS:
        ordered_site[k] = site.get(k, "")
    for k in site:
        if k not in ordered_site:
            ordered_site[k] = site[k]

    data = {"site": ordered_site, "categories": cats}
    stats = {"total": total, "cats": len(cats)}
    return (data, stats), errors, warnings


# ============================================================ 输出格式（与 data/sites.json 现有排版一致）
def dumps(data):
    jd = lambda v: json.dumps(v, ensure_ascii=False)
    out = ["{", '  "site": {']
    site_items = list(data["site"].items())
    for i, (k, v) in enumerate(site_items):
        comma = "," if i < len(site_items) - 1 else ""
        out.append("    %s: %s%s" % (jd(k), jd(v), comma))
    out.append("  },")
    out.append('  "categories": [')
    cats = data["categories"]
    for ci, cat in enumerate(cats):
        out.append("    {")
        out.append('      "id": %s,' % jd(cat["id"]))
        out.append('      "name": %s,' % jd(cat["name"]))
        out.append('      "emoji": %s,' % jd(cat["emoji"]))
        out.append('      "desc": %s,' % jd(cat["desc"]))
        out.append('      "items": [')
        its = cat["items"]
        for ii, it in enumerate(its):
            out.append("        %s%s" % (jd(it), "," if ii < len(its) - 1 else ""))
        out.append("      ]")
        out.append("    }" + ("," if ci < len(cats) - 1 else ""))
    out.append("  ]")
    out.append("}")
    return "\n".join(out) + "\n"


# ============================================================ 入口
def main(argv):
    args = [a for a in argv[1:] if not a.startswith("-")]
    table = Path(args[0]).expanduser() if len(args) >= 1 else DEFAULT_TABLE
    output = Path(args[1]).expanduser() if len(args) >= 2 else DEFAULT_OUTPUT
    if not table.is_absolute():
        table = Path.cwd() / table
    if not output.is_absolute():
        output = Path.cwd() / output

    if any(a in ("-h", "--help") for a in argv[1:]):
        print(__doc__.strip())
        return 0
    if not table.exists():
        print("✗ 找不到表格：%s" % table)
        print("  默认读取 %s，也可以在命令后面指定表格路径。" % DEFAULT_TABLE)
        return 1
    if table.suffix.lower() == ".csv":
        print("✗ 暂不支持 CSV，请使用 .xlsx（table/导航数据表.xlsx）。")
        return 1

    try:
        order, sheets = read_xlsx(table)
    except Exception as e:  # noqa
        print("✗ 打不开表格文件 %s：%s" % (table.name, e))
        print("  请确认它是有效的 .xlsx（不是改后缀的 .xls / .csv），并且没有被加密。")
        return 1

    result, errors, warnings = convert(order, sheets)

    if warnings:
        print("提示（%d 条，不影响输出）：" % len(warnings))
        for w in warnings:
            print("  · " + w)
    if errors:
        print("\n✗ 校验没通过（%d 处），没有写入任何文件，请回到表格修改：" % len(errors))
        for i, e in enumerate(errors[:60], 1):
            print("  %d. %s" % (i, e))
        if len(errors) > 60:
            print("  … 还有 %d 处" % (len(errors) - 60))
        return 1

    data, stats = result
    text = dumps(data)
    json.loads(text)  # 自检：输出一定是合法 JSON
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8", newline="\n")
    try:
        shown = output.relative_to(ROOT)
    except ValueError:
        shown = output
    print("✓ 转换完成：%d 个站点 / %d 个分类 → %s（%.1f KB）" % (stats["total"], stats["cats"], shown, len(text.encode("utf-8")) / 1024))
    print("  下一步：本地执行 python3 build.py 可预览效果；或把该文件上传覆盖 GitHub 仓库里的 data/sites.json，等待约 1 分钟自动更新。")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
