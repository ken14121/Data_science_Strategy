# -*- coding: utf-8 -*-
"""教科書に記載する数値の検証。教科書本文のコードと同一ロジックで実行する。"""
import numpy as np
import pandas as pd
from pathlib import Path
from scipy import stats

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)
DATA = Path(__file__).resolve().parents[1] / "data"

print("=" * 70)
print("A) 生データの状態")
print("=" * 70)
tx = pd.read_csv(DATA / "transactions.csv")
cust = pd.read_csv(DATA / "customers.csv")
prod = pd.read_csv(DATA / "products.csv")
stores = pd.read_csv(DATA / "stores.csv")
camp = pd.read_csv(DATA / "campaign.csv")

print("tx.shape:", tx.shape)
print("dtypes:\n", tx.dtypes)
print("欠損:\n", tx.isna().sum())
print("完全重複:", tx.duplicated().sum())
print("quantity<0:", (tx["quantity"] < 0).sum())
slash = tx["datetime"].str.contains("/").sum()
print("スラッシュ形式の日時:", slash)
print("cust欠損:\n", cust.isna().sum())
print("birth_year min/max:", cust["birth_year"].min(), cust["birth_year"].max())
print("prefecture:\n", cust["prefecture"].value_counts())
print("prod cost欠損:", prod["unit_cost"].isna().sum())

print("=" * 70)
print("B) クリーニング(教科書3章と同一)")
print("=" * 70)
df = tx.drop_duplicates().copy()
df["datetime"] = pd.to_datetime(df["datetime"], format="mixed")
df["date"] = df["datetime"].dt.date
df["is_member"] = df["customer_id"].notna()
print("クリーニング後:", df.shape)

# 会員マスタのクリーニング
cust["prefecture"] = cust["prefecture"].replace(
    {"埼玉": "埼玉県", "東京": "東京都", "千葉": "千葉県", "神奈川": "神奈川県"})
cust["birth_year"] = cust["birth_year"].where(cust["birth_year"] >= 1930)
cust["age"] = 2026 - cust["birth_year"]

print("=" * 70)
print("C) 全体像 (教科書4章)")
print("=" * 70)
sales = df[df["quantity"] > 0]  # 返品を除いた購買のみ
print("総売上(返品込み純額):", f"{df['sales_amount'].sum():,}")
print("総売上(購買のみ):", f"{sales['sales_amount'].sum():,}")
print("会員購買比率(明細ベース):", round(sales["is_member"].mean(), 3))

basket = sales.groupby("transaction_id").agg(
    amount=("sales_amount", "sum"), store_id=("store_id", "first"),
    dt=("datetime", "first"), customer_id=("customer_id", "first"))
print("バスケット数:", len(basket))
print("客単価 mean/median:", round(basket["amount"].mean(), 1), "/",
      basket["amount"].median())

df["ym"] = df["datetime"].dt.to_period("M")
sales_m = sales.copy()
sales_m["ym"] = sales_m["datetime"].dt.to_period("M")
pv = sales_m.pivot_table(index="ym", columns="store_id",
                         values="sales_amount", aggfunc="sum")
print("\n店舗×月 売上(千円):\n", (pv / 1000).round(0).astype(int).tail(8))

print("\n曜日別 平均日次売上(千円):")
daily = sales.copy()
daily["date"] = daily["datetime"].dt.date
d2 = daily.groupby("date")["sales_amount"].sum().reset_index()
d2["date"] = pd.to_datetime(d2["date"])
d2["wd"] = d2["date"].dt.day_name()
print((d2.groupby("wd")["sales_amount"].mean() / 1000).round(0))

print("\nカテゴリ別売上TOP5:")
cat = sales.merge(prod[["product_id", "category"]], on="product_id")
print((cat.groupby("category")["sales_amount"].sum().sort_values(ascending=False) / 1e6).round(2).head())

