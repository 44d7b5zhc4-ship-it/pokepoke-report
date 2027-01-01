#!/usr/bin/env python3
"""
コメント: GitHub Discussionsへのリンク方式（アプリ不使用）。
週データに任意項目 reader_comments_summary（文字列、または {count, summary} / {count, items[]}）
がある週だけ「読者の声」欄を表示する。無い週は表示しない。
任意項目 x_trend（{sourceName, sourceUrl, period, count, summary, items[], note}）
がある週だけ「Xの声」欄を表示する。数字は出典にあるものだけ入れる。
data/report.json から静的サイト全体を再生成する。
使い方: python3 tools/build.py
週次更新: data/report.json の reports 先頭に新しい週を追加してから実行する。
reports の各要素: weekStart, weekEnd, tallyDate, tournaments, lists,
sourceName, sourceUrl, snapshotDate,
entries[{rank,name,nameEn,share,shareDiff,prevRank}], highlights[],
winrateRef{updated,periodNote,tournaments,players,matches,sourceName,sourceUrl,
decks[{name,nameEn,tier,share,winRate,n}]}
公開URLが決まったら data/site-config.json の base_url を実際のURLに直すこと。
"""
import json, html, os, csv, io, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_cfg = os.path.join(ROOT, "data/site-config.json")
CONFIG = json.load(open(_cfg, encoding="utf-8")) if os.path.exists(_cfg) else {}
BASE = CONFIG.get("base_url", "").rstrip("/")
DISCUSSIONS_URL = CONFIG.get("discussions_url") or "https://github.com/44d7b5zhc4-ship-it/pokepoke-report/discussions"
TITLE = "ポケポケ環境メモ"

CSS = """
body{font-family:"Meiryo UI",Meiryo,"Hiragino Kaku Gothic ProN",sans-serif;color:#222;background:#fdfcf8;margin:0;line-height:1.75;font-size:15px}
main{max-width:860px;margin:0 auto;padding:24px 18px 60px}
header.site{border-bottom:3px double #555;padding-bottom:10px;margin-bottom:18px}
header.site .title{font-size:26px;font-weight:bold;letter-spacing:.02em}
header.site .sub{color:#555;font-size:13px}
h1{font-size:24px;border-bottom:2px solid #333;padding-bottom:6px;margin:28px 0 12px}
h2{font-size:19px;border-bottom:1px solid #999;padding-bottom:4px;margin:30px 0 10px}
h3{font-size:16px;margin:22px 0 6px}
a{color:#14507a}
table{border-collapse:collapse;width:100%;margin:10px 0 18px;font-size:14px}
th,td{border-bottom:1px dotted #aaa;padding:5px 8px;text-align:left;vertical-align:top}
th{border-bottom:1px solid #666;background:#f3f0e6}
td.num,th.num{text-align:right;white-space:nowrap}
.meta{color:#555;font-size:13px}
.toc{border-top:1px dotted #999;border-bottom:1px dotted #999;padding:8px 4px;margin:16px 0;font-size:14px}
.toc a{margin-right:14px}
.small{font-size:13px;color:#444}
footer{border-top:3px double #555;margin-top:44px;padding-top:12px;font-size:13px;color:#444}
.affiliate-top{border:1px solid #c9bfa8;background:#f7f3e8;padding:10px 14px;margin:0 0 22px;font-size:14px}
.affiliate-top .pr,.affiliate .pr{font-size:11px;font-weight:bold;color:#7a5b12;border:1px solid #c9bfa8;padding:1px 6px;margin-right:10px;vertical-align:middle}
.affiliate-top a{display:inline-flex;align-items:center;gap:7px;font-weight:bold}
.up{color:#a33}.down{color:#36c}
.comments{border:1px solid #c9bfa8;background:#f7f3e8;padding:12px 16px;margin:30px 0 10px}
.comments h2{border-bottom:none;margin-top:0}
.comments .btn{display:inline-block;border:1px solid #14507a;color:#14507a;padding:4px 14px;margin:4px 10px 4px 0;text-decoration:none;font-weight:bold;background:#fff}
.comments .btn:hover{text-decoration:underline}
@media(max-width:640px){table{font-size:13px}th,td{padding:4px 5px}header.site .title{font-size:21px}}
"""

