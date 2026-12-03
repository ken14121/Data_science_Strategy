# -*- coding: utf-8 -*-
"""
フレッシュマート 学習用POSデータ生成スクリプト
================================================
架空のスーパーマーケットチェーン「フレッシュマート」の
2025-01-01 〜 2026-06-30 のPOSデータ(抽出サンプル)を生成する。

生成されるファイル(data/ 配下):
  - stores.csv        店舗マスタ
  - products.csv      商品マスタ
  - customers.csv     会員マスタ
  - transactions.csv  売上明細(1行 = 1商品明細)
  - campaign.csv      2026年4月クーポン施策の配信リスト

実行方法:
  python tools/generate_data.py

※ 乱数シードを固定しているため、誰が実行しても同じデータになります。
※ 教科書本文の数値は SEED=42 で生成したデータに基づきます。
"""
import numpy as np
import pandas as pd
from pathlib import Path

SEED = 42
rng = np.random.default_rng(SEED)

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "data"
OUT.mkdir(parents=True, exist_ok=True)

START = pd.Timestamp("2025-01-01")
END = pd.Timestamp("2026-06-30")
DATES = pd.date_range(START, END, freq="D")

# ---------------------------------------------------------------
# 祝日(2025-01 〜 2026-06)
# ---------------------------------------------------------------
HOLIDAYS = set(pd.to_datetime([
    "2025-01-01", "2025-01-13", "2025-02-11", "2025-02-23", "2025-02-24",
    "2025-03-20", "2025-04-29", "2025-05-03", "2025-05-04", "2025-05-05",
    "2025-05-06", "2025-07-21", "2025-08-11", "2025-09-15", "2025-09-23",
    "2025-10-13", "2025-11-03", "2025-11-23", "2025-11-24",
    "2026-01-01", "2026-01-12", "2026-02-11", "2026-02-23", "2026-03-20",
    "2026-04-29", "2026-05-03", "2026-05-04", "2026-05-05", "2026-05-06",
]).date)

MONTH_F = {1: 0.96, 2: 0.94, 3: 1.02, 4: 1.00, 5: 1.02, 6: 0.98,
           7: 1.05, 8: 1.06, 9: 0.99, 10: 1.00, 11: 1.02, 12: 1.18}
WD_F = {0: 1.00, 1: 0.97, 2: 0.97, 3: 1.00, 4: 1.10, 5: 1.35, 6: 1.28}

# ---------------------------------------------------------------
# 店舗マスタ
# ---------------------------------------------------------------
stores = pd.DataFrame([
    ("S01", "大宮駅前店",   "駅前型", "埼玉県", "さいたま市", 1650, "2012-03-15"),
    ("S02", "浦和美園店",   "郊外型", "埼玉県", "さいたま市", 1980, "2016-11-02"),
    ("S03", "川口店",       "駅前型", "埼玉県", "川口市",     1320, "2010-06-20"),
    ("S04", "北千住店",     "駅前型", "東京都", "足立区",     1180, "2018-04-27"),
    ("S05", "松戸八柱店",   "郊外型", "千葉県", "松戸市",      920, "2020-09-10"),
], columns=["store_id", "store_name", "store_type", "prefecture", "city",
            "floor_area_sqm", "open_date"])

BASE_BASKETS = {"S01": 30, "S02": 25, "S03": 21, "S04": 19, "S05": 13}
STORE_IDS = list(BASE_BASKETS.keys())

