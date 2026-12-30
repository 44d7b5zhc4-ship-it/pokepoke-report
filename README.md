# ポケポケ環境メモ

ポケポケ（Pokémon TCG Pocket）の大会環境を毎週まとめる個人サイト。プロフィール欄は無し。

## 構成

- `data/report.json` … 全週データ（出典は各週ページに明記）
- `data/site-config.json` … 公開URL（`base_url`）と広告・アフィリエイト設定
- `tools/build.py` … 静的サイト全体の生成スクリプト
- 生成物: `index.html`（最新週）、`weeks/<週末日>/index.html`（過去週）、
  `privacy/index.html`、`summary.txt`、`llms.txt`、`robots.txt`、`sitemap.xml`、
  `data/latest.csv`、`data/<週末日>.csv` / `.json`、`.nojekyll`

## 週次更新の手順

1. 直近1週間の大会データを集める。
   - 週間デッキシェア: Card Nexus の週次レポート（Limitless大会データ集計）
     例: https://cardnexus.app/reports/2026-w52 の「TCG Pocket」欄。
     集計期間・大会数・リスト数・スナップショット日を控える。
   - 勝率の参考: TCG Note の Tier 表（Limitless大会データ集計、直近30日）
     https://tcgnote.net/en/tcg/tier 。更新日・大会数・人数・対戦数を控える。
   - 数字は出典に載っているものだけ使う。載っていない順位や勝率は作らない。
     週間シェアは上位5件しか公開されていない週もあるので、その場合は5件でよい。
2. `data/report.json` の `reports` 先頭に新しい週のオブジェクトを追加する。
   形式は既存の週と同じ（weekStart, weekEnd, tallyDate, tournaments, lists,
   sourceName, sourceUrl, snapshotDate, entries, highlights, winrateRef）。
   デッキ名は日本語名（name）と英語名（nameEn）の両方を入れる。
   語順違いの分類（ジバコイル・ミライドンex／ミライドンex・ジバコイル等）は
   出典の分類のまま別々に扱う。
3. `python3 tools/build.py` を実行する。トップ・過去週・summary.txt・
   llms.txt・robots.txt・sitemap.xml・CSV/JSON がまとめて再生成される。
4. 生成された `index.html` を開いて、数字・出典・集計期間が正しいか確認する。

## 公開時の注意

- 公開URLが決まったら `data/site-config.json` の `base_url` を実際のURLに直して
  再生成すること（canonical・sitemap・llms.txt・JSON-LDに使われる）。
  現在は仮に `https://44d7b5zhc4-ship-it.github.io/pokepoke-report` を入れている。
- サブパス公開（`...github.io/リポジトリ名/`）でも内部リンクは相対パスなので崩れない。
  ただし `robots.txt` はドメイン直下でしか効かないため、サブパス公開では
  ルート側サイトの robots.txt が優先される。
- 広告リンクは `data/site-config.json` の `affiliate_links` で管理し、
  PR表記付きで表示される。リンク先URLはこのREADMEには書かない。

## コメントと「読者の声」

- コメント欄はアプリを使わず、GitHub Discussions へのリンク方式。
  リンク先: https://github.com/44d7b5zhc4-ship-it/pokepoke-report/discussions
  （リポジトリの Settings → General → Features で Discussions が有効になっている必要がある）
- 週次更新のときは、新しい週のデータを作る前に上記 Discussions を確認する。
  前回レポート以降にコメントがあれば、件数と主な意見を短くまとめ、
  新しい週の要素に任意項目 `reader_comments_summary` として入れる。
  形式は文字列でも、`{"count": 件数, "summary": "要約"}` でも、
  `{"count": 件数, "items": ["意見1", "意見2"]}` でもよい。
  この項目がある週だけ、レポート末尾に「読者の声」欄が表示される。
- 要約に入れるのは意見の要点だけにする。荒らし・宣伝・個人情報
  （連絡先、実名、ID等）は除き、投稿者名も原則出さない。
  コメントが無い週は項目自体を入れない（欄は表示されない）。

## Xの声

- 週次更新のときは、Xのデッキ・連勝・ランク到達報告をまとめた公開記事等から直近約1週間の話題・評判・不満・盛り上がりを確認し、
  新しい週の要素に任意項目 `x_trend` として入れる。
  形式は `{"sourceName": 出典名, "sourceUrl": URL, "period": 集計期間,
  "count": 件数（出典に無い場合はその旨）, "summary": 要約,
  "items": ["傾向1", "傾向2"], "note": 注意書き}`。
- この項目がある週だけ「Xの声」欄が表示される。
  数字は出典にあるものだけを使い、生の声を環境全体の意見や使用率・勝率のように書かず、拾えた範囲が狭い場合はその旨を明記する。
  集計ソースが見つからない、または数字が薄い週は項目自体を入れない。
  投稿者名は原則出さない。