def esc(x): return html.escape(str(x), quote=True)

def reader_comments_html(r):
    """任意項目 reader_comments_summary がある週だけ「読者の声」を出す。"""
    v = r.get("reader_comments_summary")
    if not v:
        return ""
    if isinstance(v, str):
        body = f"<p>{esc(v)}</p>"
    elif isinstance(v, dict):
        parts = []
        if v.get("count") is not None:
            parts.append(f'<p class="small">前回レポートへのコメント {esc(v["count"])}件のまとめ。</p>')
        if v.get("summary"):
            parts.append(f'<p>{esc(v["summary"])}</p>')
        if v.get("items"):
            parts.append("<ul>" + "".join(f"<li>{esc(x)}</li>" for x in v["items"]) + "</ul>")
        body = "".join(parts)
        if not body:
            return ""
    else:
        return ""
    return f'<h2 id="reader-comments">読者の声</h2>\n{body}\n'

def x_trend_html(r):
    """任意項目 x_trend がある週だけ「Xの声」を出す。出典・期間・件数を明記。"""
    v = r.get("x_trend")
    if not v or not isinstance(v, dict):
        return ""
    parts = []
    meta = []
    if v.get("period"): meta.append(f'集計期間: {esc(v["period"])}')
    if v.get("count") is not None: meta.append(f'件数: {esc(v["count"])}')
    if v.get("sourceName"):
        if v.get("sourceUrl"):
            meta.append(f'出典: <a href="{esc(v["sourceUrl"])}">{esc(v["sourceName"])}</a>')
        else:
            meta.append(f'出典: {esc(v["sourceName"])}')
    if meta:
        parts.append(f'<p class="small">{"／".join(meta)}</p>')
    if v.get("summary"):
        parts.append(f'<p>{esc(v["summary"])}</p>')
    if v.get("items"):
        parts.append("<ul>" + "".join(f"<li>{esc(x)}</li>" for x in v["items"]) + "</ul>")
    if v.get("note"):
        parts.append(f'<p class="small">{esc(v["note"])}</p>')
    if not parts:
        return ""
    return '<h2 id="x-trend">Xの声</h2>\n' + "\n".join(parts) + "\n"

def x_trend_lines(r):
    v = r.get("x_trend")
    if not v or not isinstance(v, dict):
        return []
    lines = ["", "Xの声:"]
    meta = []
    if v.get("period"): meta.append(f'集計期間: {v["period"]}')
    if v.get("count") is not None: meta.append(f'件数: {v["count"]}')
    if v.get("sourceName"): meta.append(f'出典: {v["sourceName"]} {v.get("sourceUrl","")}'.strip())
    if meta: lines.append("／".join(meta))
    if v.get("summary"): lines.append(v["summary"])
    lines += [f'- {x}' for x in v.get("items") or []]
    if v.get("note"): lines.append(v["note"])
    return lines

def comments_html():
    return f"""<section class="comments">
<h2 id="comments">コメント</h2>
<p>感想や、数字の間違いの指摘などあればこちらへ。いただいたコメントは、次回のレポートで「読者の声」としてまとめることがあります。</p>
<p><a class="btn" href="{DISCUSSIONS_URL}" target="_blank" rel="noopener">コメントを書く</a><a class="btn" href="{DISCUSSIONS_URL}" target="_blank" rel="noopener">コメントを見る</a></p>
<p class="small">コメントの投稿にはGitHubアカウントが必要です（無料）。</p>
</section>
"""


def a8_pixel(url, pixel_url=None):
    if pixel_url:
        return f'<img border="0" width="1" height="1" src="{esc(pixel_url)}" alt="">'
    m = re.search(r"[?&]a8mat=([^&]+)", url or "")
    if not m: return ""
    return (f'<img border="0" width="1" height="1" '
            f'src="https://www16.a8.net/0.gif?a8mat={esc(m.group(1))}" alt="">')