# ---------------------------------------------------------------
# 商品マスタ
# ---------------------------------------------------------------
CATALOG = {
    "青果": [("キャベツ", 158), ("レタス", 178), ("トマト", 298), ("ミニトマト", 248),
             ("きゅうり", 98), ("たまねぎ", 198), ("じゃがいも", 248), ("にんじん", 158),
             ("ほうれん草", 158), ("小松菜", 128), ("ブロッコリー", 198), ("長ねぎ", 178),
             ("なす", 178), ("ピーマン", 128), ("もやし", 38), ("バナナ", 158),
             ("りんご", 158), ("みかん", 398), ("いちご", 498), ("アボカド", 128)],
    "鮮魚": [("サーモン刺身", 598), ("まぐろ切落し", 498), ("ぶり切身", 398),
             ("さば切身", 298), ("あじ開き", 258), ("ほっけ干物", 398),
             ("むきえび", 498), ("しらす", 298), ("たこぶつ", 458), ("うなぎ蒲焼", 1980)],
    "精肉": [("国産豚こま切れ", 398), ("豚バラスライス", 478), ("鶏むね肉", 298),
             ("鶏もも肉", 428), ("牛切落し", 698), ("牛バラカルビ", 980),
             ("合挽きミンチ", 348), ("ウインナー", 298), ("ベーコン", 278),
             ("ロースハム", 248)],
    "惣菜": [("幕の内弁当", 598), ("のり弁当", 398), ("唐揚げ弁当", 498),
             ("鶏の唐揚げ", 398), ("コロッケ", 98), ("アジフライ", 158),
             ("ポテトサラダ", 198), ("マカロニサラダ", 178), ("海苔巻き", 398),
             ("いなり寿司", 298), ("握り寿司10貫", 980), ("おでんパック", 398),
             ("焼き鳥盛合せ", 498)],
    "日配": [("牛乳1L", 238), ("ヨーグルト4連", 158), ("たまご10個", 258),
             ("絹豆腐", 98), ("木綿豆腐", 98), ("納豆3パック", 98),
             ("スライスチーズ", 198), ("バター", 398), ("餃子の皮", 98),
             ("うどん玉", 38), ("鍋つゆストレート", 298), ("キムチ", 298)],
    "パン": [("食パン6枚切", 158), ("ロールパン", 128), ("クロワッサン", 158),
             ("メロンパン", 128), ("カレーパン", 148), ("サンドイッチ", 298),
             ("あんぱん", 118), ("バゲット", 258)],
    "菓子": [("ポテトチップス", 128), ("チョコレート", 198), ("クッキー", 248),
             ("せんべい", 198), ("グミ", 118), ("アイスクリーム", 298),
             ("アイスバー6本", 398), ("ガム", 118), ("ビスケット", 178), ("ラムネ", 98)],
    "飲料": [("ミネラルウォーター2L", 98), ("緑茶600ml", 108), ("麦茶2L", 128),
             ("コーラ500ml", 128), ("炭酸水500ml", 88), ("オレンジジュース1L", 198),
             ("スポーツドリンク500ml", 128), ("コーヒー無糖900ml", 128),
             ("エナジードリンク", 198), ("野菜ジュース720ml", 198)],
    "酒類": [("ビール6缶パック", 1408), ("発泡酒6缶パック", 998),
             ("缶チューハイ500ml", 178), ("ハイボール缶", 188), ("日本酒720ml", 1078),
             ("赤ワイン", 898), ("白ワイン", 858), ("焼酎パック1.8L", 1578)],
    "冷凍食品": [("冷凍餃子", 258), ("冷凍チャーハン", 298), ("冷凍うどん3食", 198),
                 ("冷凍から揚げ", 358), ("冷凍ピザ", 398), ("冷凍ブロッコリー", 198),
                 ("冷凍パスタ", 248), ("冷凍たこ焼き", 258)],
    "日用品": [("ティッシュ5箱", 398), ("トイレットペーパー12R", 498),
               ("食器用洗剤", 158), ("洗濯洗剤", 428), ("シャンプー", 698),
               ("歯磨き粉", 248), ("ラップ30m", 198), ("ゴミ袋45L", 298)],
    "米・乾物": [("無洗米5kg", 2178), ("パスタ1kg", 358), ("そうめん", 398),
                 ("小麦粉1kg", 258), ("砂糖1kg", 238), ("味噌750g", 348),
                 ("醤油1L", 328), ("みりん1L", 398), ("カレールー", 228),
                 ("シチュールー", 238)],
}
CAT_W = {"青果": 0.14, "日配": 0.13, "飲料": 0.11, "菓子": 0.10, "惣菜": 0.10,
         "パン": 0.08, "精肉": 0.08, "鮮魚": 0.06, "冷凍食品": 0.07, "酒類": 0.06,
         "日用品": 0.04, "米・乾物": 0.03}

SUMMER_ITEMS = {"アイスクリーム", "アイスバー6本", "麦茶2L", "炭酸水500ml",
                "スポーツドリンク500ml", "そうめん", "冷凍うどん3食", "ミネラルウォーター2L"}
WINTER_ITEMS = {"鍋つゆストレート", "おでんパック", "シチュールー", "カレールー",
                "キムチ", "木綿豆腐", "うどん玉", "みかん"}

