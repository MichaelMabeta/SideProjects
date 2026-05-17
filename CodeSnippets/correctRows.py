import pandas as pd
from datetime import time
from tqdm import tqdm   # <-- added

INPUT_CSV = "gbpusd_breakouts_final_reordered.csv"
OUTPUT_CSV = "gbpusdnew.csv"

# ---------- Helpers ----------
def norm_bool_like(s):
    if pd.isna(s):
        return False
    if isinstance(s, bool):
        return s
    return str(s).strip().upper() == "TRUE"

def nonempty_mask(series: pd.Series) -> pd.Series:
    return series.notna() & (series.astype(str).str.strip() != "")

# ---------- Load ----------
df = pd.read_csv(INPUT_CSV)
df["DateTime"] = pd.to_datetime(df["DateTime"], errors="coerce")

for col in ["Setup_time", "High10Candle_time", "Low10Candle_time"]:
    if col not in df.columns:
        df[col] = ""

df["_hs_norm"]  = df["head_and_shoulders"].apply(norm_bool_like)
df["_ihs_norm"] = df["inverted_head_and_shoulders"].apply(norm_bool_like)

df["_date"] = df["DateTime"].dt.date
df["_time"] = df["DateTime"].dt.time

start_t = time(10, 30)
end_t   = time(23, 45)

targets = [
    ("Setup", "Setup_time"),
    ("High10Candle", "High10Candle_time"),
    ("Low10Candle", "Low10Candle_time"),
]

# Add tqdm progress bar over groupby
for date_val, day in tqdm(df.groupby("_date", sort=True), total=df["_date"].nunique(), desc="Processing days"):
    dest_rows = day[day["_time"] == time(10, 15)]
    if dest_rows.empty:
        continue
    dest_idx = dest_rows.index[0]

    has_pattern = bool(df.loc[dest_idx, "_hs_norm"] or df.loc[dest_idx, "_ihs_norm"])
    if not has_pattern:
        continue

    day_mask = df["_date"] == date_val
    time_window_mask = (df["_time"] >= start_t) & (df["_time"] <= end_t)

    for value_col, time_col in targets:
        cand_mask = day_mask & time_window_mask & nonempty_mask(df[value_col])
        candidates = df.loc[cand_mask].sort_values("DateTime")

        if candidates.empty:
            continue

        src_idx = candidates.index[0]

        df.loc[dest_idx, value_col] = df.loc[src_idx, value_col]
        df.loc[dest_idx, time_col]  = df.loc[src_idx, "DateTime"].strftime("%Y-%m-%d %H:%M:%S")
        df.loc[src_idx, value_col] = ""

df.drop(columns=["_hs_norm", "_ihs_norm", "_date", "_time"], inplace=True, errors="ignore")

df.to_csv(OUTPUT_CSV, index=False)
print(f"Saved: {OUTPUT_CSV}")