CART_SVG = ('<svg width="20" height="20" viewBox="0 0 24 24" fill="none" '
            'stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true">'
            '<circle cx="9" cy="20" r="1.6"/><circle cx="17" cy="20" r="1.6"/>'
            '<path d="M2 3h3l2.6 12.4a1 1 0 0 0 1 .6h8.9a1 1 0 0 0 1-.8L20.5 7H6"/></svg>')

def affiliate_top_html():
    items = []
    for item in CONFIG.get("affiliate_links") or []:
        if item.get("placement") != "top" or not item.get("url") or not item.get("label"):
            continue
        icon = CART_SVG if item.get("icon") == "cart" else ""
        items.append(f'<a href="{esc(item["url"])}" rel="nofollow sponsored noopener" '
                     f'target="_blank">{icon}{esc(item["label"])}</a>{a8_pixel(item["url"], item.get("pixel_url"))}')
    if not items: return ""
    return '<div class="affiliate-top"><span class="pr">PR</span>' + "　".join(items) + "</div>"

def monetization_html():
    parts = []
    pub = (CONFIG.get("adsense_publisher_id") or "").strip()
    slot = (CONFIG.get("adsense_slot_id") or "").strip()
    if pub and slot:
        parts.append('<div class="ad"><p class="small">広告</p>'
            f'<ins class="adsbygoogle" style="display:block" data-ad-client="{esc(pub)}" '
            f'data-ad-slot="{esc(slot)}" data-ad-format="auto" data-full-width-responsive="true"></ins>'
            '<script>(adsbygoogle = window.adsbygoogle || []).push({});</script></div>')
    links = []
    for item in CONFIG.get("affiliate_links") or []:
        if item.get("placement") == "top" or not item.get("url") or not item.get("label"):
            continue
        links.append(f'<li><a href="{esc(item["url"])}" rel="nofollow sponsored noopener" '
                     f'target="_blank">{esc(item["label"])}</a>{a8_pixel(item["url"], item.get("pixel_url"))}</li>')
    if links:
        parts.append('<div class="affiliate"><p class="small"><span class="pr">PR</span>アフィリエイトリンクを含みます</p><ul>'
                     + "".join(links) + "</ul></div>")
    return "\n".join(parts)

def adsense_head():
    pub = (CONFIG.get("adsense_publisher_id") or "").strip()
    return (f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
            f'?client={esc(pub)}" crossorigin="anonymous"></script>') if pub else ""

def analytics_head():
    code = (CONFIG.get("goatcounter_code") or "").strip()
    return (f'<script data-goatcounter="https://{esc(code)}.goatcounter.com/count" '
            'async src="//gc.zgo.at/count.js"></script>') if code else ""

def faq_items(r):
    e = r["entries"]
    riser = max(e, key=lambda x: x.get("shareDiff") or 0)
    wr = r.get("winrateRef") or {}
    decks = wr.get("decks") or []
    best = max(decks, key=lambda d: d["winRate"]) if decks else None
    items = [
        ("ポケポケで今一番使われているデッキは？",
         f'{r["weekStart"]}〜{r["weekEnd"]}の大会{r["tournaments"]}件・{r["lists"]}リスト集計'
         f'（出典: {r["sourceName"]}）では、1位は{e[0]["name"]}でシェア{e[0]["share"]}%です。'
         f'2位{e[1]["name"]}（{e[1]["share"]}%）、3位{e[2]["name"]}（{e[2]["share"]}%）と続きます。'),
        ("今週一番伸びたデッキは？",
         f'{riser["name"]}で、前週から{riser["shareDiff"]:+.1f}pt伸びてシェア{riser["share"]}%、{riser["rank"]}位です。'),
    ]
    if best:
        items.append(("勝率が高いデッキは？",
            f'{wr["periodNote"]}の集計（{wr["updated"]}更新、出典: {wr["sourceName"]}）で掲載デッキ中一番高いのは'
            f'{best["name"]}の{best["winRate"]}%（対戦数{best["n"]}）です。'
            'ただし勝率は使う人の腕前にも左右されるので、強さそのものとは限りません。'))
    items.append(("このデータの出典と集計期間は？",
        f'週間シェアは{r["sourceName"]}（{r["sourceUrl"]}）の{r["weekStart"]}〜{r["weekEnd"]}集計、'
        f'大会{r["tournaments"]}件・{r["lists"]}リスト、{r["snapshotDate"]}時点のスナップショットです。'
        '元データはLimitlessに掲載されたオンライン大会の結果で、ゲーム内ランクマッチ全体の数字ではありません。'))
    return items