def season_mult(name: str, month: int) -> float:
    if name in SUMMER_ITEMS:
        return {6: 2.2, 7: 2.5, 8: 2.5, 5: 1.4, 9: 1.4}.get(month, 0.5)
    if name in WINTER_ITEMS:
        return {11: 2.0, 12: 2.3, 1: 2.3, 2: 2.0, 3: 1.2, 10: 1.2}.get(month, 0.45)
    return 1.0

rows = []
pid = 0
for cat, items in CATALOG.items():
    for name, price in items:
        pid += 1
        cost = int(round(price * rng.uniform(0.60, 0.78)))
        rows.append((f"P{pid:04d}", name, cat, price, cost))
products = pd.DataFrame(rows, columns=["product_id", "product_name", "category",
                                       "unit_price", "unit_cost"])
# 汚れ: 原価が未登録の商品が5件
missing_cost_idx = rng.choice(len(products), size=5, replace=False)
products.loc[missing_cost_idx, "unit_cost"] = np.nan

# 商品ごとの基礎人気(月別重みのベース)。高単価品はやや選ばれにくくする

pop_noise = rng.lognormal(0, 0.35, size=len(products))
price_damp = (300.0 / products["unit_price"].to_numpy()) ** 0.5
base_w = products["category"].map(CAT_W).to_numpy() \
    / products.groupby("category")["product_id"].transform("count").to_numpy()
base_w = base_w * pop_noise * price_damp

# 月ごとの商品選択確率ベクトルを前計算
MONTH_PROB = {}
for m in range(1, 13):
    w = base_w * np.array([season_mult(n, m) for n in products["product_name"]])
    MONTH_PROB[m] = w / w.sum()
PROD_IDS = products["product_id"].to_numpy()
PROD_PRICE = products["unit_price"].to_numpy()
SOUZAI_IDX = np.where(products["category"].to_numpy() == "惣菜")[0]

# ---------------------------------------------------------------
# 会員マスタ
# ---------------------------------------------------------------
N_CUST = 4000
cust_ids = np.array([f"C{i:05d}" for i in range(1, N_CUST + 1)])

age_band = rng.choice([25, 35, 45, 55, 65, 75], size=N_CUST,
                      p=[0.12, 0.18, 0.22, 0.20, 0.18, 0.10])
age = age_band + rng.integers(-5, 5, size=N_CUST)
birth_year = (2026 - age).astype(float)
birth_year[rng.choice(N_CUST, size=int(N_CUST * 0.04), replace=False)] = np.nan  # 未登録
birth_year[rng.choice(N_CUST, size=3, replace=False)] = 1900                     # 入力ミス

gender = rng.choice(["F", "M", None], size=N_CUST, p=[0.54, 0.42, 0.04])

pref = rng.choice(["埼玉県", "東京都", "千葉県", "神奈川県"], size=N_CUST,
                  p=[0.55, 0.25, 0.15, 0.05]).astype(object)
yure_idx = rng.choice(N_CUST, size=30, replace=False)                             # 表記ゆれ
for i in yure_idx:
    pref[i] = pref[i].replace("県", "").replace("都", "")

join_offset = rng.integers(0, (pd.Timestamp("2026-06-01") - pd.Timestamp("2018-01-01")).days,
                           size=N_CUST)
join_date = pd.Timestamp("2018-01-01") + pd.to_timedelta(join_offset, unit="D")

home_store = rng.choice(STORE_IDS, size=N_CUST, p=[0.28, 0.22, 0.20, 0.18, 0.12])
activity = rng.lognormal(-0.3, 0.7, size=N_CUST)  # 週あたり来店回数の潜在パラメータ
souzai_mult = np.clip(rng.lognormal(0.0, 0.55, size=N_CUST), 0.3, 3.0)  # 惣菜嗜好

# 離反: 8% の会員は途中で購買が止まる(教科書では発展課題で使用)
churn_date = np.full(N_CUST, np.datetime64("NaT"), dtype="datetime64[ns]")
churn_idx = rng.choice(N_CUST, size=int(N_CUST * 0.08), replace=False)
churn_offset = rng.integers(0, (pd.Timestamp("2026-03-31") - pd.Timestamp("2025-07-01")).days,
                            size=len(churn_idx))
churn_date[churn_idx] = (pd.Timestamp("2025-07-01")
                         + pd.to_timedelta(churn_offset, unit="D")).to_numpy()

