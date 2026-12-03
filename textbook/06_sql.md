# 第6章 SQL入門 — データは会社ではDBに住んでいる

> **この章のゴール**: SELECT / JOIN / GROUP BY / ウィンドウ関数を使った集計が書け、
> 「SQLで絞ってからpandasに渡す」実務の型が身につく(Lv3+)。

現実の会社では、POSデータはCSVで転がっていません。**データベース(DB)**にあります。
分析者の実務は「DBからSQLで必要な部分を取り出す → pandasで加工・可視化・モデリング」
という二段構えです。SQLが書けない分析者は、毎回エンジニアにデータ抽出を頼む人になります。
それでは戦えません。

この章では、付属の **SQLite** データベース(`data/freshmart.db`)を使います。
SQLiteはファイル1個で動くDBで、Pythonに標準搭載。学習には最適です
(会社で使うPostgreSQLやBigQueryとも、この章の範囲の文法はほぼ共通です)。

> `freshmart.db` は `tools/build_sqlite.py` で、**第3章のクリーニングを適用済みの**データから
> 構築されています。なければ `python tools/build_sqlite.py` を実行してください。

---

## 6.1 接続して、まず1本

```python
import sqlite3
import pandas as pd

con = sqlite3.connect("data/freshmart.db")
pd.read_sql("SELECT COUNT(*) AS n FROM transactions", con)
```

```
        n
0  203699
```

`pd.read_sql(クエリ, con)` で、SQLの結果がそのままDataFrameになります。
この行数(203,699)が第3章のクリーニング後と一致することを確認してください。
**数字の照合は、環境をまたぐたびにやる**——これも実務の型です。

SQLの基本形はこれだけです:

```sql
SELECT 列1, 列2      -- 何を
FROM   テーブル       -- どこから
WHERE  条件          -- どの行を
GROUP BY 列          -- 何単位でまとめ
ORDER BY 列          -- どう並べる
LIMIT  件数          -- 何件まで
```

## 6.2 SELECT / WHERE — pandasの翻訳から入る

すでにpandasを知っているあなたは、対訳で覚えるのが最速です。

| やりたいこと | pandas | SQL |
|---|---|---|
| 列を選ぶ | `df[["a","b"]]` | `SELECT a, b FROM t` |
| 条件抽出 | `df[df["x"]>100]` | `WHERE x > 100` |
| かつ/または | `& \| \|` | `AND / OR` |
| いずれか | `.isin([...])` | `x IN (...)` |
| 欠損でない | `.notna()` | `x IS NOT NULL` |
| 件数 | `len(df)` | `COUNT(*)` |
| 並べ替え | `.sort_values()` | `ORDER BY x DESC` |

例: S03の高額明細(1,000円以上)を新しい順に5件:

```python
q = """
SELECT datetime, product_id, sales_amount
FROM transactions
WHERE store_id = 'S03' AND sales_amount >= 1000 AND quantity > 0
ORDER BY datetime DESC
LIMIT 5
"""
pd.read_sql(q, con)
```

文字列は**シングルクォート**(`'S03'`)。`= NULL` は動かず `IS NULL` を使う。
この2つが初心者の二大ハマりです。

## 6.3 GROUP BY と JOIN — 集計の本丸

店舗別売上(店名付き)。テーブルを繋ぐのが `JOIN` です:

```python
q = """
SELECT s.store_name,
       SUM(t.sales_amount) AS total_sales
FROM transactions t
JOIN stores s ON t.store_id = s.store_id
WHERE t.quantity > 0
GROUP BY s.store_name
ORDER BY total_sales DESC
"""
pd.read_sql(q, con)
```

```
  store_name  total_sales
0      大宮駅前店     16854494
1      浦和美園店     13801134
2       北千住店     10802999
3        川口店     10647308
4      松戸八柱店      7136922
```

> **数字が第2章と微妙に違う?** 第2章の店舗別売上は「生データ(重複・返品込み)」、
> こちらは「クリーニング済み+購買のみ」。**どの前処理を通った数字か**で値は変わります。
> 「同じ集計なのに数字が合わない」事件の犯人は、ほぼ毎回これです。

カテゴリ別(明細数と売上):

```python
q = """
SELECT p.category, COUNT(*) AS lines, SUM(t.sales_amount) AS sales
FROM transactions t
JOIN products p ON t.product_id = p.product_id
WHERE t.quantity > 0
GROUP BY p.category
ORDER BY sales DESC
LIMIT 5
"""
pd.read_sql(q, con)
```

```
  category  lines    sales
0       日配  34907  7717444
1       惣菜  17404  7256387
2       青果  32239  6982825
3       酒類   9035  6191198
4       精肉  12469  5835805
```

酒類は明細数9,035と少ないのに売上4位——単価が高いからです。`COUNT` と `SUM` を並べると、
こういう構造が一目で見えます。

JOINの種類は当面2つで足ります:
**INNER JOIN**(両方に存在する行だけ)と **LEFT JOIN**(左は全部残す)。
集計対象を欠けさせたくないときはLEFT、が基本方針です(pandasのmergeと同じ思想)。

補足: 集計結果に条件を付けるときは `WHERE` ではなく `HAVING` を使います
(`WHERE` は集計**前**の行に、`HAVING` は集計**後**のグループに効く):

```sql
GROUP BY p.category HAVING SUM(t.sales_amount) > 5000000
```

## 6.4 サブクエリとWITH句 — クエリを部品化する

「レシート単価の平均」を出すには、先に「レシートごとの合計」を作る必要があります。
段取りが要るクエリは **WITH句(CTE)** で部品化すると読みやすくなります:

```python
q = """
WITH basket AS (
    SELECT transaction_id, SUM(sales_amount) AS amount
    FROM transactions
    WHERE quantity > 0
    GROUP BY transaction_id
)
SELECT COUNT(*) AS baskets, ROUND(AVG(amount), 1) AS avg_basket
FROM basket
"""
pd.read_sql(q, con)     # baskets=65,501 / avg_basket=904.5 → 第4章と一致
```

## 6.5 ウィンドウ関数 — 実務SQLの飛び道具

「月次売上と、その**前月比**」のように「行をまたいだ比較」はウィンドウ関数の出番です。
S03の異変を、今度はSQLだけで再現します:

```python
q = """
WITH monthly AS (
    SELECT substr(datetime, 1, 7) AS ym,
           SUM(sales_amount) AS sales
    FROM transactions
    WHERE store_id = 'S03' AND quantity > 0
    GROUP BY ym
)
SELECT ym, sales,
       LAG(sales) OVER (ORDER BY ym) AS prev_sales,
       ROUND(100.0 * sales / LAG(sales) OVER (ORDER BY ym) - 100, 1) AS mom_pct
FROM monthly
ORDER BY ym
"""
pd.read_sql(q, con).tail(6)
```

```
         ym   sales  prev_sales  mom_pct
12  2026-01  636318    757471.0    -16.0
13  2026-02  429775    636318.0    -32.5   ← ここで崖
14  2026-03  457718    429775.0      6.5
15  2026-04  460128    457718.0      0.5
16  2026-05  447261    460128.0     -2.8
17  2026-06  354589    447261.0    -20.7
```

`LAG(x) OVER (ORDER BY ym)` = 「ymで並べたとき1つ前の行のx」。
仲間に `SUM(...) OVER (...)`(累計)、`ROW_NUMBER()`(連番・ランキング)、
`AVG(...) OVER (ORDER BY ym ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)`(移動平均)がいます。
求人票の「SQL経験」は、実質ここまで書けることを指します。

## 6.6 pandasとSQLの使い分け(実務の結論)

- **SQL側でやる**: 行の絞り込み・結合・集計。**データを小さくしてから**手元に持ってくる。DBは集計が得意で、20万行が2億行になっても同じクエリが動きます
- **pandas側でやる**: 可視化、複雑な変換、統計・機械学習。SQLで頑張りすぎない
- 黄金パターン: `df = pd.read_sql(集計クエリ, con)` → 以降はpandas
- なお、pandasからDBへ書き戻すのは `df.to_sql(...)`。分析結果をチームに共有する簡易手段としても使えます

使い終わったら `con.close()` を忘れずに。

## 章末演習

1. 会員(customer_idがNULLでない)購買だけの店舗別売上をSQLで出してください。
2. 「商品別売上TOP10」を商品名・カテゴリ付きで出してください(JOINを2回使います)。
3. `HAVING` を使い、「明細数が10,000行を超えるカテゴリ」だけを表示してください。
4. ウィンドウ関数で、S01の月次売上に**3ヶ月移動平均**列を追加してください。
5. 【応用】「各店舗で最も売れている商品(売上1位)」を1本のクエリで出してください(ヒント: `ROW_NUMBER() OVER (PARTITION BY store_id ORDER BY sales DESC)`)。
6. 【応用】第4章4.4の「店舗別 2〜6月累計の前年同期比」をSQLだけで再現し、pandasの結果と一致することを確認してください(ヒント: `substr(datetime,6,2)` で月、`substr(datetime,1,4)` で年が取れます)。

### 解答(骨子)

```sql
-- 1
SELECT store_id, SUM(sales_amount) FROM transactions
WHERE customer_id IS NOT NULL AND quantity > 0 GROUP BY store_id;

-- 2
SELECT p.product_name, p.category, SUM(t.sales_amount) AS sales
FROM transactions t JOIN products p ON t.product_id = p.product_id
WHERE t.quantity > 0
GROUP BY p.product_name, p.category ORDER BY sales DESC LIMIT 10;

-- 3
SELECT p.category, COUNT(*) AS lines FROM transactions t
JOIN products p ON t.product_id = p.product_id
WHERE t.quantity > 0 GROUP BY p.category HAVING COUNT(*) > 10000;

-- 4
WITH m AS (SELECT substr(datetime,1,7) ym, SUM(sales_amount) s
           FROM transactions WHERE store_id='S01' AND quantity>0 GROUP BY ym)
SELECT ym, s, ROUND(AVG(s) OVER (ORDER BY ym
       ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 0) AS ma3 FROM m;

-- 5
WITH ps AS (
  SELECT store_id, product_id, SUM(sales_amount) AS sales,
         ROW_NUMBER() OVER (PARTITION BY store_id
                            ORDER BY SUM(sales_amount) DESC) AS rn
  FROM transactions WHERE quantity > 0 GROUP BY store_id, product_id)
SELECT ps.store_id, p.product_name, ps.sales
FROM ps JOIN products p ON ps.product_id = p.product_id WHERE rn = 1;

-- 6(骨子): 年・月をsubstrで切り出し、月が'02'〜'06'をWHEREで絞り、
-- 年でGROUP BYした売上をCASE式かJOINで横持ちにして比を取る。
-- S03だけ -32.5% になれば正解
```

---

**次章予告**: いよいよ機械学習。ただし本書は「モデルの前にベースライン」
「精度の前にリーケージ」という順番で教えます。**派手さより、正しさ**。