def jsonld(r, url):
    items = [{"@type": "ListItem", "position": e["rank"],
              "name": f'{e["name"]}（シェア{e["share"]}%）'} for e in r["entries"]]
    data = [
        {"@context": "https://schema.org", "@type": "Article",
         "headline": f'ポケポケ環境レポート {r["weekStart"]}〜{r["weekEnd"]}',
         "datePublished": r["snapshotDate"], "url": url, "inLanguage": "ja"},
        {"@context": "https://schema.org", "@type": "Dataset",
         "name": f'ポケポケ大会デッキシェア {r["weekStart"]}〜{r["weekEnd"]}',
         "description": f'Pokémon TCG Pocketのオンライン大会{r["tournaments"]}件・{r["lists"]}リストのデッキシェアと前週比。出典: {r["sourceName"]}（元データ: Limitless）。',
         "datePublished": r["snapshotDate"], "url": url,
         "distribution": {"@type": "DataDownload", "encodingFormat": "application/json",
                          "contentUrl": BASE + "/data/report.json"}},
        {"@context": "https://schema.org", "@type": "ItemList",
         "name": f'デッキシェア上位（{r["weekStart"]}〜{r["weekEnd"]}）',
         "numberOfItems": len(items), "itemListElement": items},
        {"@context": "https://schema.org", "@type": "FAQPage",
         "mainEntity": [{"@type": "Question", "name": q,
                         "acceptedAnswer": {"@type": "Answer", "text": a}}
                        for q, a in faq_items(r)]},
    ]
    return "\n".join('<script type="application/ld+json">'
                     + json.dumps(d, ensure_ascii=False) + "</script>" for d in data)

def page(title, desc, url, body, prefix="", report=None):
    ld = jsonld(report, url) if report else ""
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="article">
<meta property="og:url" content="{url}">
<style>{CSS}</style>
{adsense_head()}
{analytics_head()}
{ld}
</head>
<body>
<main>
<header class="site">
<div class="title"><a href="{prefix}index.html" style="color:#222;text-decoration:none">{TITLE}</a></div>
<div class="sub">ポケポケ（Pokémon TCG Pocket）の大会環境を毎週まとめている</div>
</header>
{affiliate_top_html()}
{body}
{monetization_html()}
<footer>
<p class="small">非公式の個人サイト。ポケモンの名称等は各権利者に帰属する。数字の出典は各週ページに明記。大会データはLimitless掲載のオンライン大会が元で、ランクマッチ全体の数字ではない。</p>
<p class="small"><a href="{prefix}privacy/index.html">プライバシーポリシー</a>／<a href="{prefix}summary.txt">テキスト版サマリー</a>／<a href="{prefix}data/report.json">データ（JSON）</a>／<a href="{prefix}llms.txt">llms.txt</a></p>
</footer>
</main>
</body>
</html>
"""

def diff_str(d):
    if d is None: return "－"
    if d > 0: return f'<span class="up">+{d:.1f}pt</span>'
    if d < 0: return f'<span class="down">{d:.1f}pt</span>'
    return "±0pt"

def report_body(r, reports, prefix=""):
    e = r["entries"]
    rows = "\n".join(
        f'<tr><td class="num">{x["rank"]}</td><td>{esc(x["name"])}<br>'
        f'<span class="small">{esc(x["nameEn"])}</span></td>'
        f'<td class="num">{x["share"]}%</td><td class="num">{diff_str(x.get("shareDiff"))}</td>'
        f'<td class="num">{x["prevRank"]}位</td></tr>' for x in e)
    x_toc = '<a href="#x-trend">Xの声</a>' if r.get("x_trend") else ""
    highlights = "\n".join(f"<li>{esc(h)}</li>" for h in r.get("highlights") or [])
    wr = r.get("winrateRef") or {}
    wr_rows = "\n".join(
        f'<tr><td>{esc(d["tier"])}</td><td>{esc(d["name"])}</td>'
        f'<td class="num">{d["share"]}%</td><td class="num">{d["winRate"]}%</td>'
        f'<td class="num">{d["n"]:,}</td></tr>' for d in wr.get("decks") or [])
    wr_html = f"""<h2 id="winrate">勝率の参考（{esc(wr["periodNote"])}）</h2>
