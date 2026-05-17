import pandas as pd

# Load the CSV file with DateTime
df = pd.read_csv("updated_file.csv", parse_dates=['DateTime'])

# Extract the date (without time) for grouping
df['Date'] = df['DateTime'].dt.date

# Group by each day
daily_highs = df.loc[df.groupby('Date')['High'].idxmax()][['Date', 'High', 'DateTime']]
daily_lows = df.loc[df.groupby('Date')['Low'].idxmin()][['Date', 'Low', 'DateTime']]

# Rename for clarity
daily_highs.rename(columns={'High': 'High_Price', 'DateTime': 'High_Time'}, inplace=True)
daily_lows.rename(columns={'Low': 'Low_Price', 'DateTime': 'Low_Time'}, inplace=True)

# Merge the high and low data
daily_summary = pd.merge(daily_highs, daily_lows, on='Date')

# Save or display
daily_summary.to_csv("daily_highs_and_lows.csv", index=False)
print(daily_summary.head())  # Optional: to view the result
