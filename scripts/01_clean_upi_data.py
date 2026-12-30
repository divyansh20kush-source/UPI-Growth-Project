from pathlib import Path
import pandas as pd

project_root = Path(__file__).resolve().parent.parent
raw_dir = project_root / "Data_raw"
clean_dir = project_root / "data" / "clean"
clean_dir.mkdir(parents=True, exist_ok=True)

frames = []
for file in sorted(raw_dir.iterdir()):
    if file.suffix.lower() == ".csv":
        df = pd.read_csv(file)
    elif file.suffix.lower() in {".xlsx", ".xls"}:
        df = pd.read_excel(file)
    else:
        continue
    df["source_file"] = file.name
    frames.append(df)

if not frames:
    raise FileNotFoundError(f"No CSV/Excel files found in {raw_dir}")

upi = pd.concat(frames, ignore_index=True)
upi.columns = [c.strip().lower().replace(" ", "_") for c in upi.columns]

month_col = next(c for c in upi.columns if "month" in c)
upi = upi[upi[month_col].notna()].copy()
upi[month_col] = upi[month_col].astype(str).str.strip()
upi = upi[~upi[month_col].str.lower().str.startswith(("total", "note", "*"))].copy()

upi["date"] = pd.to_datetime(upi[month_col], format="mixed", errors="coerce")
upi = upi.dropna(subset=["date"]).copy()

for col in ["no._of_banks_live_on_upi", "volume_(in_mn.)", "value_(in_cr.)"]:
    if col in upi.columns:
        upi[col] = (
            upi[col]
            .astype(str)
            .str.replace(",", "", regex=False)
            .str.strip()
        )
        upi[col] = pd.to_numeric(upi[col], errors="coerce")

upi = upi.sort_values(["date", "source_file"]).drop_duplicates(subset=["date"], keep="last")
upi = upi.sort_values("date").reset_index(drop=True)

upi["avg_ticket_size_inr"] = (upi["value_(in_cr.)"] * 1e7) / (upi["volume_(in_mn.)"] * 1e6)
upi["vol_mom_pct"] = upi["volume_(in_mn.)"].pct_change() * 100
upi["val_mom_pct"] = upi["value_(in_cr.)"].pct_change() * 100
upi["vol_yoy_pct"] = upi["volume_(in_mn.)"].pct_change(12) * 100

output_path = clean_dir / "upi_monthly_clean.csv"
upi.to_csv(output_path, index=False)
print(f"Saved {len(upi)} unique months -> {output_path}")