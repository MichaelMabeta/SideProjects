import pandas as pd
from tqdm import tqdm

# =====================================
# LOAD DATA
# =====================================
df = pd.read_csv("GBPUSDM15__withRounds.csv")
df["DateTime"] = pd.to_datetime(df["DateTime"])
df["Year"] = df["DateTime"].dt.year
df["Month"] = df["DateTime"].dt.month

# =====================================
# CLASSIFY SESSIONS
# =====================================
def classify_session(t):
    hm = t.hour * 100 + t.minute
    if 300 <= hm <= 915:
        return "Asian"
    elif 930 <= hm <= 1515:
        return "Europe"
    elif 1530 <= hm <= 2115:
        return "NewYork"
    else:
        return "OffHours"

df["Session"] = df["DateTime"].apply(lambda x: classify_session(x.time()))

# Filter to ONLY Europe Session
eu_df = df[df["Session"] == "Europe"].copy()

# Keep only rows where a new streak starts
streak_df = eu_df[eu_df["Rounds"].notna()].copy()

# =====================================
# Helper Function to Print Stats
# =====================================
def print_stats(title, grouped):
    print("\n" + "="*70)
    print(title)
    print("="*70)
    for name, group in tqdm(grouped, desc=title):
        up_mean = group["Up_Candle"].mean()
        down_mean = group["Down_Candle"].mean()
        up_max = group["Up_Candle"].max()
        down_max = group["Down_Candle"].max()

        print(f"\n{name}:")
        print(f"  Avg Up_Candles:   {up_mean:.3f}")
        print(f"  Avg Down_Candles: {down_mean:.3f}")
        print(f"  Max Up_Candles:   {up_max}")
        print(f"  Max Down_Candles: {down_max}")


# =====================================
# 1️⃣ Overall for Europe Session
# =====================================
group1 = streak_df.groupby("Session")
print_stats("🔹 Europe Session — Overall", group1)

# =====================================
# 2️⃣ Europe Session per Year
# =====================================
group2 = streak_df.groupby(["Session", "Year"])
print_stats("🔹 Europe Session — Per Year", group2)

# =====================================
# 3️⃣ Europe Session per Year-Month
# =====================================
group3 = streak_df.groupby(["Session", "Year", "Month"])
print_stats("🔹 Europe Session — Per Month", group3)

print("\n✔ DONE — Europe Session Stats Printed.")