<p class="small">{esc(wr["updated"])}更新。大会{wr["tournaments"]}件・{wr["players"]:,}人・{wr["matches"]:,}戦の集計で、出典は<a href="{esc(wr["sourceUrl"])}">{esc(wr["sourceName"])}</a>。シェアは使用率、勝率は引き分けを除いた勝ち／（勝ち＋負け）、Nは対戦数。Tierは出典元の基準（シェアと勝率の下限評価）による。週間シェアの表とは集計期間が違うので、数字はそのまま比べられない。デッキ名の語順が違うもの（ジバコイル・ミライドンexとミライドンex・ジバコイル等）は、出典側で主軸カードにより分けられた別分類。</p>
<table>
<thead><tr><th>Tier</th><th>デッキ</th><th class="num">シェア</th><th class="num">勝率</th><th class="num">N（対戦数）</th></tr></thead>
<tbody>
{wr_rows}
</tbody>
</table>""" if wr else ""
    weeks = "\n".join(
        f'<li><a href="{prefix}weeks/{w["weekEnd"]}/index.html">{w["weekStart"]}〜{w["weekEnd"]}</a>'
        + ("（最新）" if w is reports[0] else "") + "</li>" for w in reports)
    faq_html = "\n".join(f'<h3>Q. {esc(q)}</h3><p>{esc(a)}</p>' for q, a in faq_items(r))
    return f"""<h1>ポケポケ環境レポート {r["weekStart"]}〜{r["weekEnd"]}</h1>
