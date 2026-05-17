import pandas as pd

# Load the CSV
df = pd.read_csv("gbpusd_lowstep4.csv")

# Define the desired column order
new_order = [
    'DateTime', 'Open', 'High', 'Low', 'Close', 'Volume',
    'head_and_shoulders', 'inverted_head_and_shoulders',
    '_hs_flag', '_ihs_flag',
    'AsianHigh', 'AsianLow', 'Difference', 'Setup','Setup_time',
    'High10Candle', 'Low10Candle', 'Real_High10Candle', 'Real_High10Candle_time',
    'Real_Low10Candle', 'Real_Low10Candle_time'
]

# Reorder the columns
df = df[new_order]

# Save to a new CSV (or overwrite the original)
df.to_csv("gbpusd_final_reordered.csv", index=False)

print("Columns reordered successfully!")
