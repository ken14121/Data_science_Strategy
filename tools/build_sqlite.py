# -*- coding: utf-8 -*-
"""
CSVからSQLite データベース(data/freshmart.db)を構築する。
第6章(SQL入門)で使用。

実務では「クリーニング済みのデータをDBに格納し、集計はSQLで行う」のが
一般的なので、ここでも第3章と同じクリーニングを適用してから格納する。

実行方法:
  python tools/build_sqlite.py
"""
import sqlite3
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
DB = DATA / "freshmart.db"

# --- 読み込み & クリーニング(第3章と同一) ---------------------
tx = pd.read_csv(DATA / "transactions.csv")
tx = tx.drop_duplicates()
tx["datetime"] = pd.to_datetime(tx["datetime"], format="mixed")
tx["datetime"] = tx["datetime"].dt.strftime("%Y-%m-%d %H:%M:%S")  # ISO文字列で統一

cust = pd.read_csv(DATA / "customers.csv")
cust["prefecture"] = cust["prefecture"].replace(
    {"埼玉": "埼玉県", "東京": "東京都", "千葉": "千葉県", "神奈川": "神奈川県"})
cust["birth_year"] = cust["birth_year"].where(cust["birth_year"] >= 1930)

prod = pd.read_csv(DATA / "products.csv")
stores = pd.read_csv(DATA / "stores.csv")
camp = pd.read_csv(DATA / "campaign.csv")

# --- 格納 -------------------------------------------------------
if DB.exists():
    DB.unlink()
con = sqlite3.connect(DB)
tx.to_sql("transactions", con, index=False)
cust.to_sql("customers", con, index=False)
prod.to_sql("products", con, index=False)
stores.to_sql("stores", con, index=False)
camp.to_sql("campaign", con, index=False)

# 集計を速くするためのインデックス
cur = con.cursor()
cur.execute("CREATE INDEX idx_tx_store ON transactions(store_id)")
cur.execute("CREATE INDEX idx_tx_product ON transactions(product_id)")
cur.execute("CREATE INDEX idx_tx_customer ON transactions(customer_id)")
cur.execute("CREATE INDEX idx_tx_datetime ON transactions(datetime)")
con.commit()

for t in ["transactions", "customers", "products", "stores", "campaign"]:
    n = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"{t:<14}: {n:>8,} 行")
con.close()
print(f"作成完了: {DB}")