print("=" * 70)
print("D) S03の異変 (教科書4章・8章)")
print("=" * 70)
s03 = pv["S03"]
print("S03 月次売上(千円):\n", (s03 / 1000).round(0).astype(int))
jan, may = s03[pd.Period("2026-01")], s03[pd.Period("2026-05")]
print(f"2026-01 → 2026-05: {(may/jan-1)*100:.1f}%")
yoy = (s03[pd.Period("2026-05")] / s03[pd.Period("2025-05")] - 1) * 100
print(f"S03 2026-05 前年同月比: {yoy:.1f}%")
for st in ["S01", "S02", "S04", "S05"]:
    y = (pv[st][pd.Period("2026-05")] / pv[st][pd.Period("2025-05")] - 1) * 100
    print(f"{st} 2026-05 前年同月比: {y:.1f}%")

# 客数×客単価分解
bk = basket.copy()
bk["ym"] = pd.to_datetime(bk["dt"]).dt.to_period("M")
s03b = bk[bk["store_id"] == "S03"]
g = s03b.groupby("ym").agg(n=("amount", "size"), avg=("amount", "mean"))
print("\nS03 客数と客単価:\n", g.tail(8).round(0))

s03b = s03b.copy()
s03b["member"] = s03b["customer_id"].notna()
mm = s03b.groupby(["ym", "member"]).size().unstack()
mm.columns = ["非会員", "会員"]
print("\nS03 会員/非会員 客数:\n", mm.loc[pd.Period("2025-11"):].round(0))
print("非会員 2026-01→2026-05:",
      f"{(mm['非会員'][pd.Period('2026-05')]/mm['非会員'][pd.Period('2026-01')]-1)*100:.1f}%")
print("会員 2026-01→2026-05:",
      f"{(mm['会員'][pd.Period('2026-05')]/mm['会員'][pd.Period('2026-01')]-1)*100:.1f}%")

print("=" * 70)
print("E) キャンペーンA/Bテスト (教科書5章)")
print("=" * 70)
apr = sales[(sales["datetime"] >= "2026-04-01") & (sales["datetime"] < "2026-05-01")]
apr = apr.merge(prod[["product_id", "category"]], on="product_id")
souzai_buyers = set(apr.loc[apr["category"] == "惣菜", "customer_id"].dropna())
apr_spend = apr.groupby("customer_id")["sales_amount"].sum()

ab = camp.copy()
ab["souzai_flag"] = ab["customer_id"].isin(souzai_buyers).astype(int)
ab["apr_spend"] = ab["customer_id"].map(apr_spend).fillna(0)

summary = ab.groupby("group").agg(n=("customer_id", "size"),
                                  souzai_rate=("souzai_flag", "mean"),
                                  spend_mean=("apr_spend", "mean"))
print(summary.round(3))

t = ab[ab["group"] == "treatment"]
c = ab[ab["group"] == "control"]
tab = pd.crosstab(ab["group"], ab["souzai_flag"])
chi2, p_chi, dof, _ = stats.chi2_contingency(tab)
print(f"惣菜購入率: T={t['souzai_flag'].mean():.3f} C={c['souzai_flag'].mean():.3f}")
print(f"カイ二乗検定: chi2={chi2:.2f}, p={p_chi:.2e}")
tt = stats.ttest_ind(t["apr_spend"], c["apr_spend"], equal_var=False)
print(f"4月支出額: T平均={t['apr_spend'].mean():.0f} C平均={c['apr_spend'].mean():.0f}"
      f" 差={t['apr_spend'].mean()-c['apr_spend'].mean():.0f}")
print(f"Welchのt検定: t={tt.statistic:.2f}, p={tt.pvalue:.2e}")

# 事前期間のバランスチェック
pre = sales[(sales["datetime"] >= "2026-01-01") & (sales["datetime"] < "2026-04-01")]
pre_spend = pre.groupby("customer_id")["sales_amount"].sum()
ab["pre_spend"] = ab["customer_id"].map(pre_spend).fillna(0)
print("事前期間(1-3月)支出 T/C:",
      round(ab[ab.group == 'treatment']['pre_spend'].mean()),
      round(ab[ab.group == 'control']['pre_spend'].mean()))
