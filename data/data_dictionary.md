# データ辞書 — フレッシュマート POSデータ

架空のスーパーマーケットチェーン「フレッシュマート」(埼玉・東京・千葉に5店舗)の
POSデータおよび会員データ。期間は **2025-01-01 〜 2026-06-30(18ヶ月)**。

> **重要な前提**
> - これは学習用に規模を縮約した「抽出サンプル」です。全レジ・全会員のデータではなく、
>   一部を抜き出したパネルデータだと思ってください(実務でも、まず抽出データで
>   分析することはよくあります)。**絶対額よりも、比率・傾向・構造**を見るための
>   データです。
> - 実データと同様、**このデータはそのまま使える保証がありません。** 欠損・重複・
>   表記ゆれ・入力ミスが意図的に含まれています。何がどこにあるかは、第3章で
>   自分の手で見つけてください。

---

## transactions.csv — 売上明細(約20万行)

1行 = 1つのレシート(transaction_id)の中の1商品明細。

| 列名 | 型 | 説明 |
|---|---|---|
| transaction_id | 文字列 | レシートID。`S01-20250101-001` の形式。先頭が `R-` の行は返品処理 |
| line_no | 整数 | レシート内の明細行番号 |
| datetime | 文字列 | 購買日時。**文字列であることに注意**(型変換は自分で行う) |
| store_id | 文字列 | 店舗ID(stores.csvに対応) |
| customer_id | 文字列 | 会員ID。**非会員の購買は空欄**(欠損 ≠ エラー) |
| product_id | 文字列 | 商品ID(products.csvに対応) |
| quantity | 整数 | 数量。**負の値は返品** |
| unit_price | 整数 | 販売単価(円) |
| discount_amount | 整数 | 値引額(円)。夕方の見切り品などを想定 |
| sales_amount | 整数 | 売上金額 = quantity × unit_price − discount_amount |

## stores.csv — 店舗マスタ(5行)

| 列名 | 説明 |
|---|---|
| store_id / store_name | 店舗ID / 店舗名 |
| store_type | 駅前型 / 郊外型 |
| prefecture / city | 都道府県 / 市区 |
| floor_area_sqm | 売場面積(㎡) |
| open_date | 開店日 |

## products.csv — 商品マスタ(127行)

| 列名 | 説明 |
|---|---|
| product_id / product_name | 商品ID / 商品名 |
| category | 12カテゴリ(青果・鮮魚・精肉・惣菜・日配・パン・菓子・飲料・酒類・冷凍食品・日用品・米・乾物) |
| unit_price | 標準売価(円) |
| unit_cost | 仕入原価(円)。粗利 = unit_price − unit_cost |

## customers.csv — 会員マスタ(4,000行)

| 列名 | 説明 |
|---|---|
| customer_id | 会員ID |
| gender | F / M(未回答あり) |
| birth_year | 生年(西暦)。未登録・入力ミスあり |
| prefecture | 居住都道府県 |
| join_date | 入会日 |
| home_store_id | 入会店舗 |

## campaign.csv — 2026年4月クーポン施策(2,000行)

2026年3月28日、アクティブ会員から2,000名を無作為抽出し、
**ランダムに半数へ「惣菜10%OFFクーポン(4月末まで)」を配信**した(treatment)。
残り半数には何も送っていない(control)。ランダム化比較試験(RCT)として設計されている。

| 列名 | 説明 |
|---|---|
| customer_id | 会員ID |
| group | treatment(配信) / control(非配信) |
| sent_date | 配信日(2026-03-28) |
| coupon_type | クーポン内容 |

---

## テーブル間のリレーション

```
transactions ── store_id ──→ stores
transactions ── product_id ─→ products
transactions ── customer_id → customers ←─ customer_id ── campaign
```

## 再現性について

`tools/generate_data.py` を実行すれば同一のデータが再生成されます(乱数シード固定)。
教科書本文に載っている数値は、すべてこのデータで実際に実行した結果です。
壊してしまっても作り直せるので、恐れずに触ってください。

## Excelで開くと文字化けする場合

CSVはUTF-8で保存されています。Excelでダブルクリックすると日本語が文字化けして
見えることがありますが、ファイルは壊れていません。この教科書ではpandasで読むのが
前提です(pandasなら問題なく読めます)。
