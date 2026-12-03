# 第2章 pandas入門 — 分析の腕力を作る

> **この章のゴール**: 20万行の売上明細を、抽出・集計・結合で自在に切り刻めるようになる(Lv1)。
> ここが全章の土台です。**この章だけは「調べながらできる」ではなく「手が勝手に動く」まで反復**してください。

登場人物を設定します。あなたはフレッシュマート本部に配属された分析担当。
初日、上司からこう言われました。

> 「POSデータ渡すから、まず**どの店が・何が・どれくらい売れてるのか**、ざっくり掴んでおいて」

やっていきましょう。

---

## 2.1 データを読み込む

ノートブックの先頭はいつもこれです:

```python
import pandas as pd
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Meiryo"

df = pd.read_csv("data/transactions.csv")
df.head(3)
```

```
     transaction_id  line_no             datetime store_id customer_id product_id  quantity  unit_price  discount_amount  sales_amount
0  S01-20250101-001        1  2025-01-01 09:33:00      S01         NaN      P0012         3         178                0           534
1  S01-20250101-001        2  2025-01-01 09:33:00      S01         NaN      P0050         1         298                0           298
2  S01-20250101-001        3  2025-01-01 09:33:00      S01         NaN      P0064         1         298                0           298
```

読み込んだものは **DataFrame**(表)です。1行 = レシート内の1商品明細。
`customer_id` が `NaN`(欠損)なのは、**非会員の買い物ではカードが提示されないから**です。
欠損 = エラーとは限らない。データの意味はドメイン(業務)が決めます。

まず全体のサイズと型を確認する癖をつけます:

```python
print(df.shape)        # (203849, 10) → 20万3849行 × 10列
df.info()
```

`df.info()` で各列の型(dtype)と欠損数が見えます。ここで気づいてほしいこと:

- `datetime` 列が **object(文字列)型**。日付として扱うには変換が要る(→2.7で事件が起きます)
- `customer_id` の non-null が 84,011。つまり **約20万件中、会員購買は約8.4万明細**

## 2.2 列と行を取り出す(選択)

```python
df["sales_amount"]                  # 1列 → Series
df[["store_id", "sales_amount"]]    # 複数列 → DataFrame
df.loc[0]                           # ラベルで1行
df.iloc[0:3]                        # 位置で行範囲
```

`loc` は「ラベル(名前)」、`iloc` は「位置(番号)」。最初は混乱しますが、
**迷ったら `loc`** で大抵通ります。

## 2.3 条件で絞る(フィルタ)

「S03(川口店)の、1,000円以上の明細だけ見たい」:

```python
s03 = df[df["store_id"] == "S03"]
big = df[(df["store_id"] == "S03") & (df["sales_amount"] >= 1000)]
print(len(s03), len(big))
```

**条件を`&`(かつ)`|`(または)で繋ぐときは、各条件を丸括弧で囲む。**
これを忘れた `df[df["a"] == 1 & df["b"] == 2]` は謎のエラーを吐きます(演算子の優先順位の罠)。
全員が一度はハマるので、先に踏んでおいてください。

便利な仲間:

```python
df["store_id"].isin(["S01", "S02"])      # いずれかに一致
df["customer_id"].notna()                 # 欠損でない(=会員購買)
df["product_id"].str.startswith("P00")    # 文字列条件
```

## 2.4 集計する(groupby)— この章の主役

「店舗別の売上合計」。分析の8割はgroupbyでできています。

```python
df.groupby("store_id")["sales_amount"].sum()
```

```
store_id
S01    16820834
S02    13783181
S03    10635289
S04    10789317
S05     7119940
```

大宮駅前店(S01)が最大で約1,682万円、松戸八柱店(S05)が最小。
複数の統計量を一度に出すなら `agg`:

```python
df.groupby("store_id")["sales_amount"].agg(["sum", "mean", "count"])
```

2軸で集計したいときは `pivot_table`:

```python
df["month"] = df["datetime"].str[:7]      # 文字列のまま「2025-01」を切り出す小技
pd.pivot_table(df, index="month", columns="store_id",
               values="sales_amount", aggfunc="sum")
```

> **現場ではこうする**: 集計結果を眺めるとき、**必ず「単位」と「分母」を口に出す**。
> 「S01の1,682万円」は18ヶ月合計? 月平均? 返品は含む? ——
> ここを曖昧にした数字が会議に出ると事故になります(今の数字は「18ヶ月合計・返品や重複も混ざった生データ」です。第3章で直します)。

## 2.5 表を繋ぐ(merge)

`transactions.csv` には商品IDしかありません。「何が売れたか」を知るには
商品マスタと**結合(join)**します。

```python
prod = pd.read_csv("data/products.csv")
m = df.merge(prod[["product_id", "product_name", "category"]],
             on="product_id", how="left")
m.groupby("category")["sales_amount"].sum().sort_values(ascending=False).head()
```

