# 第3章 データ前処理 — 「捨てる・直す・残す」の判断力

> **この章のゴール**: 初見のデータに対する点検ルーチンを身につけ、
> 判断の理由を言語化しながらクリーニング済みデータを作る(Lv1+)。

実務のデータ分析は、時間の5〜7割が前処理です。ただし前処理の本質は
pandasの構文ではなく**判断**です。「この欠損は消すのか、埋めるのか、残すのか。なぜ?」
——この章では、その判断を7つの実例で訓練します。

前章の最後で `to_datetime` が爆発したところから再開しましょう。

---

## 3.1 点検ルーチン(初見データの儀式)

新しいデータを渡されたら、分析を始める前に**必ずこの5点**を回します。手癖にしてください。

```python
import pandas as pd
df = pd.read_csv("data/transactions.csv")

df.shape                              # (203849, 10)  規模感
df.info()                             # 型と欠損
df.describe()                         # 数値列の分布(min/maxに注目)
df.duplicated().sum()                 # 完全重複 → 150
df.isna().sum()                       # 列ごとの欠損数
```

この5行だけで、今回のデータからは次の「におい」が拾えます:

| 発見 | 状況 |
|---|---|
| 完全重複が **150行** | 同一明細が二重に存在 |
| `customer_id` 欠損 **119,838** | 非会員購買(仕様) |
| `quantity` の min が **負** | 返品明細が506行 |
| `datetime` が文字列で、一部 **書式ゆれ**(60行) | スラッシュ形式が混在 |

ここから1つずつ「判断」していきます。

## 3.2 判断①: 完全重複 → 削除する

```python
df[df.duplicated(keep=False)].sort_values(["transaction_id", "line_no"]).head(4)
```

同じレシート・同じ明細行がまるごと2回入っています。POS連携の二重送信を想定した汚れで、
**同一明細が2回存在する業務上の理由はない**ため、削除が正解です。

```python
df = df.drop_duplicates()
print(df.shape)     # (203699, 10)  ← 150行減った
```

> **現場ではこうする**: 消す前に**件数と例を記録**する。「重複150行(全体の0.07%)を削除」と
> 分析メモに残します。あとで「元データと行数が合わない」と言われたとき、即答できるように。

## 3.3 判断②: 書式ゆれの日時 → 直して変換する

```python
pd.to_datetime(df["datetime"])   # ValueError: "2025/02/11 18:41" doesn't match ...
```

まず敵の姿を見ます。スラッシュを含む行だけ抽出:

```python
mask = df["datetime"].str.contains("/")
print(mask.sum())                # 60行
df.loc[mask, "datetime"].head()
```

60行だけ `2025/02/11 18:41` 形式。pandas 2系なら `format="mixed"` で
**行ごとに書式を推定**して読めます:

```python
df["datetime"] = pd.to_datetime(df["datetime"], format="mixed")
df["datetime"].dtype               # datetime64[ns] になった
```

変換できたら、**範囲の妥当性**を必ず確認します:

```python
print(df["datetime"].min(), df["datetime"].max())
# 2025-01-01 09:01:00 〜 2026-06-30 21:57:00 → データ辞書の期間と一致。OK
```

> **つまずきポイント**: `errors="coerce"` を安易に使うと、変換できない値が
> **黙ってNaT(欠損)になり消えます**。まず原因を見る → 直せるなら直す →
> どうしても駄目な行だけcoerce、の順番で。「黙って消える」は前処理で最も怖い事故です。

## 3.4 判断③: 返品(負の数量)→ 消さずに「分けて」持つ

```python
returns = df[df["quantity"] < 0]
print(len(returns), returns["sales_amount"].sum())    # 506行 / 約-13.6万円
```

返品は汚れではなく**業務イベント**です。削除すると「売上総額」が返品を無視した過大な値になります。
一方、「客単価」や「購買行動」の分析に混ぜると平均を歪めます。つまり——

**結論: フラグを立てて残し、分析ごとに含めるか選ぶ。**

```python
df["is_return"] = df["quantity"] < 0
sales = df[~df["is_return"]]          # 購買のみのビュー
```

このデータでは、購買のみの総売上 59,242,857円、返品込み純額 59,107,050円。
差は約0.2%ですが、**「どちらの定義か」を言えることが重要**です。

## 3.5 判断④: 会員IDの欠損 → 仕様として残す

`customer_id` の欠損119,838件は非会員購買です。埋めるのは論外(存在しない会員を捏造することになる)、
削除も論外(売上の6割を捨てることになる)。**残して、必要なとき `notna()` で会員だけ抽出**します。

> 欠損には2種類あります。**「値があるはずなのに無い」欠損**(計測ミス等)と、
> **「無いことに意味がある」欠損**(非会員・未回答)。対処が真逆になるので、
> 手を動かす前にどちらかを考える。分からなければ**データの持ち主に聞く**。
> 「聞く」も前処理の正当な手段です。

## 3.6 判断⑤: 会員マスタの汚れ → ドメイン知識で線を引く

```python
cust = pd.read_csv("data/customers.csv")
cust.isna().sum()                      # gender 174 / birth_year 160
cust["birth_year"].describe()          # min が 1900.0 !?
cust["prefecture"].value_counts()
```

```
埼玉県     2179
東京都     1025
千葉県      575
神奈川県     191
埼玉        17
千葉         5
東京         4
神奈川        4
```

3つの問題が見つかりました。