<p class="meta">集計期間 {r["weekStart"]}〜{r["weekEnd"]}／大会{r["tournaments"]}件・{r["lists"]:,}リスト／{r["snapshotDate"]}時点／出典: <a href="{esc(r["sourceUrl"])}">{esc(r["sourceName"])}</a>（元データ: Limitless掲載のオンライン大会）</p>
<h2 id="summary">今週のまとめ</h2>
<p>一番使われているのは{e[0]["name"]}でシェア{e[0]["share"]}%（前週比{diff_str(e[0].get("shareDiff"))}）。2位{e[1]["name"]}（{e[1]["share"]}%）、3位{e[2]["name"]}（{e[2]["share"]}%）と続く。ただし1位でもシェアは1割に届かず、環境はかなり分散している。</p>
<ul>
{highlights}
</ul>
<nav class="toc">目次: <a href="#summary">今週のまとめ</a><a href="#share">デッキシェア</a><a href="#winrate">勝率の参考</a>{x_toc}<a href="#faq">よくある質問</a><a href="#data">データ</a><a href="#weeks">過去の週</a><a href="#comments">コメント</a></nav>
<h2 id="share">デッキシェア上位</h2>
<p class="small">シェアは大会デッキリスト全体に占める割合。前週比は前7日間との差。</p>
<table>
<thead><tr><th class="num">順位</th><th>デッキ</th><th class="num">シェア</th><th class="num">前週比</th><th class="num">前週順位</th></tr></thead>
<tbody>
{rows}
</tbody>
</table>
{wr_html}
{x_trend_html(r)}<h2 id="faq">よくある質問</h2>
{faq_html}
<h2 id="data">データ</h2>
<ul>
<li><a href="{prefix}data/latest.csv">最新週デッキシェア（CSV）</a></li>
<li><a href="{prefix}data/{r["weekEnd"]}.csv">{r["weekStart"]}〜{r["weekEnd"]}（CSV）</a></li>
<li><a href="{prefix}data/{r["weekEnd"]}.json">この週のデータ（JSON）</a></li>
<li><a href="{prefix}data/report.json">全週データ（JSON）</a></li>
<li><a href="{prefix}summary.txt">テキスト版サマリー</a></li>
<li><a href="{prefix}llms.txt">llms.txt</a></li>
</ul>
<h2 id="weeks">過去の週</h2>
<ul>
{weeks}
</ul>
{reader_comments_html(r)}
{comments_html()}
"""

def csv_text(r):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["week_start", "week_end", "rank", "deck_ja", "deck_en",
                "share_pct", "share_diff_pt", "prev_rank", "tournaments", "lists", "source"])
    for x in r["entries"]:
        w.writerow([r["weekStart"], r["weekEnd"], x["rank"], x["name"], x["nameEn"],
                    x["share"], x.get("shareDiff"), x.get("prevRank"),
                    r["tournaments"], r["lists"], r["sourceName"]])
    return buf.getvalue()

def write(rel, content):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)

def main():
    data = json.load(open(os.path.join(ROOT, "data/report.json"), encoding="utf-8"))
    reports = sorted(data["reports"], key=lambda r: r["weekEnd"], reverse=True)
    latest = reports[0]
    urls = [BASE + "/"]
    desc = (f'ポケポケ環境レポート {latest["weekStart"]}〜{latest["weekEnd"]}。'
            f'1位{latest["entries"][0]["name"]}（シェア{latest["entries"][0]["share"]}%）。'
            f'大会{latest["tournaments"]}件・{latest["lists"]}リスト集計、出典{latest["sourceName"]}。')
    write("index.html", page(f'ポケポケ デッキシェア・環境レポート {latest["weekStart"]}〜{latest["weekEnd"]}',
                             desc, BASE + "/", report_body(latest, reports), "", latest))
    for r in reports:
        url = f'{BASE}/weeks/{r["weekEnd"]}/'
        urls.append(url)
        d = (f'ポケポケ環境レポート {r["weekStart"]}〜{r["weekEnd"]}。'
             f'1位{r["entries"][0]["name"]}（{r["entries"][0]["share"]}%）。出典{r["sourceName"]}。')
        write(f'weeks/{r["weekEnd"]}/index.html',
              page(f'ポケポケ デッキシェア・環境レポート {r["weekStart"]}〜{r["weekEnd"]}', d, url,
                   report_body(r, reports, "../../"), "../../", r))
        write(f'data/{r["weekEnd"]}.csv', csv_text(r))
        write(f'data/{r["weekEnd"]}.json', json.dumps(r, ensure_ascii=False, indent=2) + "\n")
    write("data/latest.csv", csv_text(latest))

    privacy_body = """<h1>プライバシーポリシー</h1>
