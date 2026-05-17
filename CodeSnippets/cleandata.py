import pandas as pd
import numpy as np

# Load the reordered CSV
df = pd.read_csv("gbpusd_breakouts_final_reordered.csv")

# Columns to clear
cols_to_clear = [
    'head_and_shoulders', 'inverted_head_and_shoulders',
    '_hs_flag', '_ihs_flag',
    'AsianHigh', 'AsianLow', 'Difference', 'Setup',
    'High10Candle', 'Low10Candle'
]

# Convert all columns to object type to allow NaN assignment
df[cols_to_clear] = df[cols_to_clear].astype('object')

# Create mask where both head_and_shoulders and inverted_head_and_shoulders are True
mask = (df['head_and_shoulders'] == True) & (df['inverted_head_and_shoulders'] == True)

# Clear the specified columns in those rows
df.loc[mask, cols_to_clear] = np.nan

# Save the cleaned CSV
df.to_csv("gbpusd_breakouts_final_cleaned.csv", index=False)

print("Specified rows cleared successfully!")
