import pandas as pd

# Load CSV with correct column labels
column_labels = ['Date', 'Time', 'Open', 'High', 'Low', 'Close', 'Extra']
df = pd.read_csv("GBPUSD.csv", header=None, names=column_labels)

# Convert to strings
df['Date'] = df['Date'].astype(str)
df['Time'] = df['Time'].astype(str)

# Combine into DateTime
df['DateTime'] = pd.to_datetime(df['Date'] + ' ' + df['Time'], format='%Y.%m.%d %H:%M')

# Drop original Date and Time
df.drop(columns=['Date', 'Time'], inplace=True)

# Move DateTime to the front
columns = ['DateTime'] + [col for col in df.columns if col != 'DateTime']
df = df[columns]

# Save to new CSV
df.to_csv("GBPUSD2010.csv", index=False)
print("✅ CSV created with 'DateTime' as the first column.")