tt_pre = stats.ttest_ind(ab[ab.group == 'treatment']['pre_spend'],
                         ab[ab.group == 'control']['pre_spend'], equal_var=False)
print(f"事前 t検定 p={tt_pre.pvalue:.3f}")

# ビジネス換算
uplift_rate = t["souzai_flag"].mean() - c["souzai_flag"].mean()
uplift_spend = t["apr_spend"].mean() - c["apr_spend"].mean()
print(f"1人あたり増分売上 {uplift_spend:.0f}円 × 1000人 = {uplift_spend*1000:,.0f}円")

print("=" * 70)
print("F) 反応予測モデル (教科書7章)")
print("=" * 70)
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, confusion_matrix, classification_report
from sklearn.preprocessing import StandardScaler

sent = pd.Timestamp("2026-03-28")
pre = sales[sales["datetime"] < sent].merge(prod[["product_id", "category"]],
                                            on="product_id")
feat = pre.groupby("customer_id").agg(
    frequency=("transaction_id", "nunique"),
    monetary=("sales_amount", "sum"),
    last_dt=("datetime", "max"))
souzai_amt = pre[pre["category"] == "惣菜"].groupby("customer_id")["sales_amount"].sum()
feat["souzai_amt"] = souzai_amt
feat["souzai_amt"] = feat["souzai_amt"].fillna(0)
feat["recency"] = (sent - feat["last_dt"]).dt.days
feat["souzai_ratio"] = feat["souzai_amt"] / feat["monetary"]
feat = feat.drop(columns=["last_dt", "souzai_amt"]).reset_index()

tr = camp[camp["group"] == "treatment"].copy()
tr["label"] = tr["customer_id"].isin(souzai_buyers).astype(int)
X = tr.merge(feat, on="customer_id", how="left")
X = X.merge(cust[["customer_id", "age", "gender"]], on="customer_id", how="left")
X["recency"] = X["recency"].fillna(450)
for c_ in ["frequency", "monetary", "souzai_ratio"]:
    X[c_] = X[c_].fillna(0)
X["age"] = X["age"].fillna(X["age"].median())
X["is_female"] = (X["gender"] == "F").astype(int)
FEATS = ["recency", "frequency", "monetary", "souzai_ratio", "age", "is_female"]
print("陽性率:", X["label"].mean().round(3))

X_tr, X_te, y_tr, y_te = train_test_split(X[FEATS], X["label"], test_size=0.3,
                                          random_state=42, stratify=X["label"])
sc = StandardScaler()
lr = LogisticRegression(random_state=42).fit(sc.fit_transform(X_tr), y_tr)
p_lr = lr.predict_proba(sc.transform(X_te))[:, 1]
print("LogReg AUC:", round(roc_auc_score(y_te, p_lr), 3))
print("係数:", dict(zip(FEATS, lr.coef_[0].round(2))))

gb0 = HistGradientBoostingClassifier(random_state=42).fit(X_tr, y_tr)
print("HistGB(デフォルト) AUC:",
      round(roc_auc_score(y_te, gb0.predict_proba(X_te)[:, 1]), 3))
gb = HistGradientBoostingClassifier(max_leaf_nodes=7, learning_rate=0.05,
                                    max_iter=300, l2_regularization=1.0,
                                    random_state=42).fit(X_tr, y_tr)
p_gb = gb.predict_proba(X_te)[:, 1]
print("HistGB(正則化) AUC:", round(roc_auc_score(y_te, p_gb), 3))
pred = (p_lr >= 0.5).astype(int)
print("LogReg 閾値0.5の混同行列:")
print(confusion_matrix(y_te, pred))
print(classification_report(y_te, pred, digits=3))
pred3 = (p_lr >= 0.3).astype(int)
print("LogReg 閾値0.3の混同行列:")
print(confusion_matrix(y_te, pred3))
from sklearn.metrics import precision_score, recall_score
print("閾値0.3 precision:", round(precision_score(y_te, pred3), 3),
      "recall:", round(recall_score(y_te, pred3), 3))

