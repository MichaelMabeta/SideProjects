import pandas as pd

# 1. Load your data
df = pd.read_csv("GBPUSDM15_.csv")

# 2. Convert 'DateTime' to datetime format
df['DateTime'] = pd.to_datetime(df['DateTime'])

# 3. Sort and remove duplicates if any
df = df.sort_values('DateTime').drop_duplicates('DateTime')

# 4. Generate complete 1-minute range between min and max timestamps
start = df['DateTime'].min()
end = df['DateTime'].max()
all_minutes = pd.date_range(start=start, end=end, freq='15T')  # 'T' is minute freq

# 5. Find missing timestamps
actual_timestamps = pd.Series(df['DateTime'])
missing_timestamps = all_minutes.difference(actual_timestamps)

# 6. Save missing timestamps to a new CSV
missing_df = pd.DataFrame(missing_timestamps, columns=['MissingDateTime'])
missing_df.to_csv("Missing_GBPUSD.csv", index=False)

# Optional: Print summary
print(f"Total expected rows: {len(all_minutes)}")
print(f"Actual rows: {len(actual_timestamps)}")
print(f"Missing rows: {len(missing_timestamps)}")
