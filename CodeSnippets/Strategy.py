import pandas as pd
from datetime import time, timedelta
from tqdm import tqdm
import re

# Load the data
df = pd.read_csv('gbpusd_with_patterns_final.csv')

# Debug: Check the first few values of DateTime column
print("First few DateTime values:")
print(df['DateTime'].head(10))

# Clean and convert DateTime column
def clean_datetime(dt_str):
    if isinstance(dt_str, str):
        # Remove any non-standard suffixes like "s0"
        dt_str = re.sub(r'[^0-9\-:\s]', '', dt_str).strip()
        # Ensure proper format (remove extra spaces)
        dt_str = re.sub(r'\s+', ' ', dt_str)
    return dt_str

df['DateTime'] = df['DateTime'].apply(clean_datetime)

# Try multiple datetime parsing methods
try:
    df['DateTime'] = pd.to_datetime(df['DateTime'], format='%Y-%m-%d %H:%M:%S')
except:
    try:
        df['DateTime'] = pd.to_datetime(df['DateTime'], format='mixed')
    except:
        df['DateTime'] = pd.to_datetime(df['DateTime'], errors='coerce')

# Remove any rows with invalid datetime values
df = df.dropna(subset=['DateTime'])
df = df.sort_values('DateTime').reset_index(drop=True)

# Initialize new columns
df['Setup'] = None
df['Trade'] = None
df['Results'] = None
df['Scenario_Setup'] = None
df['IsSecondTrade'] = False
df['High10'] = None

# Create Date column for grouping
df['Date'] = df['DateTime'].dt.date

# Precompute Asian session highs and lows for each day
asian_session_mask = (df['DateTime'].dt.time >= time(0, 0)) & (df['DateTime'].dt.time <= time(10, 15))
asian_session = df[asian_session_mask]
asian_stats = asian_session.groupby('Date').agg(
    AsianHigh=('High', 'max'),
    AsianLow=('Low', 'min')
).reset_index()
df = df.merge(asian_stats, on='Date', how='left')

# Precompute previous day's high
prev_highs = df.groupby('Date')['High'].max().shift(1).reset_index()
prev_highs.columns = ['Date', 'PrevDayHigh']
df = df.merge(prev_highs, on='Date', how='left')

# Fill NaN values for AsianHigh, AsianLow, PrevDayHigh
df['AsianHigh'] = df['AsianHigh'].fillna(method='ffill')
df['AsianLow'] = df['AsianLow'].fillna(method='ffill')
df['PrevDayHigh'] = df['PrevDayHigh'].fillna(method='ffill')

# Main processing loop
current_state = 'step1'
high10_candle_index = None
entry_level = None
sl = None
tp = None

for i, row in tqdm(df.iterrows(), total=len(df), desc="Processing data"):
    current_time = row['DateTime'].time()
    current_date = row['Date']
    
    # Reset state at the start of each day (00:00)
    if current_time == time(0, 0):
        current_state = 'step1'
        high10_candle_index = None
        entry_level = None
        sl = None
        tp = None
    
    if current_state == 'step1':
        if row['head_and_shoulders']:
            current_state = 'step2'
            continue
    
    elif current_state == 'step2':
        if current_time > time(10, 15):
            if row['High'] >= row['AsianHigh']:
                df.at[i, 'Setup'] = 'MFormation1'
                high10_candle_index = i
                current_state = 'step3'
                continue
            elif row['Low'] <= row['AsianLow']:
                # Look forward for first candle with Close >= Open
                for j in range(i + 1, min(i + 100, len(df))):  # Limit search window
                    if df.iloc[j]['Close'] >= df.iloc[j]['Open']:
                        df.at[j, 'Setup'] = 'MFormation2'
                        high10_candle_index = j
                        current_state = 'step3'
                        break
                continue
    
    if high10_candle_index is not None and i == high10_candle_index:
        df.at[i, 'High10'] = row['High'] + 0.00010
        current_state = 'step4'
        check_index = i + 1
        candles_checked = 0
        continue
        
    if current_state == 'step4' and i >= check_index and candles_checked < 5:
        if row['High'] > df.at[high10_candle_index, 'High10']:
            high10_candle_index = i
            df.at[i, 'High10'] = row['High'] + 0.00010
            candles_checked = 0
            check_index = i + 1
        else:
            candles_checked += 1
            check_index += 1
        
        if candles_checked >= 5 or row['High'] > row['PrevDayHigh']:
            current_state = 'entry'
            entry_level = df.at[high10_candle_index, 'High10'] - 0.00078
            sl = df.at[high10_candle_index, 'High10'] + 0.00045
            tp = df.at[high10_candle_index, 'High10'] - 0.00930
        continue
    
    if current_state == 'entry' and i == high10_candle_index + 6:
        if (row['Open'] <= df.at[high10_candle_index, 'High10'] and 
            row['High'] <= df.at[high10_candle_index, 'High10'] and
            row['Open'] >= entry_level and row['High'] >= entry_level):
            df.at[i, 'Trade'] = 'SELL'
            df.at[i, 'Scenario_Setup'] = 'Scenario1'
            current_state = 'step5'
        elif (row['Open'] <= df.at[high10_candle_index, 'High10'] and 
              row['High'] > sl):
            df.at[i, 'Trade'] = 'SELL'
            df.at[i, 'Results'] = 'Lose'
            df.at[i, 'Scenario_Setup'] = 'Scenario2'
            if df.at[i, 'IsSecondTrade']:
                current_state = 'step1'
            else:
                df.at[i, 'IsSecondTrade'] = True
                high10_candle_index = i
                current_state = 'step3'
        elif (row['Open'] < entry_level and row['High'] >= entry_level):
            df.at[i, 'Trade'] = 'SELL'
            df.at[i, 'Scenario_Setup'] = 'Scenario3'
            current_state = 'step5'
        elif (row['Open'] < entry_level and row['High'] < entry_level):
            # Scan forward for next candle meeting conditions
            for j in range(i + 1, min(i + 200, len(df))):  # Limit search window
                next_row = df.iloc[j]
                if next_row['High'] >= entry_level:
                    if next_row['High'] <= sl:
                        df.at[j, 'Trade'] = 'SELL'
                        df.at[j, 'Scenario_Setup'] = 'Scenario4'
                        current_state = 'step5'
                        break
                    else:
                        df.at[j, 'Results'] = 'Lose'
                        df.at[j, 'Scenario_Setup'] = 'Scenario2'
                        if df.at[j, 'IsSecondTrade']:
                            current_state = 'step1'
                        else:
                            df.at[j, 'IsSecondTrade'] = True
                            high10_candle_index = j
                            current_state = 'step3'
                        break
        continue
    
    if current_state == 'step5' and df.at[i, 'Trade'] == 'SELL':
        if row['Low'] <= tp:
            df.at[i, 'Results'] = 'Win'
            current_state = 'step1'
        elif row['High'] > sl:
            df.at[i, 'Results'] = 'Lose'
            if df.at[i, 'IsSecondTrade']:
                current_state = 'step1'
            else:
                df.at[i, 'IsSecondTrade'] = True
                high10_candle_index = i
                current_state = 'step3'

# Save the results
output_columns = ['DateTime', 'Open', 'High', 'Low', 'Close', 'Volume', 
                  'head_and_shoulders', 'inverted_head_and_shoulders',
                  'Setup', 'Trade', 'Results', 'Scenario_Setup', 'IsSecondTrade', 'High10']

df[output_columns].to_csv('output_data.csv', index=False)

print("Processing completed successfully!")
print(f"Output saved to output_data.csv with {len(df)} rows")
