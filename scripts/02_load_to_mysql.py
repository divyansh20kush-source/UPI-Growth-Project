import os
from pathlib import Path
import mysql.connector
import numpy as np
import pandas as pd
from dotenv import load_dotenv

project_root = Path(__file__).resolve().parent.parent
load_dotenv(project_root / ".env")

csv_path = project_root / "data" / "clean" / "upi_monthly_clean.csv"
if not csv_path.exists():
    raise FileNotFoundError(f"Missing cleaned file: {csv_path}")

host = os.getenv("MYSQL_HOST", "localhost")
port = int(os.getenv("MYSQL_PORT", "3306"))
user = os.getenv("MYSQL_USER", "root")
password = os.getenv("MYSQL_PASSWORD", "")
database = os.getenv("MYSQL_DB", "upi_analytics")

df = pd.read_csv(csv_path)
df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
df = df.dropna(subset=["date"]).copy()

# Replace NaN/inf with None so MySQL receives NULLs instead of failing
df = df.replace([np.inf, -np.inf], np.nan)
df = df.where(pd.notna(df), None)

conn = mysql.connector.connect(
    host=host,
    port=port,
    user=user,
    password=password,
)
cursor = conn.cursor()

cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{database}`")
cursor.execute(f"USE `{database}`")

cursor.execute(
    """
    CREATE TABLE IF NOT EXISTS upi_monthly_stats (
        date DATE PRIMARY KEY,
        banks_live INT NULL,
        volume_mn DECIMAL(18, 4) NULL,
        value_cr DECIMAL(18, 4) NULL,
        avg_ticket_size_inr DECIMAL(18, 4) NULL,
        vol_mom_pct DECIMAL(10, 4) NULL,
        val_mom_pct DECIMAL(10, 4) NULL,
        vol_yoy_pct DECIMAL(10, 4) NULL,
        source_file VARCHAR(255) NULL
    )
    """
)

upsert_sql = """
INSERT INTO upi_monthly_stats (
    date,
    banks_live,
    volume_mn,
    value_cr,
    avg_ticket_size_inr,
    vol_mom_pct,
    val_mom_pct,
    vol_yoy_pct,
    source_file
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
    banks_live = VALUES(banks_live),
    volume_mn = VALUES(volume_mn),
    value_cr = VALUES(value_cr),
    avg_ticket_size_inr = VALUES(avg_ticket_size_inr),
    vol_mom_pct = VALUES(vol_mom_pct),
    val_mom_pct = VALUES(val_mom_pct),
    vol_yoy_pct = VALUES(vol_yoy_pct),
    source_file = VALUES(source_file)
"""

def pick_col(candidates):
    for name in candidates:
        if name in df.columns:
            return name
    return None

banks_col = pick_col(["no._of_banks_live_on_upi", "banks_live"])
vol_col = pick_col(["volume_(in_mn.)", "volume_mn"])
val_col = pick_col(["value_(in_cr.)", "value_cr"])
ats_col = pick_col(["avg_ticket_size_inr"])
vol_mom_col = pick_col(["vol_mom_pct"])
val_mom_col = pick_col(["val_mom_pct"])
vol_yoy_col = pick_col(["vol_yoy_pct"])
src_col = pick_col(["source_file"])

rows = []
for _, row in df.iterrows():
    banks_val = row[banks_col] if banks_col else None
    if banks_val is not None:
        banks_val = int(float(banks_val))
    rows.append(
        (
            row["date"],
            banks_val,
            row[vol_col] if vol_col else None,
            row[val_col] if val_col else None,
            row[ats_col] if ats_col else None,
            row[vol_mom_col] if vol_mom_col else None,
            row[val_mom_col] if val_mom_col else None,
            row[vol_yoy_col] if vol_yoy_col else None,
            row[src_col] if src_col else None,
        )
    )

cursor.executemany(upsert_sql, rows)
conn.commit()

cursor.execute("SELECT COUNT(*), MIN(date), MAX(date) FROM upi_monthly_stats")
count, min_d, max_d = cursor.fetchone()
print(f"Upserted {len(rows)} rows. Table count: {count} ({min_d} to {max_d})")

cursor.close()
conn.close()