customers = pd.DataFrame({
    "customer_id": cust_ids, "gender": gender, "birth_year": birth_year,
    "prefecture": pref, "join_date": join_date.strftime("%Y-%m-%d"),
    "home_store_id": home_store,
})

# ---------------------------------------------------------------
# キャンペーン(2026年4月 惣菜10%OFFクーポン, ランダム化比較試験)
# ---------------------------------------------------------------
eligible = np.where(
    (join_date < pd.Timestamp("2026-01-01"))
    & (pd.isna(churn_date) | (churn_date > np.datetime64("2026-04-30")))
)[0]
camp_idx = rng.choice(eligible, size=2000, replace=False)
camp_group = rng.permutation(np.array(["treatment"] * 1000 + ["control"] * 1000))
campaign = pd.DataFrame({
    "customer_id": cust_ids[camp_idx],
    "group": camp_group,
    "sent_date": "2026-03-28",
    "coupon_type": "惣菜10%OFF(2026年4月末まで)",
}).sort_values("customer_id").reset_index(drop=True)
TREATED = set(campaign.loc[campaign["group"] == "treatment", "customer_id"])

# ---------------------------------------------------------------
# (店舗 × 月) ごとの会員候補リストを前計算
# ---------------------------------------------------------------
join_np = join_date.to_numpy()
months = pd.period_range(START, END, freq="M")
CAND = {}
for pm in months:
    m_start = pm.to_timestamp().to_datetime64()
    m_end = (pm.to_timestamp("s") + pd.offsets.MonthEnd(0)).to_datetime64()
    active = (join_np <= m_start) & (pd.isna(churn_date) | (churn_date >= m_end))
    is_april = (pm.year == 2026 and pm.month == 4)
    for s in STORE_IDS:
        idx = np.where(active)[0]
        w = activity[idx] * np.where(home_store[idx] == s, 2.5, 0.5)
        if is_april:  # クーポンによる来店増(treatment群のみ)
            treated_mask = np.isin(cust_ids[idx], list(TREATED))
            w = w * np.where(treated_mask, 1.30, 1.0)
        CAND[(s, pm.year, pm.month)] = (idx, w / w.sum())

# ---------------------------------------------------------------
# 売上明細の生成
# ---------------------------------------------------------------
HOURS = np.arange(9, 22)
HP = np.array([4, 7, 9, 8, 6, 5, 6, 8, 11, 12, 9, 6, 3], dtype=float)
HP = HP / HP.sum()

def day_factor(d: pd.Timestamp) -> float:
    f = WD_F[d.weekday()] * MONTH_F[d.month]
    if d.date() in HOLIDAYS:
        f *= 1.22
    if d.day == 25:
        f *= 1.15
    elif d.day == 26:
        f *= 1.08
    if d.month == 12 and d.day >= 29:
        f *= 1.70
    elif d.month == 1 and d.day == 1:
        f *= 0.35
    elif d.month == 1 and d.day in (2, 3):
        f *= 1.20
    return f

def s03_factor(d: pd.Timestamp) -> float:
    """2026-02-01 に近隣へ競合が出店した想定。段差 + 緩やかな悪化。"""
    if d < pd.Timestamp("2026-02-01"):
        return 1.0
    days = (d - pd.Timestamp("2026-02-01")).days
    return max(0.62, 0.72 - 0.0007 * days)

