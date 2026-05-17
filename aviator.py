import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from statsmodels.tsa.stattools import acf

df = pd.read_csv("aviator_dataset.csv")

# Clean columns
df["payout"] = df["payout"].astype(float)
df["created_at"] = pd.to_datetime(
    df["created_at"],
    format="mixed",
    utc=True
)

# Sort chronologically
df = df.sort_values("created_at").reset_index(drop=True)

# Time gaps between rounds
gaps = df["created_at"].diff()



"""# ---- Focus region ----
focus = df[(df["payout"] >= 1) & (df["payout"] <= 20)]

plt.figure()
plt.hist(focus["payout"], bins=200)
plt.title("Distribution between 1x and 20x")
plt.xlabel("Payout")
plt.ylabel("Frequency")
plt.show()


# ---- Rest bucket ----
rest_count = (df["payout"] > 20).sum()
total_count = len(df)

print("Rounds > 20x:", rest_count)
print("Proportion > 20x:", rest_count / total_count)
"""

# Sample down to manageable size
sample = df["payout"].sample(50000, random_state=42)

# Compute autocorrelation for first 100 lags
acf_vals = acf(sample, nlags=100)

plt.figure()
plt.plot(acf_vals)
plt.title("Autocorrelation (sampled)")
plt.xlabel("Lag")
plt.ylabel("ACF")
plt.show()
print(acf_vals[:10])