print("=" * 70)
print("G) 日次売上回帰 チェーン計(S03除く) (教科書7章)")
print("=" * 70)
from sklearn.metrics import mean_absolute_error
chain = sales[sales["store_id"] != "S03"].copy()
dd = chain.groupby(chain["datetime"].dt.date)["sales_amount"].sum().reset_index()
dd.columns = ["date", "sales"]
dd["date"] = pd.to_datetime(dd["date"])
dd["dow"] = dd["date"].dt.dayofweek
dd["month"] = dd["date"].dt.month
dd["is_payday"] = dd["date"].dt.day.isin([25, 26]).astype(int)
HOL = pd.to_datetime(["2025-01-01","2025-01-13","2025-02-11","2025-02-23","2025-02-24",
 "2025-03-20","2025-04-29","2025-05-03","2025-05-04","2025-05-05","2025-05-06",
 "2025-07-21","2025-08-11","2025-09-15","2025-09-23","2025-10-13","2025-11-03",
 "2025-11-23","2025-11-24","2026-01-01","2026-01-12","2026-02-11","2026-02-23",
 "2026-03-20","2026-04-29","2026-05-03","2026-05-04","2026-05-05","2026-05-06"])
dd["is_holiday"] = dd["date"].isin(HOL).astype(int)
dd["is_yearend"] = ((dd["month"] == 12) & (dd["date"].dt.day >= 29)).astype(int)
dd["is_jan1"] = ((dd["month"] == 1) & (dd["date"].dt.day == 1)).astype(int)
dd["is_early_jan"] = ((dd["month"] == 1) & (dd["date"].dt.day.isin([2, 3]))).astype(int)

train = dd[dd["date"] < "2026-01-01"]
test = dd[dd["date"] >= "2026-01-01"]
Xcols = ["dow", "month", "is_payday", "is_holiday", "is_yearend", "is_jan1", "is_early_jan"]
Xtr = pd.get_dummies(train[Xcols], columns=["dow", "month"])
Xte = pd.get_dummies(test[Xcols], columns=["dow", "month"]).reindex(columns=Xtr.columns, fill_value=0)

from sklearn.linear_model import LinearRegression
m = LinearRegression().fit(Xtr, train["sales"])
pred = m.predict(Xte)
mae = mean_absolute_error(test["sales"], pred)
base = train.groupby("dow")["sales"].mean()
naive = test["dow"].map(base)
mae0 = mean_absolute_error(test["sales"], naive)
print(f"平均日次売上(test): {test['sales'].mean():,.0f}")
print(f"ベースライン(曜日平均) MAE: {mae0:,.0f}")
print(f"線形回帰 MAE: {mae:,.0f} (改善率 {(1-mae/mae0)*100:.0f}%)")
err = pd.DataFrame({"date": test["date"].values, "y": test["sales"].values, "pred": pred})
err["ae_model"] = (err.y - err.pred).abs()
err["ae_naive"] = (err.y - naive.values).abs()
print("誤差が大きい日 TOP5(ベースライン):")
print(err.nlargest(5, "ae_naive")[["date", "y", "ae_naive", "ae_model"]].round(0))

print("=" * 70)
print("H) RFMクラスタリング (教科書7章)")
print("=" * 70)
from sklearn.cluster import KMeans
ref = pd.Timestamp("2026-07-01")
h = sales[sales["customer_id"].notna()].copy()
rfm = h.groupby("customer_id").agg(
    recency=("datetime", lambda s: (ref - s.max()).days),
    frequency=("transaction_id", "nunique"),
    monetary=("sales_amount", "sum"))
sc2 = StandardScaler()
Z = sc2.fit_transform(np.log1p(rfm))
km = KMeans(n_clusters=4, random_state=42, n_init=10).fit(Z)
rfm["cluster"] = km.labels_
prof = rfm.groupby("cluster").agg(n=("recency", "size"), R=("recency", "mean"),
                                  F=("frequency", "mean"), M=("monetary", "mean"))
print(prof.round(0))
print("会員数(購買あり):", len(rfm))