records = []
for d in DATES:
    dstr = d.strftime("%Y%m%d")
    df_f = day_factor(d)
    for s in STORE_IDS:
        lam = BASE_BASKETS[s] * df_f
        p_member = 0.38
        if s == "S03":
            lam *= s03_factor(d)
            if d >= pd.Timestamp("2026-02-01"):
                p_member = 0.50   # フリー客が競合に流出し会員比率は上昇
        lam *= rng.normal(1.0, 0.05)
        n_baskets = rng.poisson(max(lam, 0.1))
        if n_baskets == 0:
            continue
        cand_idx, cand_w = CAND[(s, d.year, d.month)]
        hours = rng.choice(HOURS, size=n_baskets, p=HP)
        for b in range(n_baskets):
            ts = d + pd.Timedelta(hours=int(hours[b]), minutes=int(rng.integers(0, 60)))
            member = None
            m_i = -1
            if rng.random() < p_member and len(cand_idx) > 0:
                m_i = int(rng.choice(cand_idx, p=cand_w))
                member = cust_ids[m_i]
            n_items = min(12, 1 + rng.poisson(2.0 + (0.4 if member else 0.0)))
            if member is None:
                probs = MONTH_PROB[d.month]
            else:  # 会員は惣菜嗜好を反映
                probs = MONTH_PROB[d.month].copy()
                probs[SOUZAI_IDX] *= souzai_mult[m_i]
                probs /= probs.sum()
            item_idx = rng.choice(len(PROD_IDS), size=n_items, p=probs)
            # クーポン反応: treatment会員は4月に惣菜を追加購入しやすい
            # (惣菜好きほど・普段あまり来ない人ほど反応しやすい)
            if member in TREATED and d.year == 2026 and d.month == 4:
                use_p = min(0.85, 0.05 + 0.28 * souzai_mult[m_i]
                            + (0.15 if activity[m_i] < 0.6 else 0.0))
                if rng.random() < use_p:
                    item_idx = np.append(item_idx, rng.choice(SOUZAI_IDX))
            tid = f"{s}-{dstr}-{b + 1:03d}"
            uniq, cnt = np.unique(item_idx, return_counts=True)
            for line_no, (pi, extra) in enumerate(zip(uniq, cnt), start=1):
                qty = int(rng.choice([1, 2, 3], p=[0.82, 0.14, 0.04])) + int(extra - 1)
                price = int(PROD_PRICE[pi])
                disc = 0
                if rng.random() < 0.08:
                    disc = int(round(price * qty * rng.choice([0.10, 0.20, 0.30])))
                records.append((tid, line_no, ts, s, member,
                                PROD_IDS[pi], qty, price, disc,
                                price * qty - disc))

tx = pd.DataFrame(records, columns=[
    "transaction_id", "line_no", "datetime", "store_id", "customer_id",
    "product_id", "quantity", "unit_price", "discount_amount", "sales_amount",
]).sort_values(["datetime", "transaction_id", "line_no"]).reset_index(drop=True)

# --- 返品(数量マイナスの行) ---------------------------------
ret_idx = rng.choice(len(tx), size=int(len(tx) * 0.0025), replace=False)
ret = tx.loc[ret_idx].copy()
ret["transaction_id"] = "R-" + ret["transaction_id"]
ret["line_no"] = 1
ret["datetime"] = ret["datetime"] + pd.to_timedelta(rng.integers(1, 4, len(ret)), unit="D")
ret = ret[ret["datetime"] <= END + pd.Timedelta(hours=21)]
ret["quantity"] = -ret["quantity"]
ret["sales_amount"] = -ret["sales_amount"]
ret["discount_amount"] = -ret["discount_amount"]
tx = pd.concat([tx, ret], ignore_index=True)
tx = tx.sort_values(["datetime", "transaction_id", "line_no"]).reset_index(drop=True)

# --- 汚れ: 完全重複行(システム連携時の二重登録を想定) --------
dup_idx = rng.choice(len(tx), size=150, replace=False)
tx = pd.concat([tx, tx.loc[dup_idx]], ignore_index=True)   # 末尾に付加

# --- 汚れ: 日時の書式ゆれ ---------------------------------------
dt_str = tx["datetime"].dt.strftime("%Y-%m-%d %H:%M:%S")
mixed_idx = rng.choice(len(tx), size=60, replace=False)
dt_str.iloc[mixed_idx] = tx["datetime"].iloc[mixed_idx].dt.strftime("%Y/%m/%d %H:%M")
tx["datetime"] = dt_str

# ---------------------------------------------------------------
# 保存
# ---------------------------------------------------------------
stores.to_csv(OUT / "stores.csv", index=False)
products.to_csv(OUT / "products.csv", index=False)
customers.to_csv(OUT / "customers.csv", index=False)
campaign.to_csv(OUT / "campaign.csv", index=False)
tx.to_csv(OUT / "transactions.csv", index=False)

print("生成完了")
print(f"  stores       : {len(stores):>8,} 行")
print(f"  products     : {len(products):>8,} 行")
print(f"  customers    : {len(customers):>8,} 行")
print(f"  campaign     : {len(campaign):>8,} 行")
print(f"  transactions : {len(tx):>8,} 行")
print(f"  期間: {START.date()} 〜 {END.date()}")