**(a) 生年1900年**: 126歳の会員は考えにくい。入会フォームの初期値のまま登録された
入力ミスと判断し、**「1930年より前は欠損扱い」**にします(1930年 = 96歳を上限とする判断。
この線引きに唯一の正解はありません。**理由を言えることが正解**です)。

```python
cust["birth_year"] = cust["birth_year"].where(cust["birth_year"] >= 1930)
cust["age"] = 2026 - cust["birth_year"]
```

**(b) 都道府県の表記ゆれ**: 「埼玉」と「埼玉県」は人間には同じでも、`groupby` には別物です。
正規化辞書で潰します:

```python
cust["prefecture"] = cust["prefecture"].replace(
    {"埼玉": "埼玉県", "東京": "東京都", "千葉": "千葉県", "神奈川": "神奈川県"})
```

**(c) gender欠損174件**: 「未回答」という情報として残します。集計時は
`fillna("未回答")` で明示カテゴリにするのが誠実です。

## 3.7 判断⑥: 商品マスタの原価欠損 → 用途で決める

```python
prod = pd.read_csv("data/products.csv")
prod[prod["unit_cost"].isna()]        # 5商品だけ原価が未登録
```

粗利分析をするときだけ問題になります。選択肢は
(1) その5商品を粗利分析から除外、(2) 同カテゴリの平均原価率で補完。
本書では**カテゴリ平均原価率での補完**を採用します(除外だと売上構成が歪むため):

```python
prod["cost_rate"] = prod["unit_cost"] / prod["unit_price"]
cat_rate = prod.groupby("category")["cost_rate"].transform("mean")
prod["unit_cost"] = prod["unit_cost"].fillna(prod["unit_price"] * cat_rate)
```

> **補完(imputation)の心得**: 補完は「嘘を1つ許す」行為です。
> 件数が少なく・分析の主役でない列に限る。主役の列が大量欠損なら、
> 補完でごまかさず「このデータでは答えられない」と言うのが正しい分析です。

## 3.8 クリーニングを1本のスクリプトにまとめる

ノートブックで試行錯誤した結果は、**再実行可能な1本の処理**に固めます。
これが「3ヶ月後の自分」と「チーム」への納品物です。

```python
import pandas as pd

def load_clean_transactions(path="data/transactions.csv"):
    df = pd.read_csv(path)
    df = df.drop_duplicates()
    df["datetime"] = pd.to_datetime(df["datetime"], format="mixed")
    df["is_return"] = df["quantity"] < 0
    df["date"] = df["datetime"].dt.date
    df["ym"] = df["datetime"].dt.to_period("M").astype(str)
    return df

df = load_clean_transactions()
df.to_parquet("data/transactions_clean.parquet")   # 型を保ったまま保存
print(df.shape)    # (203699, 13)
```

CSVではなく**parquet**で保存するのは、日付型などの型情報が保存され、読み書きも速いからです。
第4章以降はこのparquetを読み込んで始めます。

## 3.9 前処理チェックリスト(保存版)

初見データに対して、上から順に:

1. shape / info / describe / duplicated / isna の5点セット
2. 主キー(この場合 transaction_id + line_no)の一意性
3. 日付列: 型・範囲・書式ゆれ
4. 数値列: min/max の業務的妥当性(負・ゼロ・桁違い)
5. カテゴリ列: value_counts で表記ゆれ・想定外の値
6. 結合キー: 両テーブルでの型一致・重複
7. **すべての判断と件数をメモに残す**

---

## 章末演習

1. `stores.csv` の `open_date` を日付型に変換し、最も新しい店舗を答えてください。
2. 返品506行を `transaction_id` の先頭2文字で確認してください(返品レシートのID体系はどうなっていますか?)。
3. 会員マスタで、クリーニング後の `age` の平均・最小・最大を出してください。
4. 「重複を削除せずに」店舗別売上を集計した場合、S01の売上は正しい値より何円多く出るか計算してください。
5. 【応用】`load_clean_transactions` に「明細単位の粗利額(gross_profit)を列として付与する」機能を追加してください(products.csv と結合し、`(unit_price - unit_cost) * quantity` から値引 `discount_amount` を引く)。

### 解答

```python
# 1
stores = pd.read_csv("data/stores.csv")
stores["open_date"] = pd.to_datetime(stores["open_date"])
stores.loc[stores["open_date"].idxmax(), "store_name"]

# 2
df[df["quantity"] < 0]["transaction_id"].str[:2].value_counts()
# → すべて "R-" で始まる。返品は専用のID体系を持つ

# 3
cust["age"].agg(["mean", "min", "max"])   # 平均48.7歳 / 最小20歳 / 最大79歳

# 4
raw = pd.read_csv("data/transactions.csv")
dup_s01 = raw[raw.duplicated() & (raw["store_id"] == "S01")]
dup_s01["sales_amount"].sum()   # この金額ぶん過大計上される

# 5(骨子)
prod = pd.read_csv("data/products.csv")
# 3.7の原価補完を適用したうえで
df = df.merge(prod[["product_id", "unit_cost"]], on="product_id", how="left")
df["gross_profit"] = (df["unit_price"] - df["unit_cost"]) * df["quantity"] - df["discount_amount"]
```

---

**次章予告**: きれいになったデータで、いよいよ探索(EDA)へ。
全店を俯瞰する中で、**川口店(S03)の数字に何かが起きている**ことに気づきます。