```
category
日配    7702482
惣菜    7249315
青果    6967773
酒類    6184825
精肉    5828070
```

日配(牛乳・豆腐・卵など)がトップ、惣菜・青果が続く。スーパーらしい構成です。
商品単位でも見てみます:

```python
m.groupby("product_name")["sales_amount"].sum().sort_values(ascending=False).head()
```

```
product_name
日本酒720ml    1614839
握り寿司10貫     1422764
バター         1347688
鍋つゆストレート    1179386
鶏むね肉        1014742
```

**mergeの3つの約束**:

1. `how="left"` を基本にする(左表の行数を守る)。`inner` は一致しない行が黙って消えます
2. 結合の**前後で行数を確認**する(`len(df)` と `len(m)`)。行が増えたらキーが重複しています
3. キー(`on=`)の列名と型が両表で一致しているか見る

> **つまずきポイント**: merge後に行数が**増える**事故。マスタ側にキー重複があると、
> 明細1行がマスタの重複数だけ複製されます。売上が水増しされた集計を役員に出す前に、
> `prod["product_id"].duplicated().sum()` で確認する癖を。

## 2.6 並べ替え・件数・上位

```python
df.sort_values("sales_amount", ascending=False).head()   # 高額明細TOP
df["store_id"].value_counts()                             # 店舗別の明細件数
df["product_id"].nunique()                                # 商品の種類数 → 127
```

`value_counts()` は「まず分布を見る」ための最速の道具です。新しい列に出会ったら
とりあえず `value_counts()`、が良い習慣です。

## 2.7 事件発生 — 日付が変換できない

月別分析のために `datetime` 列をちゃんと日付型にしましょう:

```python
df["datetime"] = pd.to_datetime(df["datetime"])
```

```
ValueError: time data "2025/02/11 18:41" doesn't match format "%Y-%m-%d %H:%M:%S".
```

**エラーになります。** 大半の行は `2025-01-01 09:33:00` 形式なのに、
一部だけ `2025/02/11 18:41` という**スラッシュ形式が混ざっている**からです。
レジ機器の設定差や手入力など、実データではよくある「書式ゆれ」です。

エラーメッセージは宝です。「どの値が」「どの形式に合わない」まで書いてくれています。
対処は次章でやります。**「データは汚れているのが普通」**——これがこの章の締めの教訓です。

---

## 章末演習(Lv1判定)

生データ(`transactions.csv`)のまま解いて構いません。

1. 松戸八柱店(S05)の明細だけを抽出し、明細数と売上合計を求めてください。
2. `quantity`(数量)の `value_counts()` を出し、**気になる値**を1つ挙げてください。
3. 店舗×カテゴリのピボットテーブル(売上合計)を作り、「惣菜」の売上が最も大きい店舗を答えてください。
4. 商品マスタと結合し、**カテゴリ別の平均単価(unit_priceの平均)**を高い順に並べてください。
5. 会員(customer_idあり)と非会員の明細1行あたり平均売上(sales_amountの平均)を比べてください。
6. 【応用】`transaction_id` ごとに `sales_amount` を合計して「レシート単価」を作り、その平均と中央値を出してください。平均と中央値が大きくズレる理由を1行で説明してください。

### 解答

```python
# 1
s05 = df[df["store_id"] == "S05"]
print(len(s05), s05["sales_amount"].sum())     # 24,664行 / 7,119,940円

# 2
df["quantity"].value_counts().sort_index().head()
# → 負の数量(-4〜-1)が存在する。返品明細(合計506行)。第3章で扱う

# 3
m = df.merge(prod[["product_id", "category"]], on="product_id", how="left")
pd.pivot_table(m, index="store_id", columns="category",
               values="sales_amount", aggfunc="sum")["惣菜"].idxmax()   # → S01

# 4
prod.groupby("category")["unit_price"].mean().sort_values(ascending=False)
# 酒類(平均898円)、鮮魚(568円)、米・乾物(497円)、精肉(445円)…の順

# 5
df.groupby(df["customer_id"].notna())["sales_amount"].mean()
# 非会員 288.5円 / 会員 292.5円。明細1行あたりではほぼ差がない
# (「会員はまとめ買いする」仮説を見るなら、明細ではなくレシート単位で比べる必要がある → 6へ)

# 6
basket = df.groupby("transaction_id")["sales_amount"].sum()
print(basket.mean(), basket.median())          # 平均 896.1円 / 中央値 742円
# 平均 > 中央値。少数の高額レシートが平均を引き上げる「右に裾の長い分布」だから
```

**合格ライン**: 1〜5を構文を調べずに書けたらLv1。6まで自力なら上出来です。

---

**次章予告**: 重複150行、返品506行、書式ゆれ60行、そして1900年生まれの会員。
汚れをすべて洗い出し、「分析に使える一枚板のデータ」を作ります。
