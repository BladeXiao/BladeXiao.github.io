#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把《思考快与慢-路线A章节译述.md》转换为适合阅读的独立 HTML 页面。

用法：
    python3 bin/md2html.py [输入.md] [输出.html]

不依赖第三方库，支持本文件用到的 Markdown 子集：
标题（#/##/###）、段落、**加粗**、引用（>）、有序/无序列表、表格、分隔线（---）。
"""
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_MD = os.path.join(ROOT, "思考快与慢-路线A章节译述.md")
DEFAULT_HTML = os.path.join(ROOT, "思考快与慢-路线A章节译述.html")


def esc(s: str) -> str:
    return html.escape(s, quote=False)


def inline(s: str) -> str:
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return s


def is_block_start(line: str) -> bool:
    t = line.strip()
    return (
        t == ""
        or t == "---"
        or line.startswith(">")
        or line.startswith("|")
        or bool(re.match(r"^#{1,6}\s", line))
        or bool(re.match(r"^[-*]\s", line))
        or bool(re.match(r"^\d+\.\s", line))
    )


def render_table(rows, extra_class=""):
    def cells(row):
        row = row.strip()
        if row.startswith("|"):
            row = row[1:]
        if row.endswith("|"):
            row = row[:-1]
        return [c.strip() for c in row.split("|")]

    head = cells(rows[0])
    body = [cells(r) for r in rows[2:]]
    out = ['<div class="table-wrap %s"><table>' % extra_class]
    out.append("<thead><tr>" + "".join("<th>%s</th>" % inline(c) for c in head) + "</tr></thead>")
    out.append("<tbody>")
    for r in body:
        out.append("<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def render_quote(lines, css_class=""):
    out = ['<blockquote class="%s">' % css_class]
    for ln in lines:
        text = ln[1:].strip() if ln.startswith(">") else ln
        if text == "":
            continue
        cls = "q-line"
        if text.startswith("章节顺序"):
            cls += " q-order"
        out.append('<div class="%s">%s</div>' % (cls, inline(text)))
    out.append("</blockquote>")
    return "".join(out)


CHAPTER_RE = re.compile(r"^第\s*(\d+)\s*章[\s\u3000]*(.*)$")


def convert(md_text: str):
    lines = md_text.splitlines()
    n = len(lines)
    i = 0
    page_title = ""
    chapters = []
    cur = None
    seen_h2 = False
    pre_parts = []

    def new_chapter(heading: str):
        m = CHAPTER_RE.match(heading)
        if m:
            num, name = m.group(1), m.group(2).strip()
            badge = "第 %s 章" % num
            title = name
            toc_n = num
            slug = "ch-%s" % num
        elif heading == "结论":
            badge, title, toc_n, slug = "", "结论", "结", "conclusion"
        elif "回顾" in heading:
            badge, title, toc_n, slug = "", heading, "回", "review"
        else:
            badge, title, toc_n, slug = "", heading, str(len(chapters) + 1), "ch-x%d" % (len(chapters) + 1)
        return {
            "id": slug, "badge": badge, "title": title, "full": heading,
            "toc_n": toc_n, "subs": [], "parts": [],
        }

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if stripped == "":
            i += 1
            continue

        if line.startswith("### "):
            heading = line[4:].strip()
            sid = "s-%d-%d" % (len(chapters), len(cur["subs"]) + 1)
            cur["subs"].append({"id": sid, "title": heading})
            cur["parts"].append('<h3 id="%s">%s</h3>' % (sid, inline(heading)))
            i += 1
            continue

        if line.startswith("## "):
            heading = line[3:].strip()
            cur = new_chapter(heading)
            chapters.append(cur)
            seen_h2 = True
            i += 1
            continue

        if line.startswith("# "):
            page_title = line[2:].strip()
            i += 1
            continue

        if stripped == "---":
            i += 1
            continue

        if line.startswith("|"):
            rows = []
            while i < n and lines[i].lstrip().startswith("|"):
                rows.append(lines[i])
                i += 1
            cls = "recap" if cur and cur["id"] == "review" else ""
            (cur["parts"] if cur else pre_parts).append(render_table(rows, cls))
            continue

        if line.startswith(">"):
            qlines = []
            while i < n and lines[i].startswith(">"):
                qlines.append(lines[i])
                i += 1
            cls = "note" if not seen_h2 else ""
            (cur["parts"] if cur else pre_parts).append(render_quote(qlines, cls))
            continue

        if re.match(r"^[-*]\s", line):
            items = []
            while i < n and re.match(r"^[-*]\s", lines[i]):
                items.append("<li>%s</li>" % inline(re.sub(r"^[-*]\s+", "", lines[i]).strip()))
                i += 1
            (cur["parts"] if cur else pre_parts).append("<ul>" + "".join(items) + "</ul>")
            continue

        if re.match(r"^\d+\.\s", line):
            items = []
            while i < n and re.match(r"^\d+\.\s", lines[i]):
                items.append("<li>%s</li>" % inline(re.sub(r"^\d+\.\s+", "", lines[i]).strip()))
                i += 1
            (cur["parts"] if cur else pre_parts).append("<ol>" + "".join(items) + "</ol>")
            continue

        # 普通段落
        para = [stripped]
        i += 1
        while i < n and not is_block_start(lines[i]):
            para.append(lines[i].strip())
            i += 1
        text = ""
        for p in para:
            if text and re.search(r"[A-Za-z0-9,.;:!?)]$", text) and re.match(r"^[A-Za-z0-9(]", p):
                text += " "
            text += p
        (cur["parts"] if cur else pre_parts).append("<p>%s</p>" % inline(text))

    return page_title, chapters, pre_parts


def build_toc(chapters):
    out = ['<nav class="toc-nav" aria-label="目录"><div class="toc-title">目录</div><ol class="toc-list">']
    for ch in chapters:
        subs = "".join(
            '<li><a href="#%s">%s</a></li>' % (s["id"], esc(s["title"])) for s in ch["subs"]
        )
        out.append(
            '<li class="toc-chapter" data-ch="%s">'
            '<a class="toc-ch-link" href="#%s"><span class="n">%s</span><span class="t">%s</span></a>'
            '%s'
            "</li>"
            % (
                ch["id"],
                ch["id"],
                esc(ch["toc_n"]),
                esc(ch["title"]),
                ('<ol class="toc-sub">%s</ol>' % subs) if subs else "",
            )
        )
    out.append("</ol></nav>")
    return "".join(out)


def build_article(chapters, pre_parts=None):
    out = []
    if pre_parts:
        out.append('<div class="preface">\n%s\n</div>' % "\n".join(pre_parts))
    for ch in chapters:
        if ch["badge"]:
            head = '<span class="chapter-no">%s</span><h2>%s</h2>' % (esc(ch["badge"]), inline(ch["title"]))
        else:
            head = '<h2 class="plain">%s</h2>' % inline(ch["title"])
        cls = "chapter" + (" chapter-recap" if ch["id"] == "review" else "")
        if ch["id"] == "conclusion":
            cls += " chapter-end"
        out.append(
            '<section class="%s" id="%s">\n<div class="chapter-head">%s</div>\n%s\n</section>'
            % (cls, ch["id"], head, "\n".join(ch["parts"]))
        )
    return "\n".join(out)


TPL = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<title>__PAGE_TITLE__</title>
<style>
:root{
  --paper:#f6f2ea;
  --card:#fffdf8;
  --ink:#2b2620;
  --ink-2:#4a4136;
  --muted:#857a69;
  --line:#e8dfcf;
  --line-2:#d6c8ae;
  --navy:#1b2a3a;
  --accent:#95601a;
  --accent-2:#c28b3e;
  --accent-soft:#f6e9d1;
  --fs-base:17px;
  --topbar-h:52px;
  --sans:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Segoe UI",sans-serif;
  --serif:"Noto Serif SC","Songti SC","STSong","Source Han Serif SC","SimSun",Georgia,"Times New Roman",serif;
}
*,*::before,*::after{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{
  margin:0;background:var(--paper);color:var(--ink);
  font-family:var(--serif);font-size:var(--fs-base);line-height:1.95;
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility;
}
a{color:var(--accent)}
::selection{background:#f0dcb4;color:#1b1206}

/* 顶部阅读进度 */
#progress{
  position:fixed;top:0;left:0;height:3px;width:0;z-index:90;
  background:linear-gradient(90deg,#b07a2c,#e8bf78);
  border-radius:0 2px 2px 0;transition:width .08s linear;
}

/* 顶栏 */
.topbar{
  position:sticky;top:0;z-index:60;height:var(--topbar-h);
  display:flex;align-items:center;gap:12px;padding:0 18px;
  background:rgba(23,32,44,.97);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);
  border-bottom:1px solid rgba(194,139,62,.3);
  color:#e9dfcc;font-family:var(--sans);font-size:13.5px;line-height:1;
}
.back{
  display:inline-flex;align-items:center;gap:6px;text-decoration:none;color:#ece1ca;
  padding:7px 11px;border-radius:7px;background:rgba(255,255,255,.06);
  border:1px solid rgba(255,255,255,.12);transition:.15s;white-space:nowrap;flex:none;
}
.back:hover{background:rgba(255,255,255,.15);color:#fff}
.crumb{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#a99b84;letter-spacing:.4px}
.crumb b{color:#f1e6d1;font-weight:600}
.tools{display:flex;align-items:center;gap:6px;flex:none}
.tbtn{
  font:inherit;color:#e7dcc6;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);
  height:32px;min-width:34px;padding:0 9px;border-radius:7px;cursor:pointer;
  display:inline-flex;align-items:center;justify-content:center;gap:5px;transition:.15s;
  -webkit-tap-highlight-color:transparent;
}
.tbtn:hover{background:rgba(255,255,255,.15);color:#fff}
.tbtn:active{transform:translateY(1px)}
.toc-toggle{display:none}

/* 封面 */
.hero{
  position:relative;overflow:hidden;color:#f2e8d4;
  background:linear-gradient(135deg,#172233 0%,#22262f 48%,#3a2b1a 100%);
  padding:68px 24px 60px;text-align:center;
}
.hero::before,.hero::after{
  position:absolute;top:50%;transform:translateY(-52%);
  font-family:var(--serif);font-weight:700;font-size:220px;line-height:1;
  color:rgba(232,191,120,.055);pointer-events:none;user-select:none;
}
.hero::before{content:"快";left:4%}
.hero::after{content:"慢";right:4%}
.hero-inner{position:relative;max-width:860px;margin:0 auto}
.kicker{
  display:inline-block;font-family:var(--sans);font-size:12px;letter-spacing:2.6px;
  color:#d9b477;border:1px solid rgba(194,139,62,.45);padding:5px 15px;border-radius:20px;
  margin-bottom:20px;text-transform:uppercase;
}
.hero h1{
  margin:0;font-size:36px;line-height:1.4;letter-spacing:1.5px;font-weight:700;color:#fbf3e2;
  text-shadow:0 2px 18px rgba(0,0,0,.25);
}
.hero .desc{
  margin:16px auto 0;max-width:660px;color:#c3b59d;font-size:15px;line-height:1.9;
}
.chips{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin-top:24px}
.chips span{
  font-family:var(--sans);font-size:12.5px;letter-spacing:.4px;color:#e8d5b2;
  background:rgba(255,255,255,.06);border:1px solid rgba(194,139,62,.32);
  padding:5px 14px;border-radius:20px;line-height:1.6;
}

/* 布局 */
.layout{
  max-width:1240px;margin:0 auto;display:grid;
  grid-template-columns:272px minmax(0,1fr);align-items:start;
}

/* 侧栏目录 */
.toc{
  position:sticky;top:var(--topbar-h);height:calc(100vh - var(--topbar-h));
  overflow-y:auto;padding:28px 14px 48px 24px;border-right:1px solid var(--line);
  font-family:var(--sans);scrollbar-width:thin;
}
.toc-title{
  font-size:11.5px;font-weight:700;letter-spacing:2.5px;color:var(--muted);
  margin:0 0 12px 12px;
}
.toc-list{list-style:none;margin:0;padding:0 0 0 1px;border-left:1px solid var(--line-2)}
.toc-ch-link{
  display:flex;gap:8px;align-items:baseline;text-decoration:none;
  padding:7px 8px 7px 13px;margin-left:-1px;border-left:2px solid transparent;
  color:var(--ink-2);font-weight:600;font-size:13.5px;line-height:1.55;transition:.15s;
}
.toc-ch-link:hover{color:var(--accent);border-left-color:var(--accent-2)}
.toc-ch-link .n{
  flex:none;min-width:30px;font-family:Georgia,"Songti SC",serif;font-size:11.5px;
  color:var(--accent-2);letter-spacing:.3px;font-weight:700;
}
.toc-ch-link .t{flex:1;min-width:0}
.toc-chapter.current > .toc-ch-link{color:var(--accent);border-left-color:var(--accent)}
.toc-chapter.current > .toc-ch-link .n{color:var(--accent)}
.toc-sub{display:none;list-style:none;margin:2px 0 10px;padding:0 0 0 44px}
.toc-chapter.current > .toc-sub{display:block}
.toc-sub a{
  display:block;padding:3.5px 8px 3.5px 0;text-decoration:none;color:var(--muted);
  font-size:12.5px;line-height:1.55;transition:.15s;
}
.toc-sub a:hover{color:var(--accent)}
.toc-sub a.active{color:var(--accent);font-weight:600}
.toc-mask{display:none}

/* 正文 */
main{padding:40px 52px 96px;min-width:0}
.preface{margin-bottom:6px}
article{max-width:820px;margin:0 auto}
.chapter{margin-bottom:58px;scroll-margin-top:calc(var(--topbar-h) + 18px)}
.chapter:last-child{margin-bottom:20px}
.chapter-head{
  position:relative;display:flex;align-items:center;gap:14px;flex-wrap:wrap;
  margin:0 0 22px;padding-bottom:15px;border-bottom:1px solid var(--line-2);
}
.chapter-head::after{
  content:"";position:absolute;left:0;bottom:-1px;width:68px;height:2px;
  background:linear-gradient(90deg,var(--accent-2),var(--accent));
}
.chapter-no{
  font-family:var(--sans);font-size:12.5px;font-weight:700;letter-spacing:1.2px;
  color:var(--accent);background:var(--accent-soft);border:1px solid #e7d0a2;
  padding:3px 11px;border-radius:20px;white-space:nowrap;line-height:1.7;
}
.chapter-head h2{
  margin:0;font-size:27px;line-height:1.4;letter-spacing:.6px;color:var(--navy);font-weight:700;
}
.chapter-head h2.plain{font-size:28px}

h3{
  display:flex;align-items:baseline;gap:11px;
  margin:34px 0 13px;font-size:19.5px;line-height:1.55;letter-spacing:.3px;
  color:var(--navy);font-weight:700;
  scroll-margin-top:calc(var(--topbar-h) + 18px);
}
h3::before{
  content:"";flex:none;width:8px;height:8px;border-radius:50%;
  background:var(--accent-2);transform:translateY(-2px);
  box-shadow:0 0 0 4px var(--accent-soft);
}
p{margin:0 0 1.08em;letter-spacing:.015em;text-align:justify;overflow-wrap:break-word}
strong{
  font-weight:700;color:#141a22;
  background:linear-gradient(180deg,transparent 60%,rgba(214,168,92,.34) 60%);
  padding:0 1px;
}
ul,ol{margin:8px 0 20px;padding-left:1.6em}
li{margin:0 0 8px;padding-left:.15em;letter-spacing:.015em}
li::marker{color:var(--accent-2);font-weight:700}
li strong{background:none;color:#1c2735}
ol li::marker{font-family:Georgia,serif;font-size:.95em}

blockquote{
  position:relative;margin:22px 0;padding:15px 22px 15px 24px;
  background:linear-gradient(90deg,#fbf4e4,#fdfaf2);
  border-left:3px solid var(--accent-2);border-radius:0 10px 10px 0;
  color:#4d4335;font-size:.96em;line-height:1.9;
}
blockquote .q-line + .q-line{margin-top:5px}
blockquote strong{background:none;color:#2a2014}
blockquote .q-order{color:var(--accent);font-size:.92em;letter-spacing:.5px}
blockquote.note{
  margin-top:0;margin-bottom:30px;padding:20px 24px;
  background:#fff9ec;border:1px solid #eddab6;border-left:4px solid var(--accent-2);
  border-radius:10px;box-shadow:0 1px 2px rgba(60,40,10,.04),0 10px 24px rgba(60,40,10,.05);
}
blockquote.note .q-line:first-child{font-size:1.01em}
blockquote.note .q-order{
  margin-top:12px;padding-top:11px;border-top:1px dashed #e4cfa6;
}

/* 表格 */
.table-wrap{
  margin:24px 0;overflow-x:auto;border:1px solid var(--line);border-radius:12px;
  background:var(--card);box-shadow:0 1px 2px rgba(40,30,10,.04),0 10px 26px rgba(40,30,10,.05);
  -webkit-overflow-scrolling:touch;
}
table{width:100%;border-collapse:collapse;font-size:.92em;line-height:1.75;min-width:520px}
thead th{
  background:#1f2d3d;color:#f5ecd8;font-family:var(--sans);font-size:13.5px;font-weight:600;
  letter-spacing:.8px;text-align:left;padding:12px 18px;white-space:nowrap;
}
tbody td{padding:13px 18px;border-top:1px solid var(--line);vertical-align:top;color:var(--ink-2)}
tbody tr:nth-child(even) td{background:#fbf8f0}
tbody td:first-child{color:var(--navy);font-weight:600}
table strong{background:none}
.table-wrap.recap table{min-width:560px}
.table-wrap.recap td:first-child{
  text-align:center;white-space:nowrap;font-family:Georgia,"Songti SC",serif;
  color:var(--accent);font-weight:700;width:96px;
}
.table-wrap.recap thead th:first-child{text-align:center}

/* 文末 */
.article-foot{
  max-width:820px;margin:18px auto 0;padding-top:22px;border-top:1px solid var(--line-2);
  display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;
  font-family:var(--sans);font-size:13px;color:var(--muted);
}
.article-foot a{
  display:inline-flex;align-items:center;gap:6px;text-decoration:none;color:var(--accent);
  font-weight:600;padding:7px 14px;border:1px solid #e3d2b3;border-radius:8px;background:var(--card);
  transition:.15s;
}
.article-foot a:hover{background:var(--accent-soft);border-color:var(--accent-2)}

.to-top{
  position:fixed;right:22px;bottom:26px;width:44px;height:44px;border-radius:50%;
  border:1px solid #e0d1b6;background:var(--card);color:var(--accent);
  box-shadow:0 6px 18px rgba(40,30,10,.16);cursor:pointer;z-index:50;
  display:flex;align-items:center;justify-content:center;
  opacity:0;visibility:hidden;transform:translateY(8px);transition:.2s;
  -webkit-tap-highlight-color:transparent;
}
.to-top.show{opacity:1;visibility:visible;transform:none}
.to-top:hover{background:var(--accent-soft)}

/* 响应式 */
@media (max-width:1020px){
  .toc-toggle{display:inline-flex}
  .layout{display:block}
  .toc{
    position:fixed;top:var(--topbar-h);left:0;bottom:0;width:min(330px,86vw);
    height:auto;background:#fbf7ee;z-index:75;padding:24px 14px 48px 20px;
    transform:translateX(-103%);transition:transform .24s ease;
    box-shadow:10px 0 34px rgba(15,20,30,.3);border-right:1px solid var(--line);
  }
  .toc.open{transform:none}
  .toc-mask{
    position:fixed;inset:0;background:rgba(12,18,28,.48);z-index:70;
    opacity:0;visibility:hidden;transition:.2s;
  }
  body.toc-open .toc-mask{display:block;opacity:1;visibility:visible}
  main{padding:30px 24px 80px}
}
@media (max-width:640px){
  :root{--topbar-h:50px}
  .hero{padding:46px 18px 42px}
  .hero h1{font-size:25px;letter-spacing:.8px}
  .hero .desc{font-size:14px}
  .hero::before,.hero::after{font-size:130px}
  .crumb{font-size:12.5px}
  main{padding:24px 18px 72px}
  .chapter-head h2{font-size:22px}
  .chapter-head h2.plain{font-size:23px}
  h3{font-size:18px;margin-top:30px}
  blockquote{padding:13px 16px 13px 18px}
  table{font-size:.86em;min-width:480px}
  tbody td{padding:11px 14px}
  thead th{padding:11px 14px}
  .to-top{right:16px;bottom:18px}
}

@media print{
  #progress,.topbar,.toc,.toc-mask,.to-top{display:none!important}
  body{background:#fff;font-size:11.5pt}
  .hero{background:#fff;color:#111;padding:18px 0 22px;border-bottom:2px solid #333}
  .hero::before,.hero::after{display:none}
  .hero h1{color:#111;text-shadow:none}
  .hero .desc{color:#333}
  .chips span{color:#333;border-color:#999;background:none}
  .layout{display:block}
  main{padding:20px 0 0}
  .chapter{break-inside:auto}
  .chapter-head{break-after:avoid}
  h3{break-after:avoid}
  .table-wrap{box-shadow:none}
  a{color:inherit;text-decoration:none}
}
</style>
</head>
<body>

<div id="progress"></div>

<nav class="topbar" aria-label="顶部工具栏">
  <a class="back" href="./index.html">
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 12H5"/><path d="M12 19l-7-7 7-7"/></svg>
    返回索引
  </a>
  <div class="crumb">《思考，快与慢》<b> · 路线 A 章节译述</b></div>
  <div class="tools">
    <button class="tbtn toc-toggle" id="tocToggle" type="button" aria-label="打开目录">
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg>
      目录
    </button>
    <button class="tbtn" id="fontMinus" type="button" aria-label="减小字号" title="减小字号">A−</button>
    <button class="tbtn" id="fontPlus" type="button" aria-label="增大字号" title="增大字号">A+</button>
  </div>
</nav>

<header class="hero">
  <div class="hero-inner">
    <div class="kicker">Thinking, Fast and Slow · 路线 A</div>
    <h1>《思考，快与慢》路线 A 章节译述</h1>
    <p class="desc">十个核心单元的逐节译述：保留每一节的结构、论证链、关键例子与数字，读完等同于把这条路线完整走一遍。</p>
    <div class="chips">
      <span>10 个单元 · 49 节</span>
      <span>路线：1 → 7 → 9 → 17 → 20 → 22 → 23 → 24 → 34 → 结论</span>
      <span>System 1 · System 2 · 两个自我</span>
    </div>
  </div>
</header>

<div class="toc-mask" id="tocMask"></div>

<div class="layout">
  <aside class="toc" id="toc">
    __TOC__
  </aside>

  <main>
    <article id="content">
__ARTICLE__
    </article>

    <div class="article-foot">
      <span>《思考，快与慢》路线 A 章节译述 · 阅读模式</span>
      <a href="./index.html">← 返回到页面索引</a>
    </div>
  </main>
</div>

<button class="to-top" id="toTop" type="button" aria-label="回到顶部" title="回到顶部">
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5"/><path d="M5 12l7-7 7 7"/></svg>
</button>

<script>
(function () {
  var root = document.documentElement;
  var progress = document.getElementById('progress');
  var toTop = document.getElementById('toTop');
  var toc = document.getElementById('toc');
  var tocToggle = document.getElementById('tocToggle');
  var tocMask = document.getElementById('tocMask');
  var chapters = Array.prototype.slice.call(document.querySelectorAll('.chapter'));
  var tocChapters = Array.prototype.slice.call(document.querySelectorAll('.toc-chapter'));
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll('.toc a'));

  function closeToc() {
    toc.classList.remove('open');
    document.body.classList.remove('toc-open');
  }
  tocToggle.addEventListener('click', function () {
    var open = toc.classList.toggle('open');
    document.body.classList.toggle('toc-open', open);
  });
  tocMask.addEventListener('click', closeToc);
  toc.addEventListener('click', function (e) {
    if (e.target.closest('a')) closeToc();
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeToc();
  });

  var ticking = false;
  function update() {
    ticking = false;
    var doc = document.documentElement;
    var max = doc.scrollHeight - window.innerHeight;
    var y = window.pageYOffset || doc.scrollTop;
    progress.style.width = (max > 0 ? Math.min(100, Math.max(0, (y / max) * 100)) : 0) + '%';
    toTop.classList.toggle('show', y > 600);

    var probe = 130;
    var curCh = chapters[0];
    chapters.forEach(function (ch) {
      if (ch.getBoundingClientRect().top <= probe) curCh = ch;
    });
    if (window.innerHeight + y >= doc.scrollHeight - 4) {
      curCh = chapters[chapters.length - 1];
    }
    var curSub = null;
    if (curCh) {
      var hs = curCh.querySelectorAll('h3[id]');
      Array.prototype.forEach.call(hs, function (h) {
        if (h.getBoundingClientRect().top <= probe) curSub = h.id;
      });
    }
    tocChapters.forEach(function (li) {
      var on = curCh && li.getAttribute('data-ch') === curCh.id;
      li.classList.toggle('current', !!on);
    });
    tocLinks.forEach(function (a) {
      var href = a.getAttribute('href') || '';
      var on = href === '#' + curSub;
      a.classList.toggle('active', on);
    });
  }
  function onScroll() {
    if (!ticking) {
      ticking = true;
      window.requestAnimationFrame(update);
    }
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);

  toTop.addEventListener('click', function () {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  // 字号调节
  var fs = 17;
  try {
    var saved = parseInt(localStorage.getItem('thinkfast-fs'), 10);
    if (saved >= 15 && saved <= 20) fs = saved;
  } catch (e) {}
  function applyFont() {
    root.style.setProperty('--fs-base', fs + 'px');
    try { localStorage.setItem('thinkfast-fs', String(fs)); } catch (e) {}
  }
  applyFont();
  document.getElementById('fontMinus').addEventListener('click', function () {
    if (fs > 15) { fs -= 1; applyFont(); }
  });
  document.getElementById('fontPlus').addEventListener('click', function () {
    if (fs < 20) { fs += 1; applyFont(); }
  });

  update();
})();
</script>
</body>
</html>
"""


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_MD
    dst = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_HTML
    with open(src, encoding="utf-8") as f:
        md_text = f.read()
    page_title, chapters, pre_parts = convert(md_text)
    toc_html = build_toc(chapters)
    article_html = build_article(chapters, pre_parts)
    out = (
        TPL.replace("__PAGE_TITLE__", esc(page_title))
        .replace("__TOC__", toc_html)
        .replace("__ARTICLE__", article_html)
    )
    with open(dst, "w", encoding="utf-8") as f:
        f.write(out)
    n_sub = sum(len(c["subs"]) for c in chapters)
    print("written:", dst)
    print("title:", page_title)
    print("chapters:", len(chapters), "subsections:", n_sub, "bytes:", len(out.encode("utf-8")))


if __name__ == "__main__":
    main()