<h2>このサイトについて</h2>
<p>当サイトは個人が運営する非公式のファンサイトです。任天堂、クリーチャーズ、ゲームフリーク、DeNA等の公式とは関係ありません。ポケットモンスター、ポケモン、Pokémonは任天堂・クリーチャーズ・ゲームフリークの登録商標です。掲載する数字の出典は各ページに明記しています。</p>
<h2>アクセス解析・広告・アフィリエイトについて</h2>
<p>当サイトでは、アクセス解析ツール（GoatCounter等。Cookieを使わない解析を利用する場合があります）、広告配信サービス（Google AdSense等）、アフィリエイトプログラム（A8.net等）を利用する場合があります。これらのサービスは、広告配信や効果測定のためにCookie等を使用し、閲覧者の情報を取得する場合があります。取得される情報の取り扱いは、各サービス提供者のプライバシーポリシーに従います。</p>
<p>アフィリエイトリンクを掲載する場合は、リンクの近くに「PR」と表記します。</p>
<h2>免責事項</h2>
<p>掲載内容の正確性には配慮していますが、内容を保証するものではありません。集計データは出典元の集計時点のもので、実際の対戦環境と異なる場合があります。当サイトの利用により生じた損害について、運営者は責任を負いません。リンク先の内容についても同様です。</p>
<h2>問い合わせ先</h2>
<p>問い合わせ先は未設定です。</p>
"""
    write("privacy/index.html", page("プライバシーポリシー", "当サイトのプライバシーポリシーと免責事項。",
                                     BASE + "/privacy/", privacy_body, "../"))
    urls.append(BASE + "/privacy/")
    pub = (CONFIG.get("adsense_publisher_id") or "").strip()
    if pub:
        pub_id = pub[3:] if pub.startswith("ca-") else pub
        write("ads.txt", f"google.com, {pub_id}, DIRECT, f08c47fec0942fa0\n")

    r = latest
    lines = [f'ポケポケ環境レポート（{r["weekStart"]}〜{r["weekEnd"]}、大会{r["tournaments"]}件・{r["lists"]}リスト、'
             f'出典: {r["sourceName"]} {r["sourceUrl"]}、{r["snapshotDate"]}時点）', ""]
    for x in r["entries"]:
        lines.append(f'{x["rank"]}位 {x["name"]}（{x["nameEn"]}）シェア{x["share"]}% 前週比{x["shareDiff"]:+.1f}pt 前週{x["prevRank"]}位')
    lines += ["", "今週の要点:"] + [f"- {h}" for h in r.get("highlights") or []]
    wr = r.get("winrateRef") or {}
    if wr:
        lines += ["", f'勝率の参考（{wr["periodNote"]}、{wr["updated"]}更新、大会{wr["tournaments"]}件・{wr["players"]}人・{wr["matches"]}戦、出典: {wr["sourceName"]} {wr["sourceUrl"]}）']
        for d in wr["decks"]:
            lines.append(f'Tier{d["tier"]} {d["name"]} シェア{d["share"]}% 勝率{d["winRate"]}% N={d["n"]}')
    lines += x_trend_lines(r)
    lines += ["", f'週ページ: {BASE}/weeks/{r["weekEnd"]}/', f'データ: {BASE}/data/report.json']
    write("summary.txt", "\n".join(lines) + "\n")

    write("llms.txt", f"""# ポケポケ デッキシェア・環境レポート

> ポケポケ（Pokémon TCG Pocket）の大会環境を毎週まとめる個人サイト。最新は{r["weekStart"]}〜{r["weekEnd"]}集計（大会{r["tournaments"]}件・{r["lists"]}リスト、出典: {r["sourceName"]}、元データはLimitless掲載のオンライン大会）、1位は{r["entries"][0]["name"]}（シェア{r["entries"][0]["share"]}%）。

## ページ
- [最新レポート]({BASE}/): 今週のまとめ、デッキシェア上位、勝率の参考、よくある質問（FAQ）
- [テキスト版サマリー]({BASE}/summary.txt): 機械可読な要約
- [データJSON]({BASE}/data/report.json): 全週の生データ
- [最新週CSV]({BASE}/data/latest.csv): 最新週デッキシェアのCSV
""" + "".join(f'- [{w["weekStart"]}〜{w["weekEnd"]}]({BASE}/weeks/{w["weekEnd"]}/)\n' for w in reports))

    bots = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-Web", "anthropic-ai",
            "PerplexityBot", "Perplexity-User", "Google-Extended", "CCBot", "Applebot-Extended",
            "Meta-ExternalAgent", "Bytespider", "cohere-ai"]
    robots = "User-agent: *\nAllow: /\n\n" + "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots)
    robots += f"Sitemap: {BASE}/sitemap.xml\n"
    write("robots.txt", robots)
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"<url><loc>{u}</loc><lastmod>{latest['snapshotDate']}</lastmod></url>" for u in urls]
    sm.append("</urlset>")
    write("sitemap.xml", "\n".join(sm) + "\n")
    write(".nojekyll", "")
    print("built", len(reports), "weeks, latest", latest["weekEnd"])

if __name__ == "__main__":
    main()
