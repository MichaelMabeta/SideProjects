import pandas as pd

# Load the CSV
df = pd.read_csv("GBPUSD2010.csv")
df['DateTime'] = pd.to_datetime(df['DateTime'])

# Keep only rows at 00, 15, 30, 45 minutes and 0 seconds
df_15min = df[(df['DateTime'].dt.minute % 15 == 0) & (df['DateTime'].dt.second == 0)]

# Drop duplicates and sort
df_15min = df_15min.drop_duplicates('DateTime').sort_values('DateTime')

# Save the filtered actual 15-minute data with all columns
df_15min.to_csv("Actual_GBPUSD_15min_exact.csv", index=False)

# Generate the expected 15-minute timestamps between the first and last timestamp
start = df_15min['DateTime'].min()
end = df_15min['DateTime'].max()
expected_15min = pd.date_range(start=start, end=end, freq='15T')

# Find missing 15-minute intervals
actual_15min = pd.Series(df_15min['DateTime'])
missing_15min = expected_15min.difference(actual_15min)

# Save missing timestamps to CSV
missing_df = pd.DataFrame(missing_15min, columns=['Missing15MinTimestamp'])
missing_df.to_csv("Missing_GBPUSD_15min_exact.csv", index=False)

# Print summary
print(f"Total expected 15-min rows: {len(expected_15min)}")
print(f"Actual 15-min rows: {len(actual_15min)}")
print(f"Missing 15-min rows: {len(missing_15min)}")
