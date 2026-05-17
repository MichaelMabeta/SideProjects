import pandas as pd
import mplfinance as mpf

# Step 1: Load the CSV and parse DateTime
df = pd.read_csv("Actual_GBPUSD_15min_exact.csv", parse_dates=['DateTime'])

# Step 2: Set DateTime as index (required by mplfinance)
df.set_index('DateTime', inplace=True)

# ✅ Step 3: Filter a specific day (optional)
# You can change the date here
df = df[df.index.date == pd.to_datetime('2010-01-07').date()]

# Step 4: Keep only the OHLC columns
ohlc = df[['Open', 'High', 'Low', 'Close']]

# Step 5: Plot candlestick chart
mpf.plot(ohlc,
         type='candle',
         style='charles',
         title='GBPUSD Candlestick Chart - 2025-05-01',
         ylabel='Price',
         figsize=(14, 6),
         tight_layout=True,
         show_nontrading=False)

