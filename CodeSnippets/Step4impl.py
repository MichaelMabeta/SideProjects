import pandas as pd
import numpy as np
from tqdm import tqdm

# Load CSV with optimized settings and chunked reading for large files
print("Loading data...")
try:
    # Try to load all at once first
    df = pd.read_csv("gbpusdstep4.csv")
    print(f"✓ Loaded {len(df):,} rows")
except MemoryError:
    print("File too large, using chunked loading...")
    chunks = []
    for chunk in pd.read_csv("gbpusdnew.csv", chunksize=50000):
        chunks.append(chunk)
    df = pd.concat(chunks, ignore_index=True)
    print(f"✓ Loaded {len(df):,} rows")

print("Converting DateTime column...")
df['DateTime'] = pd.to_datetime(df['DateTime'])

print("Initializing new columns...")
df["Real_Low10Candle"] = np.nan
df["Real_Low10Candle_time"] = pd.NaT

print("Sorting data...")
df = df.sort_values("DateTime").reset_index(drop=True)

print("Pre-computing datetime components...")
df['date'] = df['DateTime'].dt.date
df['time_str'] = df['DateTime'].dt.strftime("%H:%M")

print("Creating datetime lookup dictionary...")
datetime_to_idx = {dt: idx for idx, dt in enumerate(df['DateTime'])}

print("Pre-filtering Low10Candle rows...")
low10_rows = df.dropna(subset=['Low10Candle', 'Low10Candle_time']).copy()
if not low10_rows.empty:
    low10_rows['Low10Candle_time'] = pd.to_datetime(low10_rows['Low10Candle_time'])
print(f"✓ Found {len(low10_rows):,} rows with Low10Candle data")

print("Getting unique dates...")
unique_dates = sorted(df['date'].unique())
print(f"✓ Processing {len(unique_dates):,} unique dates")

print("Pre-computing previous day lows...")
prev_day_lows = {}
for i, current_date in tqdm(enumerate(unique_dates), total=len(unique_dates), desc="Computing prev lows"):
    if i > 0:
        prev_dates = unique_dates[:i]
        prev_mask = df['date'].isin(prev_dates)
        if prev_mask.any():
            prev_day_lows[current_date] = df.loc[prev_mask, 'Low'].min()
    else:
        prev_day_lows[current_date] = None

print("Processing days...")
for current_date in tqdm(unique_dates, desc="Processing days"):
    # Get previous day's low (pre-computed)
    prev_day_low = prev_day_lows[current_date]
    
    # Get day's data efficiently
    day_mask = df['date'] == current_date
    day_indices = df.index[day_mask]
    
    # Get Low10Candle rows for this day
    day_low10_rows = low10_rows[low10_rows['date'] == current_date]
    
    if day_low10_rows.empty:
        continue
    
    # Process each Low10Candle row
    for _, row in day_low10_rows.iterrows():
        low_val = row["Low10Candle"]
        low_time = row["Low10Candle_time"]
        
        while True:
            # Find the row where DateTime == Low10Candle_time using lookup
            start_idx = datetime_to_idx.get(low_time)
            if start_idx is None:
                break
            
            # Get next 5 rows efficiently
            end_idx = min(start_idx + 6, len(df))
            if start_idx + 1 >= end_idx:
                break
                
            next_rows_slice = slice(start_idx + 1, end_idx)
            next_lows = df.loc[next_rows_slice, 'Low'].values
            next_datetimes = df.loc[next_rows_slice, 'DateTime'].values
            next_dates = df.loc[next_rows_slice, 'date'].values
            
            if len(next_lows) == 0:
                break
            
            # Find lower lows vectorized
            lower_mask = next_lows < low_val
            if np.any(lower_mask):
                # Get first lower low
                first_lower_idx = np.argmax(lower_mask)
                new_low = next_lows[first_lower_idx]
                new_datetime = next_datetimes[first_lower_idx]
                new_date = next_dates[first_lower_idx]
                
                # Check stopping conditions
                if new_date != current_date:
                    break
                if prev_day_low is not None and new_low < prev_day_low:
                    break
                
                # Update for next iteration
                low_val = new_low - 0.00010
                low_time = pd.to_datetime(new_datetime)
                continue
            else:
                # Case A – Stable Low: keep original values
                break
        
        # Record final values on 10:15 row efficiently
        ten_15_mask = day_mask & (df['time_str'] == "10:15")
        if ten_15_mask.any():
            df.loc[ten_15_mask, "Real_Low10Candle"] = low_val
            df.loc[ten_15_mask, "Real_Low10Candle_time"] = low_time

# Clean up temporary columns
df.drop(['date', 'time_str'], axis=1, inplace=True)

# Save output CSV
print("Saving output...")
df.to_csv("gbpusd_lowstep4.csv", index=False)
print("Processing complete. Output saved to gbpusd_lowstep4.csv")
